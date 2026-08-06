import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Loader2, Pencil, Plus, Trash2 } from 'lucide-react';
import ImportExcelButton from '../../components/ImportExcelButton';
import {
  createFeeType,
  deactivateFeeType,
  downloadFeeTypesTemplate,
  fetchFeeTypes,
  fetchRecurringFeesChecklist,
  importFeeTypesFile,
  updateFeeType,
} from '../../services/financeService';
import { downloadBlob } from '../../utils/format';
import { formatImportResultMessage } from '../../services/excelImportService';

const EMPTY_FORM = {
  name: '',
  amount: '',
  description: '',
  is_active: true,
  is_recurring: false,
};

const now = new Date();

const FeeTypesSettings = () => {
  const { t } = useTranslation();
  const [feeTypes, setFeeTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [checkYear, setCheckYear] = useState(now.getFullYear());
  const [checkMonth, setCheckMonth] = useState(now.getMonth() + 1);
  const [checklist, setChecklist] = useState(null);
  const [checkBusy, setCheckBusy] = useState(false);

  const loadFeeTypes = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchFeeTypes({ active: undefined });
      setFeeTypes(Array.isArray(data) ? data : data.results || []);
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

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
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
    });
    setShowForm(true);
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    const payload = {
      name: form.name.trim(),
      amount: Number(form.amount),
      description: form.description.trim(),
      is_active: form.is_active,
      is_recurring: Boolean(form.is_recurring),
    };
    try {
      if (editingId) {
        await updateFeeType(editingId, payload);
      } else {
        await createFeeType(payload);
      }
      setShowForm(false);
      setForm(EMPTY_FORM);
      setEditingId(null);
      await loadFeeTypes();
    } catch (err) {
      const data = err?.response?.data;
      setError(
        data?.error
        || data?.name?.[0]
        || data?.amount?.[0]
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const handleDeactivate = async (ft) => {
    if (!window.confirm(t('finances.deactivateFeeTypeConfirm', { name: ft.name }))) return;
    setBusy(true);
    setError('');
    try {
      await deactivateFeeType(ft.id);
      await loadFeeTypes();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleImportFeeTypes = async (file) => {
    try {
      const result = await importFeeTypesFile(file);
      alert(formatImportResultMessage(result, t));
      await loadFeeTypes();
    } catch (err) {
      const data = err?.response?.data;
      alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
    }
  };

  const handleDownloadFeeTypesTemplate = async () => {
    const blob = await downloadFeeTypesTemplate();
    downloadBlob(blob, 'template_import_fee_types.xlsx');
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

  return (
    <div className="space-y-5">
      <div className="border-b border-slate-100 pb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-gray-900">{t('finances.feeTypesTitle')}</h2>
          <p className="text-sm text-slate-500 mt-0.5">{t('finances.feeTypesDesc')}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ImportExcelButton
            label={t('common.importExcel')}
            importingLabel={t('common.importing')}
            templateLabel={t('common.importTemplate')}
            onImport={handleImportFeeTypes}
            onDownloadTemplate={handleDownloadFeeTypesTemplate}
          />
          <button
            type="button"
            onClick={openCreate}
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
            {editingId ? t('finances.editFeeType') : t('finances.addFeeType')}
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('finances.feeName')}</span>
              <input
                required
                className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              />
            </label>
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('finances.amountFcfa')}</span>
              <input
                required
                type="number"
                min={0}
                step="1"
                className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                value={form.amount}
                onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
              />
            </label>
          </div>
          <label className="block text-sm">
            <span className="text-gray-600 font-medium">{t('finances.feeDescription')}</span>
            <textarea
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 min-h-[72px]"
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
            />
          </label>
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
          <p className="text-xs text-slate-500">{t('finances.recurringFeeHint')}</p>
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={busy}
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
              min={2000}
              max={2100}
              value={checkYear}
              onChange={(e) => setCheckYear(Number(e.target.value))}
              className="border border-gray-200 rounded-lg px-3 py-2 w-28"
            />
          </label>
          <button
            type="button"
            onClick={handleLoadChecklist}
            disabled={checkBusy}
            className="bg-white border border-amber-200 text-amber-900 px-4 py-2 rounded-lg text-sm font-medium disabled:opacity-50"
          >
            {checkBusy ? <Loader2 className="w-4 h-4 animate-spin inline" /> : t('finances.loadChecklist')}
          </button>
        </div>
        {checklist ? (
          <div className="space-y-2">
            <p className="text-sm text-gray-800">
              {t('finances.checklistSummary', {
                paid: checklist.paid_count,
                unpaid: checklist.unpaid_count,
                expected: checklist.expected_count,
              })}
            </p>
            {checklist.unpaid_count > 0 ? (
              <div className="overflow-x-auto bg-white rounded-lg border border-amber-100 max-h-64 overflow-y-auto">
                <table className="min-w-full text-xs">
                  <thead className="sticky top-0 bg-white">
                    <tr className="text-left text-gray-500 border-b">
                      <th className="py-2 px-3">{t('common.student')}</th>
                      <th className="py-2 px-3">{t('common.class')}</th>
                      <th className="py-2 px-3">{t('common.feeType')}</th>
                      <th className="py-2 px-3">{t('common.amount')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(checklist.unpaid || []).map((row) => (
                      <tr key={`${row.student_id}-${row.fee_type_id}`} className="border-b border-gray-50">
                        <td className="py-2 px-3">
                          {row.student_name}
                          <span className="block text-gray-400">{row.matricule}</span>
                        </td>
                        <td className="py-2 px-3">{row.classe || '—'}</td>
                        <td className="py-2 px-3">{row.fee_type_name}</td>
                        <td className="py-2 px-3">{Number(row.amount).toLocaleString()} FCFA</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-green-700">{t('finances.checklistAllPaid')}</p>
            )}
          </div>
        ) : null}
      </div>

      {loading ? (
        <p className="text-sm text-gray-500 flex items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin" />
          {t('common.loading')}
        </p>
      ) : feeTypes.length === 0 ? (
        <p className="text-sm text-gray-500">{t('finances.noFeeTypes')}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-gray-500 border-b">
                <th className="py-2 pr-4">{t('finances.feeName')}</th>
                <th className="py-2 pr-4">{t('finances.amountFcfa')}</th>
                <th className="py-2 pr-4">{t('common.status')}</th>
                <th className="py-2 pr-4">{t('finances.feeRecurring')}</th>
                <th className="py-2">{t('common.actions')}</th>
              </tr>
            </thead>
            <tbody>
              {feeTypes.map((ft) => (
                <tr key={ft.id} className="border-b border-gray-50">
                  <td className="py-3 pr-4">
                    <span className="font-medium text-gray-900">{ft.name}</span>
                    {ft.description ? (
                      <span className="block text-xs text-gray-400 truncate max-w-xs" title={ft.description}>
                        {ft.description}
                      </span>
                    ) : null}
                  </td>
                  <td className="py-3 pr-4">{Number(ft.amount).toLocaleString()} FCFA</td>
                  <td className="py-3 pr-4">
                    <span className={ft.is_active ? 'text-green-700' : 'text-gray-400'}>
                      {ft.is_active ? t('common.active') : t('common.inactive')}
                    </span>
                  </td>
                  <td className="py-3 pr-4">
                    {ft.is_recurring ? (
                      <span className="text-xs font-semibold text-amber-800 bg-amber-50 px-2 py-0.5 rounded-full">
                        {t('finances.feeRecurringShort')}
                      </span>
                    ) : '—'}
                  </td>
                  <td className="py-3">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => openEdit(ft)}
                        className="text-primary hover:underline inline-flex items-center gap-1 text-xs"
                      >
                        <Pencil size={12} />
                        {t('common.edit')}
                      </button>
                      {ft.is_active ? (
                        <button
                          type="button"
                          onClick={() => handleDeactivate(ft)}
                          disabled={busy}
                          className="text-rose-600 hover:underline inline-flex items-center gap-1 text-xs"
                        >
                          <Trash2 size={12} />
                          {t('finances.deactivateFeeType')}
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default FeeTypesSettings;
