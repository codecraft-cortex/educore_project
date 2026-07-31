import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Search, CheckCircle, CreditCard, FileText, Save, Loader2 } from 'lucide-react';
import { addOfflineAction } from '../../services/db';
import { createTransaction, downloadReceiptPdf, fetchFeeTypes } from '../../services/financeService';
import { fetchStudentsList } from '../../services/classesService';
import { downloadBlob, formatMoney } from '../../utils/format';

const PaymentForm = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [studentSearch, setStudentSearch] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [feeTypes, setFeeTypes] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [createdTx, setCreatedTx] = useState(null);
  const [queuedOffline, setQueuedOffline] = useState(false);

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
    fetchFeeTypes({ active: true })
      .then((data) => setFeeTypes(Array.isArray(data) ? data : []))
      .catch(() => setFeeTypes([]));
  }, []);

  const handleSearch = async () => {
    const q = studentSearch.trim();
    if (!q) return;
    setSearching(true);
    setError('');
    try {
      const data = await fetchStudentsList({ search: q, page_size: 20, active: true });
      setSearchResults(data.results || []);
    } catch {
      setError(t('errors.searchStudentsFailed'));
      setSearchResults([]);
    } finally {
      setSearching(false);
    }
  };

  const selectStudent = (student) => {
    setSelectedStudent(student);
    setStep(2);
    setError('');
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => {
      const next = { ...prev, [name]: value };
      if (name === 'feeTypeId') {
        const fee = feeTypes.find((f) => String(f.id) === String(value));
        if (fee && !prev.amount) next.amount = String(fee.amount);
      }
      return next;
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedStudent || !formData.feeTypeId) return;
    setIsSubmitting(true);
    setError('');

    const offlineUuid = crypto.randomUUID();
    const payload = {
      student_id: selectedStudent.id,
      fee_type_id: Number(formData.feeTypeId),
      amount: formData.amount,
      payment_method: formData.paymentMethod,
      notes: formData.notes || '',
      offline_uuid: offlineUuid,
    };

    try {
      if (!navigator.onLine) {
        await addOfflineAction('CREATE_PAYMENT', payload);
        setQueuedOffline(true);
        setCreatedTx({
          receipt_number: t('finances.offlineRef'),
          amount: formData.amount,
          fee_type_nom: feeTypes.find((f) => String(f.id) === String(formData.feeTypeId))?.name,
          payment_method_display: paymentMethods.find((m) => m.value === formData.paymentMethod)?.label,
        });
      } else {
        const tx = await createTransaction(payload);
        setCreatedTx(tx);
        setQueuedOffline(false);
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
                    {feeTypes.map((fee) => (
                      <option key={fee.id} value={fee.id}>
                        {fee.name} ({formatMoney(fee.amount)})
                      </option>
                    ))}
                  </select>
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
