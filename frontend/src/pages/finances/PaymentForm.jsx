import Select from '../../components/Select';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Search, CheckCircle, CreditCard, FileText, Printer, Save, Loader2, X, ArrowRightLeft } from 'lucide-react';
import {
  addOfflineAction,
  getFeeTypesOffline,
  getLocalReceipt,
  saveLocalReceipt,
  searchStudentsOffline,
  upsertStudentsCache,
} from '../../services/db';
import { createTransaction, downloadReceiptPdf, fetchFeeTypes, fetchStudentFeeBalances } from '../../services/financeService';
import { fetchStudentsList, fetchClassesList } from '../../services/classesService';
import { fetchStudentDetail, updateStudent } from '../../services/studentService';
import { useAuth } from '../../context/AuthContext';
import { downloadBlob, formatMoney } from '../../utils/format';
import { printOfflineReceipt } from '../../utils/offlineReceipt';
import { displayUserName } from '../../utils/userDisplay';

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
  // Clé d'idempotence du paiement en cours (conservée entre les retries)
  const idempotencyRef = useRef(null);
  const [feeTypes, setFeeTypes] = useState([]);
  const [balancesByFeeId, setBalancesByFeeId] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [createdTx, setCreatedTx] = useState(null);
  const [queuedOffline, setQueuedOffline] = useState(false);
  const [offlineUuid, setOfflineUuid] = useState(null);

  // Quick class switcher (pour les paliers d'orientation ou réassignations à la rentrée)
  const [isSwitchingClass, setIsSwitchingClass] = useState(false);
  const [schoolClasses, setSchoolClasses] = useState([]);
  const [targetClassId, setTargetClassId] = useState('');
  const [savingClass, setSavingClass] = useState(false);
  const [classSwitchSuccess, setClassSwitchSuccess] = useState('');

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
          classe: s.classe,
          classe_nom: s.classe_nom || s.classe?.nom,
          pending_orientation: s.pending_orientation || null,
          prenom: s.prenom,
          nom: s.nom,
        });
        if (!s.classe && !s.classe_nom) {
          setIsSwitchingClass(true);
          loadSchoolClasses();
        }
        setStep(2);
      } catch {
        /* ignore — l'admin peut chercher manuellement */
      }
    })();
    return () => { cancelled = true; };
  }, [searchParams]);

  // Recherche automatique / suggestions en direct avec debounce
  useEffect(() => {
    const q = studentSearch.trim();
    if (!q) {
      setSearchResults([]);
      setSearching(false);
      return undefined;
    }

    let cancelled = false;
    const timer = setTimeout(async () => {
      setSearching(true);
      setError('');
      try {
        if (!navigator.onLine) {
          const offlineRes = await searchStudentsOffline(q);
          if (!cancelled) setSearchResults(offlineRes);
        } else {
          const data = await fetchStudentsList({ search: q, page_size: 15, active: true });
          if (!cancelled) {
            const results = data?.results || (Array.isArray(data) ? data : []);
            setSearchResults(results);
            void upsertStudentsCache(results);
          }
        }
      } catch {
        try {
          const offlineRes = await searchStudentsOffline(q);
          if (!cancelled) setSearchResults(offlineRes);
        } catch {
          if (!cancelled) {
            setError(t('errors.searchStudentsFailed'));
            setSearchResults([]);
          }
        }
      } finally {
        if (!cancelled) setSearching(false);
      }
    }, 250);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [studentSearch, t]);

  const handleSearch = async () => {
    const q = studentSearch.trim();
    if (!q) return;
    setSearching(true);
    setError('');
    try {
      if (!navigator.onLine) {
        setSearchResults(await searchStudentsOffline(q));
      } else {
        const data = await fetchStudentsList({ search: q, page_size: 25, active: true });
        const results = data?.results || (Array.isArray(data) ? data : []);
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
    if (!student?.classe && !student?.classe_nom) {
      setIsSwitchingClass(true);
      setTargetClassId('');
      loadSchoolClasses();
    } else {
      setIsSwitchingClass(false);
    }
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

  const loadSchoolClasses = async () => {
    if (schoolClasses.length > 0) return;
    try {
      const data = await fetchClassesList({ active: true });
      const list = Array.isArray(data) ? data : data?.results || [];
      setSchoolClasses(list);
    } catch {
      /* ignore */
    }
  };

  const handleQuickClassSwitch = async () => {
    if (!targetClassId || !selectedStudent?.id) return;
    setSavingClass(true);
    setError('');
    setClassSwitchSuccess('');
    try {
      await updateStudent(selectedStudent.id, { classe: Number(targetClassId) });
      const chosen = schoolClasses.find((c) => String(c.id) === String(targetClassId));
      setSelectedStudent((prev) => ({
        ...prev,
        classe: Number(targetClassId),
        classe_id: Number(targetClassId),
        classe_nom: chosen?.nom || prev.classe_nom,
        pending_orientation: null,
      }));
      setIsSwitchingClass(false);
      setTargetClassId('');
      setClassSwitchSuccess(t('finances.classSwitchSuccess', 'Classe mise à jour avec succès'));
      // Rafraîchir les soldes et types de frais pour la nouvelle classe
      if (navigator.onLine) {
        try {
          const [fees, balData] = await Promise.all([
            fetchFeeTypes({ active: true }),
            fetchStudentFeeBalances(selectedStudent.id),
          ]);
          setFeeTypes(fees?.results || (Array.isArray(fees) ? fees : []));
          const map = {};
          for (const row of balData?.balances || []) {
            map[String(row.fee_type_id)] = row;
          }
          setBalancesByFeeId(map);
        } catch {
          /* ignore */
        }
      }
      setTimeout(() => setClassSwitchSuccess(''), 4000);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || t('errors.generic'));
    } finally {
      setSavingClass(false);
    }
  };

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
    // Garde anti double-soumission (double-clic, touche Entrée…)
    if (isSubmitting) return;
    if (!selectedStudent || !formData.feeTypeId) return;
    setIsSubmitting(true);
    setError('');

    /**
     * Idempotence : la clé (offline_uuid) est générée UNE fois par intention
     * de paiement et RÉUTILISÉE entre les retries. Une perte de réseau
     * suivie d'une relance renvoie la MÊME transaction côté serveur
     * (dédup + contrainte unique DB) au lieu d'un second débit. La clé est
     * régénérée seulement si le contenu du paiement change, et consommée
     * après un succès.
     */
    const fingerprint = JSON.stringify([
      selectedStudent.id,
      formData.feeTypeId,
      formData.amount,
      formData.paymentMethod,
      formData.notes || '',
    ]);
    if (!idempotencyRef.current || idempotencyRef.current.fingerprint !== fingerprint) {
      idempotencyRef.current = { fingerprint, uuid: crypto.randomUUID() };
    }
    const uuid = idempotencyRef.current.uuid;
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
        idempotencyRef.current = null; // intention consommée
        setCreatedTx({
          receipt_number: receiptNumber,
          amount: formData.amount,
          fee_type_nom: fee?.name,
          payment_method_display: methodLabel,
          offline_uuid: uuid,
        });
      } else {
        const tx = await createTransaction(payload);
        setCreatedTx(tx);
        setQueuedOffline(false);
        setOfflineUuid(null);
        idempotencyRef.current = null; // intention consommée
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
                    className="block w-full pl-10 pr-10 py-3 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary text-base shadow-sm"
                    placeholder={t('finances.searchStudentPlaceholder')}
                    value={studentSearch}
                    onChange={(e) => setStudentSearch(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), handleSearch())}
                    autoFocus
                  />
                  {searching ? (
                    <div className="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
                      <Loader2 className="h-5 w-5 text-primary animate-spin" />
                    </div>
                  ) : studentSearch ? (
                    <button
                      type="button"
                      onClick={() => { setStudentSearch(''); setSearchResults([]); }}
                      className="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  ) : null}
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

              {/* Suggestions / Résultats en direct */}
              <div className="mt-2 space-y-2">
                {searchResults.length === 0 && studentSearch.trim() && !searching && (
                  <div className="text-center py-6 text-gray-500 bg-gray-50 rounded-lg border border-dashed border-gray-200">
                    <p className="text-sm">{t('finances.noStudentFound')}</p>
                    <p className="text-xs text-gray-400 mt-1">Tapez simplement le nom ou le prénom de l'élève pour voir les suggestions</p>
                  </div>
                )}
                {searchResults.length > 0 && (
                  <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
                    {t('finances.studentSuggestions', {
                      count: searchResults.length,
                      defaultValue: `Suggestions d'élèves (${searchResults.length})`,
                    })}
                  </p>
                )}
                <div className="space-y-2 max-h-[440px] overflow-y-auto">
                  {searchResults.map((student) => (
                    <div
                      key={student.id}
                      onClick={() => selectStudent(student)}
                      className="flex items-center justify-between border border-gray-200 hover:border-primary/50 hover:bg-primary/[0.03] rounded-xl p-3.5 bg-gray-50/60 cursor-pointer transition-all duration-150 group"
                    >
                      <div className="flex items-center space-x-3.5">
                        <div className="w-10 h-10 rounded-full bg-primary/10 group-hover:bg-primary/20 flex items-center justify-center text-primary font-bold text-sm transition-colors">
                          {(student.prenom?.[0] || '') + (student.nom?.[0] || '')}
                        </div>
                        <div>
                          <p className="font-bold text-gray-900 group-hover:text-primary transition-colors">
                            {student.nom_complet}
                          </p>
                          <p className="text-xs text-gray-500 flex items-center gap-1.5 flex-wrap">
                            <span className="font-mono font-medium">{student.matricule}</span>
                            <span>•</span>
                            {student.pending_orientation ? (
                              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-900 border border-amber-300">
                                ⏳ {t('finances.pendingOrientationBadge', {
                                  level: student.pending_orientation.target_level_label || '',
                                  defaultValue: `Admis en ${student.pending_orientation.target_level_label || 'classe sup.'} · Choix de classe requis`,
                                })}
                              </span>
                            ) : (
                              <span>{student.classe_nom || t('common.withoutClass')}</span>
                            )}
                          </p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => { e.stopPropagation(); selectStudent(student); }}
                        className="bg-primary/10 group-hover:bg-primary group-hover:text-white text-primary text-xs font-semibold px-3.5 py-1.5 rounded-lg transition-all"
                      >
                        {t('finances.selectStudent')}
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {step === 2 && selectedStudent && (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="bg-primary/5 border border-primary/20 rounded-xl p-4 mb-6 transition-all">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-semibold text-primary uppercase tracking-wider">{t('finances.selectedStudent')}</p>
                    <p className="font-bold text-gray-900 text-lg mt-0.5">{selectedStudent.nom_complet}</p>
                    <div className="flex items-center gap-2 mt-1 text-sm text-gray-600 flex-wrap">
                      <span className="font-mono font-medium">{selectedStudent.matricule}</span>
                      <span>•</span>
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-primary/10 text-primary">
                        {selectedStudent.classe_nom || t('common.withoutClass')}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <button
                      type="button"
                      onClick={() => {
                        setIsSwitchingClass((v) => !v);
                        loadSchoolClasses();
                      }}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-white border border-primary/30 text-primary hover:bg-primary/5 shadow-xs transition"
                      title={t('finances.changeClassStreamHelp', 'Modifier la classe/filière de l’élève à l’inscription')}
                    >
                      <ArrowRightLeft className="w-3.5 h-3.5" />
                      {t('finances.changeClassStream', 'Changer de classe / filière')}
                    </button>
                    <button
                      type="button"
                      className="px-3 py-1.5 text-xs font-medium rounded-lg text-gray-600 bg-white border border-gray-200 hover:bg-gray-50 transition"
                      onClick={() => setStep(1)}
                    >
                      {t('common.changeStudent')}
                    </button>
                  </div>
                </div>

                {!selectedStudent.classe_nom && !selectedStudent.classe && (
                  <div className="mt-3 p-3 rounded-xl bg-amber-50 border border-amber-300 text-amber-950 text-xs space-y-1">
                    <p className="font-bold">
                      ⏳ {t('finances.orientationRequiredTitle', 'Choix de classe / filière requis avant encaissement')}
                    </p>
                    <p className="text-amber-800">
                      {selectedStudent.pending_orientation?.target_level_label
                        ? t('finances.orientationRequiredDesc', {
                            level: selectedStudent.pending_orientation.target_level_label,
                            defaultValue: `Cet élève a été promu en ${selectedStudent.pending_orientation.target_level_label} et n’a pas encore choisi sa série/filière. Sélectionnez sa classe ci-dessous pour charger ses frais exacts.`,
                          })
                        : t('finances.classRequiredDesc', 'Cet élève n’est affecté à aucune classe. Sélectionnez sa classe ci-dessous avant d’enregistrer le paiement.')}
                    </p>
                  </div>
                )}

                {isSwitchingClass && (
                  <div className="mt-3.5 pt-3.5 border-t border-primary/15 bg-white/70 -mx-4 -mb-4 p-4 rounded-b-xl space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-gray-700">
                        {t('finances.quickSwitchClassTitle', 'Réaffecter l’élève vers une autre classe :')}
                      </span>
                      <button
                        type="button"
                        onClick={() => setIsSwitchingClass(false)}
                        className="text-gray-400 hover:text-gray-600 text-xs"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                    <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
                      <select
                        value={targetClassId}
                        onChange={(e) => setTargetClassId(e.target.value)}
                        className="flex-1 text-xs border border-gray-300 rounded-lg px-3 py-2 bg-white text-gray-800 focus:ring-primary focus:border-primary shadow-xs"
                        disabled={savingClass}
                      >
                        <option value="">{t('finances.selectTargetClass', '-- Sélectionner une classe cible --')}</option>
                        {schoolClasses.map((c) => (
                          <option key={c.id} value={c.id}>
                            {c.nom} {c.code && c.code !== c.nom ? `(${c.code})` : ''}
                          </option>
                        ))}
                      </select>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          disabled={!targetClassId || savingClass}
                          onClick={handleQuickClassSwitch}
                          className="px-3.5 py-2 text-xs font-semibold rounded-lg bg-primary text-white hover:bg-primary-hover disabled:opacity-50 transition shadow-xs flex items-center justify-center gap-1.5 min-w-[90px]"
                        >
                          {savingClass ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
                          {t('common.save', 'Enregistrer')}
                        </button>
                        <button
                          type="button"
                          onClick={() => setIsSwitchingClass(false)}
                          className="px-3 py-2 text-xs font-medium rounded-lg text-gray-600 bg-gray-100 hover:bg-gray-200 transition"
                        >
                          {t('common.cancel', 'Annuler')}
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {classSwitchSuccess && (
                  <div className="mt-3 px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium flex items-center gap-1.5 animate-fadeIn">
                    <CheckCircle className="w-4 h-4 text-emerald-600 shrink-0" />
                    <span>{classSwitchSuccess}</span>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('finances.feeTypeLabel')}</label>
                  <Select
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
                  </Select>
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
                  <Select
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
                  </Select>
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

              <div className="pt-4 flex flex-col sm:flex-row items-end sm:items-center justify-end gap-3">
                {!selectedStudent.classe_nom && !selectedStudent.classe && (
                  <span className="text-xs font-semibold text-amber-800">
                    {t('finances.assignClassBeforePay', 'Veuillez d’abord enregistrer la classe de l’élève ci-dessus.')}
                  </span>
                )}
                <button
                  type="submit"
                  disabled={isSubmitting || (!selectedStudent.classe_nom && !selectedStudent.classe)}
                  className="bg-primary text-white px-6 py-2.5 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex items-center text-sm disabled:opacity-50 disabled:cursor-not-allowed"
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
