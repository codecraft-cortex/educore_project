import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Loader2, Pencil, Plus, Trash2 } from 'lucide-react';
import {
  createFeeType,
  deactivateFeeType,
  fetchFeeTypes,
  fetchRecurringFeesChecklist,
  updateFeeType,
} from '../../services/financeService';
import { fetchClassesList } from '../../services/classesService';
import { formatMoney } from '../../utils/format';

const EMPTY_FORM = {
  name: '',
  amount: '',
  description: '',
  is_active: true,
  is_recurring: false,
  category: 'standard',
};

const EMPTY_TRANCHE = () => ({
  key: `${Date.now()}-${Math.random()}`,
  id: null,
  name: '',
  amount: '',
  due_month: '',
  due_year: '',
});

const MONTH_OPTIONS = [
  { value: 1, key: 'jan' },
  { value: 2, key: 'feb' },
  { value: 3, key: 'mar' },
  { value: 4, key: 'apr' },
  { value: 5, key: 'may' },
  { value: 6, key: 'jun' },
  { value: 7, key: 'jul' },
  { value: 8, key: 'aug' },
  { value: 9, key: 'sep' },
  { value: 10, key: 'oct' },
  { value: 11, key: 'nov' },
  { value: 12, key: 'dec' },
];

/** Form 4/5 / L6 / U6 Arts–Science streams → montant par classe ; sinon par niveau. */
const STREAM_VARIANT_CODES = new Set(['ARTS', 'SCIENCE', 'LSA', 'LSS', 'USA', 'USS']);

function isStreamClass(cl) {
  const variant = String(cl?.variant_code || '').trim().toUpperCase();
  if (STREAM_VARIANT_CODES.has(variant)) return true;
  const serie = String(cl?.serie_nom || '').trim().toUpperCase();
  if (STREAM_VARIANT_CODES.has(serie)) return true;
  const nom = String(cl?.nom || '').trim().toUpperCase();
  if (STREAM_VARIANT_CODES.has(nom)) return true;
  const tokens = new Set(nom.replace(/-/g, ' ').split(/\s+/).filter(Boolean));
  for (const code of STREAM_VARIANT_CODES) {
    if (tokens.has(code)) return true;
  }
  return false;
}

const now = new Date();

const FeeTypesSettings = () => {
  const { t } = useTranslation();
  const [feeTypes, setFeeTypes] = useState([]);
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [tranches, setTranches] = useState([]);
  /** @type {Record<string, string>} classeId → montant (streams Arts/Science) */
  const [classAmounts, setClassAmounts] = useState({});
  /** @type {Record<string, string>} niveauId → montant (niveaux ABC / groupes) */
  const [niveauAmounts, setNiveauAmounts] = useState({});
  const [checkYear, setCheckYear] = useState(now.getFullYear());
  const [checkMonth, setCheckMonth] = useState(now.getMonth() + 1);
  const [checklist, setChecklist] = useState(null);
  const [checkBusy, setCheckBusy] = useState(false);

  const loadFeeTypes = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [feesData, classesData] = await Promise.all([
        fetchFeeTypes({ active: undefined }),
        fetchClassesList({ active: true }).catch(() => []),
      ]);
      setFeeTypes(Array.isArray(feesData) ? feesData : feesData.results || []);
      const classList = Array.isArray(classesData)
        ? classesData
        : classesData.results || [];
      setClasses(classList);
    } catch {
      setError(t('errors.loadFailed'));
      setFeeTypes([]);
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadFeeTypes();
  }, [loadFeeTypes]);

  const streamClasses = useMemo(() => {
    return [...classes]
      .filter(isStreamClass)
      .sort((a, b) => {
        const na = a.niveau_nom || '';
        const nb = b.niveau_nom || '';
        if (na !== nb) return na.localeCompare(nb, 'fr');
        return (a.nom || '').localeCompare(b.nom || '', 'fr');
      });
  }, [classes]);

  const niveauRows = useMemo(() => {
    const map = new Map();
    for (const cl of classes) {
      if (isStreamClass(cl)) continue;
      const nid = cl.niveau;
      if (nid == null) continue;
      const key = String(nid);
      if (!map.has(key)) {
        map.set(key, {
          id: nid,
          nom: cl.niveau_nom || `#${nid}`,
        });
      }
    }
    return [...map.values()].sort((a, b) =>
      (a.nom || '').localeCompare(b.nom || '', 'fr'),
    );
  }, [classes]);

  const pensions = useMemo(
    () => feeTypes.filter((f) => f.category === 'pension'),
    [feeTypes],
  );
  const otherFees = useMemo(
    () => feeTypes.filter((f) => f.category !== 'pension'),
    [feeTypes],
  );

  const trancheSum = useMemo(
    () => tranches.reduce((acc, tr) => acc + (Number(tr.amount) || 0), 0),
    [tranches],
  );
  const pensionAmount = Number(form.amount) || 0;
  const tranchesMatch =
    form.category !== 'pension'
    || tranches.length === 0
    || trancheSum === pensionAmount;

  const openCreate = (category = 'standard') => {
    setEditingId(null);
    setForm({ ...EMPTY_FORM, category });
    setTranches(category === 'pension' ? [EMPTY_TRANCHE(), EMPTY_TRANCHE(), EMPTY_TRANCHE()] : []);
    setClassAmounts({});
    setNiveauAmounts({});
    setShowForm(true);
    setError('');
  };

  const openEdit = (ft) => {
    setEditingId(ft.id);
    setForm({
      name: ft.name || '',
      amount: String(ft.amount ?? ''),
      description: ft.description || '',
      is_active: ft.is_active !== false,
      is_recurring: Boolean(ft.is_recurring),
      category: ft.category || 'standard',
    });
    if (ft.category === 'pension') {
      const list = Array.isArray(ft.installments) ? ft.installments : [];
      setTranches(
        list.length
          ? list.map((tr) => ({
            key: `id-${tr.id}`,
            id: tr.id,
            name: tr.name || '',
            amount: String(tr.amount ?? ''),
            is_active: tr.is_active !== false,
            due_month: tr.due_month != null ? String(tr.due_month) : '',
            due_year: tr.due_year != null ? String(tr.due_year) : '',
          }))
          : [],
      );
    } else {
      setTranches([]);
    }
    const ca = {};
    if (Array.isArray(ft.class_amounts)) {
      ft.class_amounts.forEach((row) => {
        if (row.classe_id != null) ca[String(row.classe_id)] = String(row.amount ?? '');
      });
    }
    setClassAmounts(ca);
    const na = {};
    if (Array.isArray(ft.niveau_amounts)) {
      ft.niveau_amounts.forEach((row) => {
        if (row.niveau_id != null) na[String(row.niveau_id)] = String(row.amount ?? '');
      });
    }
    setNiveauAmounts(na);
    setShowForm(true);
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.category === 'pension' && tranches.length > 0 && !tranchesMatch) {
      setError(t('finances.tranchesSumMismatch'));
      return;
    }
    setBusy(true);
    setError('');
    const payload = {
      name: form.name.trim(),
      amount: Number(form.amount),
      description: form.description.trim(),
      is_active: form.is_active,
      is_recurring: form.category === 'pension' ? false : form.is_recurring,
      category: form.category,
    };
    if (form.category === 'pension') {
      payload.installments = tranches
        .filter((tr) => tr.name.trim() && Number(tr.amount) > 0)
        .map((tr, idx) => {
          const dueMonth = tr.due_month !== '' && tr.due_month != null ? Number(tr.due_month) : null;
          const dueYear = tr.due_year !== '' && tr.due_year != null ? Number(tr.due_year) : null;
          return {
            ...(tr.id ? { id: tr.id } : {}),
            name: tr.name.trim(),
            amount: Number(tr.amount),
            sort_order: idx + 1,
            is_active: tr.is_active !== false,
            due_month: dueMonth,
            due_year: dueYear,
          };
        });
      payload.class_amounts = Object.entries(classAmounts)
        .filter(([, amount]) => amount !== '' && amount != null && !Number.isNaN(Number(amount)))
        .map(([classeId, amount]) => ({
          classe_id: Number(classeId),
          amount: Number(amount),
        }));
      payload.niveau_amounts = Object.entries(niveauAmounts)
        .filter(([, amount]) => amount !== '' && amount != null && !Number.isNaN(Number(amount)))
        .map(([niveauId, amount]) => ({
          niveau_id: Number(niveauId),
          amount: Number(amount),
        }));
    }
    try {
      if (editingId) {
        await updateFeeType(editingId, payload);
      } else {
        await createFeeType(payload);
      }
      setShowForm(false);
      setEditingId(null);
      setClassAmounts({});
      setNiveauAmounts({});
      await loadFeeTypes();
    } catch (err) {
      const data = err?.response?.data;
      const msg =
        data?.installments?.[0]
        || data?.class_amounts?.[0]
        || data?.niveau_amounts?.[0]
        || data?.name?.[0]
        || data?.amount?.[0]
        || data?.error
        || t('errors.saveFailed');
      setError(typeof msg === 'string' ? msg : t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleDeactivate = async (ft) => {
    if (!window.confirm(t('finances.deactivateFeeTypeConfirm', { name: ft.name }))) return;
    setBusy(true);
    try {
      await deactivateFeeType(ft.id);
      await loadFeeTypes();
    } catch {
      setError(t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleLoadChecklist = async () => {
    setCheckBusy(true);
    setError('');
    try {
      const data = await fetchRecurringFeesChecklist({ year: checkYear, month: checkMonth });
      setChecklist(data);
    } catch (err) {
      setChecklist(null);
      setError(err?.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setCheckBusy(false);
    }
  };

  const renderFeeRow = (ft) => (
    <div
      key={ft.id}
      className={`border rounded-xl p-4 ${ft.is_active === false ? 'opacity-60 border-gray-100' : 'border-gray-200'}`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="font-semibold text-gray-900">{ft.name}</h4>
            {ft.category === 'pension' ? (
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-100">
                {t('finances.categoryPension')}
              </span>
            ) : null}
            {ft.category === 'inscription' ? (
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-100">
                {t('finances.categoryInscription')}
              </span>
            ) : null}
            {ft.is_recurring ? (
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-100">
                {t('finances.feeRecurringShort')}
              </span>
            ) : null}
            {ft.is_active === false ? (
              <span className="text-xs text-slate-500">{t('common.inactive')}</span>
            ) : null}
          </div>
          <p className="text-sm text-gray-600 mt-1">
            {formatMoney(ft.amount)}
            {ft.category === 'pension' ? (
              <span className="text-slate-400"> {t('finances.pensionDefaultShort')}</span>
            ) : null}
            {ft.category === 'pension' && Array.isArray(ft.installments) && ft.installments.filter((i) => i.is_active !== false).length > 0
              ? ` · ${t('finances.tranchesCount', { count: ft.installments.filter((i) => i.is_active !== false).length })}`
              : null}
            {ft.category === 'pension' && Array.isArray(ft.niveau_amounts) && ft.niveau_amounts.length > 0
              ? ` · ${t('finances.niveauAmountsCount', { count: ft.niveau_amounts.length })}`
              : null}
            {ft.category === 'pension' && Array.isArray(ft.class_amounts) && ft.class_amounts.length > 0
              ? ` · ${t('finances.classAmountsCount', { count: ft.class_amounts.length })}`
              : null}
          </p>
          {ft.description ? (
            <p className="text-xs text-slate-500 mt-1">{ft.description}</p>
          ) : null}
          {ft.category === 'pension' && Array.isArray(ft.niveau_amounts) && ft.niveau_amounts.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {ft.niveau_amounts.map((row) => (
                <li key={row.niveau_id} className="flex justify-between gap-4 max-w-md">
                  <span>{row.niveau_nom || `#${row.niveau_id}`}</span>
                  <span className="font-medium tabular-nums">{formatMoney(row.amount)}</span>
                </li>
              ))}
            </ul>
          ) : null}
          {ft.category === 'pension' && Array.isArray(ft.class_amounts) && ft.class_amounts.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {ft.class_amounts.map((row) => (
                <li key={row.classe_id} className="flex justify-between gap-4 max-w-md">
                  <span>{row.classe_nom || `#${row.classe_id}`}</span>
                  <span className="font-medium tabular-nums">{formatMoney(row.amount)}</span>
                </li>
              ))}
            </ul>
          ) : null}
          {ft.category === 'pension' && Array.isArray(ft.installments) && ft.installments.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {ft.installments.filter((i) => i.is_active !== false).map((tr) => (
                <li key={tr.id} className="flex justify-between gap-4 max-w-md">
                  <span>
                    {tr.name}
                    {tr.due_month && tr.due_year
                      ? ` · ${t(`finances.monthShort.${MONTH_OPTIONS.find((m) => m.value === Number(tr.due_month))?.key || 'jan'}`)} ${tr.due_year}`
                      : ''}
                  </span>
                  <span className="font-medium tabular-nums">{formatMoney(tr.amount)}</span>
                </li>
              ))}
            </ul>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => openEdit(ft)}
            className="inline-flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50"
          >
            <Pencil size={14} />
            {t('common.edit')}
          </button>
          {ft.is_active !== false ? (
            <button
              type="button"
              onClick={() => handleDeactivate(ft)}
              className="inline-flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-lg border border-red-100 text-red-700 hover:bg-red-50"
            >
              <Trash2 size={14} />
              {t('finances.deactivateFeeType')}
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-5">
      <div className="border-b border-slate-100 pb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-gray-900">{t('finances.feeTypesTitle')}</h2>
          <p className="text-sm text-slate-500 mt-0.5">{t('finances.feeTypesDesc')}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => openCreate('pension')}
            className="inline-flex items-center gap-2 bg-white border border-indigo-200 text-indigo-800 px-4 py-2 rounded-lg text-sm hover:bg-indigo-50"
          >
            <Plus size={16} />
            {t('finances.addPension')}
          </button>
          <button
            type="button"
            onClick={() => openCreate('standard')}
            className="inline-flex items-center gap-2 bg-primary text-white px-4 py-2 rounded-lg text-sm"
          >
            <Plus size={16} />
            {t('finances.addFeeType')}
          </button>
        </div>
      </div>

      {error ? (
        <p className="text-sm text-red-700 bg-red-50 rounded-xl px-3 py-2">{error}</p>
      ) : null}

      {showForm ? (
        <form onSubmit={handleSubmit} className="border border-gray-200 rounded-xl p-4 space-y-3 bg-gray-50">
          <h3 className="font-semibold text-gray-900">
            {editingId
              ? (form.category === 'pension' ? t('finances.editPension') : t('finances.editFeeType'))
              : (form.category === 'pension' ? t('finances.addPension') : t('finances.addFeeType'))}
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('finances.feeCategory')}</span>
              <select
                className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 bg-white"
                value={form.category}
                disabled={Boolean(editingId)}
                onChange={(e) => {
                  const category = e.target.value;
                  setForm((f) => ({ ...f, category, is_recurring: category === 'pension' ? false : f.is_recurring }));
                  if (category === 'pension' && tranches.length === 0) {
                    setTranches([EMPTY_TRANCHE(), EMPTY_TRANCHE(), EMPTY_TRANCHE()]);
                  }
                  if (category !== 'pension') setTranches([]);
                }}
              >
                <option value="pension">{t('finances.categoryPension')}</option>
                <option value="inscription">{t('finances.categoryInscription')}</option>
                <option value="standard">{t('finances.categoryStandard')}</option>
              </select>
            </label>
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('finances.feeName')}</span>
              <input
                required
                className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                value={form.name}
                placeholder={form.category === 'pension' ? t('finances.pensionNamePlaceholder') : ''}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              />
            </label>
          </div>

          <label className="block text-sm max-w-sm">
            <span className="text-gray-600 font-medium">
              {form.category === 'pension' ? t('finances.pensionDefaultAmount') : t('finances.amountFcfa')}
            </span>
            <input
              required
              type="number"
              min={0}
              step="1"
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
              value={form.amount}
              onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
            />
            {form.category === 'pension' ? (
              <span className="block text-xs text-slate-500 mt-1">{t('finances.pensionDefaultHint')}</span>
            ) : null}
          </label>

          <label className="block text-sm">
            <span className="text-gray-600 font-medium">{t('finances.feeDescription')}</span>
            <textarea
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 min-h-[72px]"
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
            />
          </label>

          {form.category === 'pension' ? (
            <div className="space-y-4">
              <div className="space-y-3 border border-slate-200 bg-white rounded-xl p-3">
                <div>
                  <h4 className="text-sm font-semibold text-gray-900">{t('finances.niveauAmountsTitle')}</h4>
                  <p className="text-xs text-slate-500 mt-0.5">{t('finances.niveauAmountsHint')}</p>
                </div>
                {niveauRows.length === 0 ? (
                  <p className="text-xs text-slate-500">{t('finances.niveauAmountsNoLevels')}</p>
                ) : (
                  <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                    {niveauRows.map((nv) => {
                      const nid = String(nv.id);
                      return (
                        <div
                          key={nv.id}
                          className="grid grid-cols-[1fr_140px] gap-2 items-center"
                        >
                          <div className="text-sm text-slate-800 min-w-0">
                            <span className="font-medium">{nv.nom}</span>
                          </div>
                          <input
                            type="number"
                            min={0}
                            step="1"
                            placeholder={form.amount || '—'}
                            className="w-full border border-gray-200 rounded-lg px-3 py-1.5 text-sm tabular-nums"
                            value={niveauAmounts[nid] ?? ''}
                            onChange={(e) => {
                              const amount = e.target.value;
                              setNiveauAmounts((prev) => ({ ...prev, [nid]: amount }));
                            }}
                          />
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {streamClasses.length > 0 ? (
                <div className="space-y-3 border border-slate-200 bg-white rounded-xl p-3">
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900">{t('finances.classAmountsTitle')}</h4>
                    <p className="text-xs text-slate-500 mt-0.5">{t('finances.classAmountsHint')}</p>
                  </div>
                  <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                    {streamClasses.map((cl) => {
                      const cid = String(cl.id);
                      return (
                        <div
                          key={cl.id}
                          className="grid grid-cols-[1fr_140px] gap-2 items-center"
                        >
                          <div className="text-sm text-slate-800 min-w-0">
                            <span className="font-medium">{cl.nom}</span>
                            {cl.niveau_nom ? (
                              <span className="text-xs text-slate-500 ml-1.5">{cl.niveau_nom}</span>
                            ) : null}
                          </div>
                          <input
                            type="number"
                            min={0}
                            step="1"
                            placeholder={form.amount || '—'}
                            className="w-full border border-gray-200 rounded-lg px-3 py-1.5 text-sm tabular-nums"
                            value={classAmounts[cid] ?? ''}
                            onChange={(e) => {
                              const amount = e.target.value;
                              setClassAmounts((prev) => ({ ...prev, [cid]: amount }));
                            }}
                          />
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : null}
            </div>
          ) : null}

          {form.category === 'pension' ? (
            <div className="space-y-3 border border-indigo-100 bg-white rounded-xl p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h4 className="text-sm font-semibold text-gray-900">{t('finances.tranchesTitle')}</h4>
                  <p className="text-xs text-slate-500 mt-0.5">{t('finances.tranchesHint')}</p>
                </div>
                <button
                  type="button"
                  onClick={() => setTranches((list) => [...list, EMPTY_TRANCHE()])}
                  className="text-sm inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50"
                >
                  <Plus size={14} />
                  {t('finances.addTranche')}
                </button>
              </div>

              {tranches.map((tr, idx) => (
                <div key={tr.key} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-[1fr_120px_110px_100px_auto] gap-2 items-end">
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.trancheName', { n: idx + 1 })}</span>
                    <input
                      className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                      value={tr.name}
                      placeholder={t('finances.trancheNamePlaceholder', { n: idx + 1 })}
                      onChange={(e) => {
                        const name = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, name } : row)));
                      }}
                    />
                  </label>
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.amountFcfa')}</span>
                    <input
                      type="number"
                      min={0}
                      step="1"
                      className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                      value={tr.amount}
                      onChange={(e) => {
                        const amount = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, amount } : row)));
                      }}
                    />
                  </label>
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.dueMonth')}</span>
                    <select
                      className="mt-1 w-full border border-gray-200 rounded-lg px-2 py-2 bg-white"
                      value={tr.due_month}
                      onChange={(e) => {
                        const due_month = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, due_month } : row)));
                      }}
                    >
                      <option value="">{t('finances.dueOptional')}</option>
                      {MONTH_OPTIONS.map((m) => (
                        <option key={m.value} value={m.value}>
                          {t(`finances.monthShort.${m.key}`)}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.dueYear')}</span>
                    <input
                      type="number"
                      min={2000}
                      max={2100}
                      placeholder={String(now.getFullYear())}
                      className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                      value={tr.due_year}
                      onChange={(e) => {
                        const due_year = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, due_year } : row)));
                      }}
                    />
                  </label>
                  <button
                    type="button"
                    onClick={() => setTranches((list) => list.filter((row) => row.key !== tr.key))}
                    className="mb-0.5 p-2 rounded-lg text-red-600 hover:bg-red-50"
                    aria-label={t('common.delete')}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              ))}

              <p className={`text-xs ${tranchesMatch ? 'text-slate-500' : 'text-red-600 font-medium'}`}>
                {t('finances.tranchesSum', {
                  sum: formatMoney(trancheSum),
                  total: formatMoney(pensionAmount),
                })}
                {!tranchesMatch ? ` — ${t('finances.tranchesSumMismatch')}` : ''}
              </p>
              <p className="text-xs text-slate-500">{t('finances.tranchesOptionalHint')}</p>
              <p className="text-xs text-slate-500">{t('finances.dueHint')}</p>
            </div>
          ) : (
            <div className="flex flex-wrap gap-4 text-sm">
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={form.is_active}
                  onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
                />
                {t('common.active')}
              </label>
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={form.is_recurring}
                  onChange={(e) => setForm((f) => ({ ...f, is_recurring: e.target.checked }))}
                />
                {t('finances.feeRecurring')}
              </label>
            </div>
          )}

          {form.category === 'pension' ? (
            <label className="inline-flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={form.is_active}
                onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
              />
              {t('common.active')}
            </label>
          ) : (
            <p className="text-xs text-slate-500">{t('finances.recurringFeeHint')}</p>
          )}

          <div className="flex gap-2">
            <button
              type="submit"
              disabled={busy || (form.category === 'pension' && tranches.length > 0 && !tranchesMatch)}
              className="bg-primary text-white px-4 py-2 rounded-lg text-sm disabled:opacity-50"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin inline" /> : t('common.save')}
            </button>
            <button
              type="button"
              onClick={() => { setShowForm(false); setEditingId(null); }}
              className="px-4 py-2 rounded-lg text-sm border border-gray-200"
            >
              {t('common.cancel')}
            </button>
          </div>
        </form>
      ) : null}

      <div className="border border-amber-100 bg-amber-50/60 rounded-xl p-4 space-y-3">
        <div>
          <h3 className="font-semibold text-gray-900">{t('finances.recurringChecklistTitle')}</h3>
          <p className="text-xs text-slate-600 mt-0.5">{t('finances.recurringChecklistHint')}</p>
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-sm">
            <span className="text-gray-600 block mb-1">{t('finances.month')}</span>
            <select
              value={checkMonth}
              onChange={(e) => setCheckMonth(Number(e.target.value))}
              className="border border-gray-200 rounded-lg px-3 py-2 bg-white"
            >
              {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="text-gray-600 block mb-1">{t('finances.year')}</span>
            <input
              type="number"
              value={checkYear}
              onChange={(e) => setCheckYear(Number(e.target.value))}
              className="border border-gray-200 rounded-lg px-3 py-2 w-28"
            />
          </label>
          <button
            type="button"
            onClick={handleLoadChecklist}
            disabled={checkBusy}
            className="bg-white border border-amber-200 text-amber-900 px-4 py-2 rounded-lg text-sm disabled:opacity-50"
          >
            {checkBusy ? <Loader2 className="w-4 h-4 animate-spin inline" /> : t('finances.loadChecklist')}
          </button>
        </div>
        {checklist ? (
          <div className="text-sm space-y-2">
            <p className="text-slate-700">
              {t('finances.checklistSummary', {
                paid: checklist.paid_count,
                unpaid: checklist.unpaid_count,
                expected: checklist.expected_count,
              })}
            </p>
            {checklist.unpaid_count === 0 ? (
              <p className="text-emerald-700">{t('finances.checklistAllPaid')}</p>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-amber-100 bg-white">
                <table className="min-w-full text-sm">
                  <thead className="bg-amber-50/80 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="text-left px-3 py-2">{t('common.student')}</th>
                      <th className="text-left px-3 py-2">{t('common.class')}</th>
                      <th className="text-left px-3 py-2">{t('common.feeType')}</th>
                      <th className="text-right px-3 py-2">{t('finances.amountFcfa')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(checklist.unpaid || []).map((row) => (
                      <tr key={`${row.student_id}-${row.fee_type_id}`} className="border-b border-gray-50">
                        <td className="py-2 px-3">{row.student_name}</td>
                        <td className="py-2 px-3">{row.classe || '—'}</td>
                        <td className="py-2 px-3">{row.fee_type_name}</td>
                        <td className="py-2 px-3 text-right tabular-nums">{formatMoney(row.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ) : null}
      </div>

      {loading ? (
        <p className="text-sm text-gray-500 inline-flex items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin" /> {t('common.loading')}
        </p>
      ) : feeTypes.length === 0 ? (
        <p className="text-sm text-gray-500">{t('finances.noFeeTypes')}</p>
      ) : (
        <div className="space-y-6">
          <section className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-800 uppercase tracking-wide">
              {t('finances.pensionSection')}
            </h3>
            {pensions.length === 0 ? (
              <p className="text-sm text-slate-500">{t('finances.noPensionYet')}</p>
            ) : (
              <div className="space-y-3">{pensions.map(renderFeeRow)}</div>
            )}
          </section>
          <section className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-800 uppercase tracking-wide">
              {t('finances.otherFeesSection')}
            </h3>
            {otherFees.length === 0 ? (
              <p className="text-sm text-slate-500">{t('finances.noOtherFees')}</p>
            ) : (
              <div className="space-y-3">{otherFees.map(renderFeeRow)}</div>
            )}
          </section>
        </div>
      )}
    </div>
  );
};

export default FeeTypesSettings;
