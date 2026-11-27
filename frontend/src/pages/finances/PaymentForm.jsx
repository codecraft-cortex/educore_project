import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Search, CheckCircle, CreditCard, FileText, Printer, Save, Loader2 } from 'lucide-react';
import {
  addOfflineAction,
  getFeeTypesOffline,
  getLocalReceipt,
  saveLocalReceipt,
  searchStudentsOffline,
  upsertStudentsCache,
} from '../../services/db';
import { createTransaction, downloadReceiptPdf, fetchFeeTypes, fetchStudentFeeBalances } from '../../services/financeService';
import { fetchStudentsList } from '../../services/classesService';
import { fetchStudentDetail } from '../../services/studentService';
import { useAuth } from '../../context/AuthContext';
import { downloadBlob, formatMoney } from '../../utils/format';
import { printOfflineReceipt } from '../../utils/offlineReceipt';
import { displayUserName } from '../../utils/userDisplay';
import posthog, { isPostHogConfigured } from '../../posthog';

const PaymentForm = () => {
  const { t } = useTranslation();
  const { activeSchool, user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [step, setStep] = useState(1);
  const [studentSearch, setStudentSearch] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [feeTypes, setFeeTypes] = useState([]);
  const [balancesByFeeId, setBalancesByFeeId] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [createdTx, setCreatedTx] = useState(null);
  const [queuedOffline, setQueuedOffline] = useState(false);
  const [offlineUuid, setOfflineUuid] = useState(null);

  const paymentMethods = useMemo(
    () => [
      { value: 'cash', label: t('finances.methodCash') },
      { value: 'mobile_money', label: t('finances.methodMobile') },
      { value: 'bank', label: t('finances.methodBank') },
      { value: 'check', label: t('finances.methodCheck') },
    ],
    [t]
  );

  const [formData, setFormData] = useState({
    feeTypeId: '',
    amount: '',
    paymentMethod: 'cash',
    notes: '',
  });

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await fetchFeeTypes({ active: true, payable: true });
        if (cancelled) return;
        const list = Array.isArray(data) ? data : data?.results || [];
        setFeeTypes(list);
        if (list.length === 0) setError(t('finances.noFeeTypes'));
      } catch (err) {
        try {
          const cached = await getFeeTypesOffline();
          if (cancelled) return;
          const list = cached.map((f) => f.raw || f);
          setFeeTypes(list);
          if (list.length === 0) {
            setError(err.response?.data?.error || t('errors.loadFinances'));
          }
        } catch {
          if (!cancelled) {
            setFeeTypes([]);
            setError(err.response?.data?.error || t('errors.loadFinances'));
          }
        }
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  // Prefill élève depuis ?student=
  useEffect(() => {
    const studentId = searchParams.get('student');
    if (!studentId) return undefined;
    let cancelled = false;
    (async () => {
      try {
        const s = await fetchStudentDetail(studentId);
        if (cancelled || !s) return;
        setSelectedStudent({
          id: s.id,
          nom_complet: s.nom_complet || `${s.prenom || ''} ${s.nom || ''}`.trim(),
          matricule: s.matricule,
          classe_nom: s.classe_nom || s.classe?.nom,
          prenom: s.prenom,
          nom: s.nom,
        });
        setStep(2);
      } catch {
        /* ignore — l'admin peut chercher manuellement */
      }
    })();
    return () => { cancelled = true; };
  }, [searchParams]);

  const handleSearch = async () => {
    const q = studentSearch.trim();
    if (!q) return;
    setSearching(true);
    setError('');
    try {
      if (!navigator.onLine) {
        setSearchResults(await searchStudentsOffline(q));
      } else {
        const data = await fetchStudentsList({ search: q, page_size: 20, active: true });
        const results = data.results || [];
        setSearchResults(results);
        void upsertStudentsCache(results);
      }
    } catch {
      try {
        setSearchResults(await searchStudentsOffline(q));
      } catch {
        setError(t('errors.searchStudentsFailed'));
        setSearchResults([]);
      }
    } finally {
      setSearching(false);
    }
  };

  const selectStudent = (student) => {
    setSelectedStudent(student);
    setStep(2);
    setError('');
    setBalancesByFeeId({});
    setFormData((prev) => ({ ...prev, feeTypeId: '', amount: '' }));
  };

  useEffect(() => {
    if (!selectedStudent?.id || !navigator.onLine) return undefined;
    let cancelled = false;
    (async () => {
      try {
        const data = await fetchStudentFeeBalances(selectedStudent.id);
        if (cancelled) return;
        const map = {};
        for (const row of data.balances || []) {
          map[String(row.fee_type_id)] = row;
        }
        setBalancesByFeeId(map);
      } catch {
        if (!cancelled) setBalancesByFeeId({});
      }
    })();
    return () => { cancelled = true; };
  }, [selectedStudent?.id]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => {
      const next = { ...prev, [name]: value };
      if (name === 'feeTypeId') {
        const fee = feeTypes.find((f) => String(f.id) === String(value));
        const bal = balancesByFeeId[String(value)];
        const remaining = bal != null ? Number(bal.remaining) : null;
        if (remaining != null && remaining > 0) {
          next.amount = String(remaining);
        } else if (fee) {
          next.amount = String(fee.amount);
        }
      }
      return next;
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedStudent || !formData.feeTypeId) return;
    setIsSubmitting(true);
    setError('');

    const uuid = crypto.randomUUID();
    const fee = feeTypes.find((f) => String(f.id) === String(formData.feeTypeId));
    const methodLabel = paymentMethods.find((m) => m.value === formData.paymentMethod)?.label;
    const receiptNumber = `OFF-${uuid.slice(0, 8).toUpperCase()}`;
    const payload = {
      student_id: selectedStudent.id,
      fee_type_id: Number(formData.feeTypeId),
      amount: formData.amount,
      payment_method: formData.paymentMethod,
      notes: formData.notes || '',
      offline_uuid: uuid,
    };

    try {
      if (!navigator.onLine) {
        await addOfflineAction('CREATE_PAYMENT', payload);
        await saveLocalReceipt({
          offlineUuid: uuid,
          receiptNumber,
          studentId: selectedStudent.id,
          schoolName: activeSchool?.name || 'École',
          schoolCountry: activeSchool?.country || '',
          schoolCity: activeSchool?.city || '',
          schoolEmail: activeSchool?.email || '',
          schoolPhone: activeSchool?.phone || '',
          educationSystem: activeSchool?.education_system || 'fr',
          logoUrl: activeSchool?.logo_url || '',
          studentName: selectedStudent.nom_complet,
          matricule: selectedStudent.matricule,
          className: selectedStudent.classe_nom || '',
          amount: formData.amount,
          feeType: fee?.name,
          paymentMethod: methodLabel,
          notes: formData.notes || '',
          session: activeSchool?.current_year || '',
          cashier: displayUserName(user, ''),
          createdAt: new Date().toISOString(),
        });
        setOfflineUuid(uuid);
        setQueuedOffline(true);
        setCreatedTx({
          receipt_number: receiptNumber,
          amount: formData.amount,
          fee_type_nom: fee?.name,
          payment_method_display: methodLabel,
          offline_uuid: uuid,
        });
        if (isPostHogConfigured) posthog.capture('student_payment_recorded', {
          recording_mode: 'queued_offline',
          payment_method: formData.paymentMethod,
          amount: Number(formData.amount),
        });
      } else {
        const tx = await createTransaction(payload);
        setCreatedTx(tx);
        if (isPostHogConfigured) posthog.capture('student_payment_recorded', {
          recording_mode: 'online',
          payment_method: formData.paymentMethod,
          amount: Number(formData.amount),
        });
        setQueuedOffline(false);
        setOfflineUuid(null);
      }
    } catch (err) {
      const msg =
        err.response?.data?.error ||
        err.response?.data?.detail ||
        Object.values(err.response?.data || {})?.[0]?.[0] ||
        t('errors.paymentFailed');
      setError(typeof msg === 'string' ? msg : t('errors.paymentFailed'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDownloadReceipt = async () => {
    if (!createdTx?.id) return;
    try {
      const blob = await downloadReceiptPdf(createdTx.id);
      downloadBlob(blob, `${createdTx.receipt_number || 'recu'}.pdf`);
    } catch {
      setError(t('errors.downloadReceiptFailed'));
    }
  };

  const handlePrintOfflineReceipt = async () => {
    try {
      const uuid = offlineUuid || createdTx?.offline_uuid;
      const stored = uuid ? await getLocalReceipt(uuid) : null;
      const fee = feeTypes.find((f) => String(f.id) === String(formData.feeTypeId));
      const paid = Number(stored?.amount || createdTx?.amount || formData.amount || 0);
      const due = Number(fee?.amount || 0);
      const reste = due > 0 ? Math.max(0, due - paid) : null;

      printOfflineReceipt({
        schoolName: stored?.schoolName || activeSchool?.name || 'École',
        schoolCountry: stored?.schoolCountry || activeSchool?.country || '',
        schoolCity: stored?.schoolCity || activeSchool?.city || '',
        schoolEmail: stored?.schoolEmail || activeSchool?.email || '',
        schoolPhone: stored?.schoolPhone || activeSchool?.phone || '',
        educationSystem: stored?.educationSystem || activeSchool?.education_system || 'fr',
        logoUrl: stored?.logoUrl || activeSchool?.logo_url || '',
        studentName: stored?.studentName || selectedStudent?.nom_complet,
        matricule: stored?.matricule || selectedStudent?.matricule,
        gender: stored?.gender || (
          selectedStudent?.sexe === 'F'
            ? t('common.female', { defaultValue: 'Féminin' })
            : selectedStudent?.sexe === 'M'
              ? t('common.male', { defaultValue: 'Masculin' })
              : ''
        ),
        className: stored?.className || selectedStudent?.classe_nom || '',
        track: stored?.track || (
          selectedStudent?.track === 'technical'
            ? t('students.trackTechnical', { defaultValue: 'Technique' })
            : selectedStudent?.track === 'general'
              ? t('students.trackGeneral', { defaultValue: 'Général' })
              : ''
        ),
        amount: formatMoney(stored?.amount || createdTx?.amount || formData.amount),
        feeType: stored?.feeType || createdTx?.fee_type_nom || fee?.name,
        remaining: reste != null ? formatMoney(reste) : '',
        paymentMethod:
          stored?.paymentMethod
          || createdTx?.payment_method_display
          || paymentMethods.find((m) => m.value === formData.paymentMethod)?.label,
        receiptNumber: stored?.receiptNumber || createdTx?.receipt_number,
        session: stored?.session || activeSchool?.current_year || '',
        cashier: stored?.cashier || displayUserName(user, ''),
        offlineUuid: uuid,
        notes: stored?.notes ?? formData.notes,
        createdAt: stored?.createdAt || new Date().toISOString(),
      });
    } catch {
      setError(t('finances.popupBlocked'));
    }
  };

  if (createdTx) {
    const feeLabel =
      createdTx.fee_type_nom ||
      feeTypes.find((f) => String(f.id) === String(formData.feeTypeId))?.name ||
      '—';
    const methodLabel =
      createdTx.payment_method_display ||
      paymentMethods.find((m) => m.value === formData.paymentMethod)?.label ||
      formData.paymentMethod;

    return (
      <div className="max-w-2xl mx-auto mt-10">
        <div className="glass-light rounded-2xl p-8 text-center space-y-6">
          <div className="w-20 h-20 bg-green-100 text-green-500 rounded-full flex items-center justify-center mx-auto mb-6">
            <CheckCircle className="w-10 h-10" />
          </div>
          <h2 className="text-3xl font-bold text-gray-900">
            {queuedOffline ? t('finances.queuedTitle') : t('finances.recordedTitle')}
          </h2>
          <p className="text-gray-500 text-lg">
            {t('finances.paymentFor', {
              amount: formatMoney(createdTx.amount || formData.amount),
              student: selectedStudent?.nom_complet,
            })}
            {queuedOffline ? t('finances.willSync') : '.'}
          </p>
          <div className="p-4 bg-gray-50 rounded-lg border border-gray-200 inline-block text-left">
            <p className="text-sm text-gray-600">
              <span className="font-semibold w-24 inline-block">{t('common.reference')} :</span> {createdTx.receipt_number}
            </p>
            <p className="text-sm text-gray-600">
              <span className="font-semibold w-24 inline-block">{t('common.feeType')} :</span> {feeLabel}
            </p>
            <p className="text-sm text-gray-600">
              <span className="font-semibold w-24 inline-block">{t('common.method')} :</span> {methodLabel}
            </p>
          </div>
          <div className="pt-6 flex flex-col sm:flex-row justify-center gap-4">
            {!queuedOffline && createdTx.id && (
              <button
                type="button"
                className="bg-primary text-white px-6 py-3 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex items-center justify-center"
                onClick={handleDownloadReceipt}
              >
                <FileText className="w-5 h-5 mr-2" />
                {t('finances.downloadReceiptPdf')}
              </button>
            )}
            {queuedOffline && (
              <button
                type="button"
                className="bg-primary text-white px-6 py-3 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex items-center justify-center"
                onClick={handlePrintOfflineReceipt}
              >
                <Printer className="w-5 h-5 mr-2" />
                {t('finances.printOfflineReceipt')}
              </button>
            )}
            <button
              type="button"
              className="bg-white border border-gray-300 text-gray-700 px-6 py-3 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm"
              onClick={() => navigate('/finances')}
            >
              {t('finances.backToFinances')}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div className="flex items-center space-x-4">
        <button
          type="button"
          onClick={() => navigate('/finances')}
          className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('finances.paymentFormTitle')}</h1>
          <p className="text-gray-500 text-sm mt-1">{t('finances.paymentFormLede')}</p>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}

      <div className="glass-light rounded-2xl overflow-hidden">
        <div className="flex items-center border-b border-gray-100">
          <div
            className={`flex-1 py-4 text-center font-medium text-sm ${step === 1 ? 'text-primary border-b-2 border-primary bg-primary/5' : 'text-gray-500 bg-gray-50 cursor-pointer hover:bg-gray-100'}`}
            onClick={() => setStep(1)}
          >
            {t('finances.stepSelectStudent')}
          </div>
          <div
            className={`flex-1 py-4 text-center font-medium text-sm ${step === 2 ? 'text-primary border-b-2 border-primary bg-primary/5' : 'text-gray-400 bg-gray-50'}`}
          >
            {t('finances.stepPaymentDetails')}
          </div>
        </div>

        <div className="p-6 md:p-8">
          {step === 1 && (
            <div className="space-y-6">
              <label className="block text-sm font-medium text-gray-700">{t('finances.searchStudent')}</label>
              <div className="flex space-x-3">
                <div className="relative flex-1">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <Search className="h-5 w-5 text-gray-400" />
                  </div>
                  <input
                    type="text"
                    className="block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary text-base shadow-sm"
                    placeholder={t('finances.searchStudentPlaceholder')}
                    value={studentSearch}
                    onChange={(e) => setStudentSearch(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), handleSearch())}
                  />
                </div>
                <button
                  type="button"
                  onClick={handleSearch}
                  disabled={searching}
                  className="bg-primary text-white px-6 py-3 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm disabled:opacity-60"
                >
                  {searching ? '…' : t('common.searchAction')}
                </button>
              </div>

              <div className="mt-2 space-y-2">
                {searchResults.length === 0 && studentSearch && !searching && (
                  <p className="text-sm text-gray-500">{t('finances.noStudentFound')}</p>
                )}
                {searchResults.map((student) => (
                  <div
                    key={student.id}
                    className="flex items-center justify-between border border-gray-200 rounded-lg p-4 bg-gray-50"
                  >
                    <div className="flex items-center space-x-4">
                      <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold">
                        {(student.prenom?.[0] || '') + (student.nom?.[0] || '')}
                      </div>
                      <div>
                        <p className="font-bold text-gray-900">{student.nom_complet}</p>
                        <p className="text-sm text-gray-500">
                          {student.matricule} • {student.classe_nom || t('common.withoutClass')}
                        </p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => selectStudent(student)}
                      className="text-primary font-medium text-sm hover:underline"
                    >
                      {t('finances.selectStudent')}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {step === 2 && selectedStudent && (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="bg-primary/5 border border-primary/20 rounded-lg p-4 mb-6">
                <p className="text-sm text-primary font-medium">{t('finances.selectedStudent')}</p>
                <p className="font-bold text-gray-900 text-lg">{selectedStudent.nom_complet}</p>
                <p className="text-sm text-gray-500">
                  {selectedStudent.matricule} • {selectedStudent.classe_nom || t('common.withoutClass')}
                </p>
                <button type="button" className="text-sm text-gray-500 underline mt-1" onClick={() => setStep(1)}>
                  {t('common.changeStudent')}
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('finances.feeTypeLabel')}</label>
                  <select
                    name="feeTypeId"
                    value={formData.feeTypeId}
                    onChange={handleChange}
                    required
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                  >
                    <option value="">{t('finances.selectFeeType')}</option>
                    {feeTypes.map((fee) => {
                      const bal = balancesByFeeId[String(fee.id)];
                      const label = fee.display_name || fee.name;
                      const rem = bal != null ? Number(bal.remaining) : null;
                      const suffix = rem != null
                        ? ` — ${t('finances.remainingShort', { amount: formatMoney(rem) })}`
                        : ` (${formatMoney(fee.amount)})`;
                      return (
                        <option key={fee.id} value={fee.id}>
                          {label}{suffix}
                        </option>
                      );
                    })}
                  </select>
                  {formData.feeTypeId && balancesByFeeId[String(formData.feeTypeId)] ? (
                    <p className="mt-1 text-xs text-slate-600">
                      {t('finances.feeBalanceHint', {
                        due: formatMoney(balancesByFeeId[String(formData.feeTypeId)].amount_due),
                        paid: formatMoney(balancesByFeeId[String(formData.feeTypeId)].amount_paid),
                        remaining: formatMoney(balancesByFeeId[String(formData.feeTypeId)].remaining),
                      })}
                    </p>
                  ) : null}
                  {feeTypes.length === 0 ? (
                    <p className="mt-1 text-xs text-amber-700">{t('finances.noFeeTypes')}</p>
                  ) : null}
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('finances.amountFcfa')}</label>
                  <div className="relative">
                    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                      <CreditCard className="h-4 w-4 text-gray-400" />
                    </div>
                    <input
                      type="number"
                      name="amount"
                      value={formData.amount}
                      onChange={handleChange}
                      required
                      min="1"
                      className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                      placeholder={t('finances.amountPlaceholder')}
                    />
                  </div>
                </div>

                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('finances.paymentMethod')}</label>
                  <select
                    name="paymentMethod"
                    value={formData.paymentMethod}
                    onChange={handleChange}
                    required
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                  >
                    {paymentMethods.map((m) => (
                      <option key={m.value} value={m.value}>
                        {m.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">{t('finances.notes')}</label>
                <textarea
                  name="notes"
                  value={formData.notes}
                  onChange={handleChange}
                  rows="3"
                  className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                  placeholder={t('finances.notesPlaceholder')}
                />
              </div>

              <div className="pt-4 flex justify-end">
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="bg-primary text-white px-6 py-2.5 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex items-center text-sm disabled:opacity-60"
                >
                  {isSubmitting ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
                  {isSubmitting ? t('common.saving') : t('finances.savePayment')}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};

export default PaymentForm;
