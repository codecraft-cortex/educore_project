import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Download, Loader2, Plus, Trash2 } from 'lucide-react';
import {
  createSaAccountingEntry,
  deleteSaAccountingEntry,
  downloadSaAccountingExport,
  fetchSaAccountingEntries,
  fetchSaAccountingSummary,
} from '../../services/accountingService';
import { downloadBlob, formatMoney, readApiError, toLocalDateString } from '../../utils/format';
import { SaError, SaLoading, SaPageHeader } from './saShared';

const SuperAdminAccounting = () => {
  const { t } = useTranslation();
  const [summary, setSummary] = useState(null);
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [form, setForm] = useState({
    kind: 'expense',
    label: '',
    category: '',
    amount: '',
    entry_date: toLocalDateString(),
    notes: '',
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [s, e] = await Promise.all([
        fetchSaAccountingSummary(),
        fetchSaAccountingEntries(),
      ]);
      setSummary(s);
      setEntries(Array.isArray(e) ? e : []);
    } catch (err) {
      setError(await readApiError(err, t('errors.loadSuperadmin')));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreate = async (ev) => {
    ev.preventDefault();
    setBusy(true);
    setError('');
    try {
      await createSaAccountingEntry({ ...form, amount: Number(form.amount) });
      setForm((f) => ({ ...f, label: '', amount: '', notes: '', category: '' }));
      await load();
    } catch (err) {
      setError(await readApiError(err, t('errors.saveFailed')));
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm(t('accounting.confirmDeleteEntry'))) return;
    try {
      await deleteSaAccountingEntry(id);
      await load();
    } catch (err) {
      setError(await readApiError(err, t('errors.saveFailed')));
    }
  };

  const handleExport = async (format) => {
    setExporting(true);
    setError('');
    try {
      const blob = await downloadSaAccountingExport(format);
      const ext = format === 'pdf' ? 'pdf' : format === 'word' ? 'docx' : 'xlsx';
      downloadBlob(blob, `comptabilite_plateforme.${ext}`);
    } catch (err) {
      setError(err?.message || await readApiError(err, t('errors.exportFailed')));
    } finally {
      setExporting(false);
    }
  };

  if (loading) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('accounting.saTitle')}
        subtitle={t('accounting.saLede')}
        actions={(
          <div className="flex flex-wrap gap-2">
            {['excel', 'pdf', 'word'].map((fmt) => (
              <button
                key={fmt}
                type="button"
                disabled={exporting}
                onClick={() => handleExport(fmt)}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 text-sm disabled:opacity-60"
              >
                {exporting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                {fmt.toUpperCase()}
              </button>
            ))}
          </div>
        )}
      />
      <SaError message={error} />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="glass-panel p-4">
          <p className="text-xs text-slate-500">{t('accounting.income')}</p>
          <p className="text-xl font-bold text-emerald-700">{formatMoney(summary?.income)}</p>
        </div>
        <div className="glass-panel p-4">
          <p className="text-xs text-slate-500">{t('accounting.expense')}</p>
          <p className="text-xl font-bold text-rose-700">{formatMoney(summary?.expense)}</p>
        </div>
        <div className="glass-panel p-4">
          <p className="text-xs text-slate-500">{t('accounting.profit')}</p>
          <p className="text-xl font-bold text-primary">{formatMoney(summary?.profit)}</p>
        </div>
      </div>

      {summary?.breakdown ? (
        <div className="glass-panel p-4 text-sm text-slate-600 grid sm:grid-cols-3 gap-2">
          <p>{t('accounting.subscriptions')}: {formatMoney(summary.breakdown.subscriptions)}</p>
          <p>{t('accounting.manualIncome')}: {formatMoney(summary.breakdown.manual_income)}</p>
          <p>{t('accounting.manualExpense')}: {formatMoney(summary.breakdown.manual_expense)}</p>
        </div>
      ) : null}

      <form onSubmit={handleCreate} className="glass-panel p-5 space-y-3">
        <h2 className="font-semibold">{t('accounting.addEntry')}</h2>
        <p className="text-xs text-slate-500">{t('accounting.saEntryHint')}</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <select
            value={form.kind}
            onChange={(e) => setForm((f) => ({ ...f, kind: e.target.value }))}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          >
            <option value="income">{t('accounting.income')}</option>
            <option value="expense">{t('accounting.expense')}</option>
          </select>
          <input
            required
            type="date"
            value={form.entry_date}
            onChange={(e) => setForm((f) => ({ ...f, entry_date: e.target.value }))}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder={t('accounting.label')}
            value={form.label}
            onChange={(e) => setForm((f) => ({ ...f, label: e.target.value }))}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            required
            type="number"
            min="0"
            step="1"
            placeholder={t('accounting.amount')}
            value={form.amount}
            onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            placeholder={t('accounting.category')}
            value={form.category}
            onChange={(e) => setForm((f) => ({ ...f, category: e.target.value }))}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
          />
        </div>
        <button type="submit" disabled={busy} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-primary text-white text-sm font-medium disabled:opacity-60">
          {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
          {t('common.save')}
        </button>
      </form>

      <div className="glass-panel overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-100 font-semibold">{t('accounting.manualEntries')}</div>
        <ul className="divide-y divide-slate-100">
          {entries.map((e) => (
            <li key={e.id} className="px-4 py-3 flex items-center justify-between gap-3 text-sm">
              <div>
                <p className="font-medium">{e.label}</p>
                <p className="text-slate-500">
                  {e.entry_date} · {e.kind_display} · {formatMoney(e.amount)}
                </p>
              </div>
              <button type="button" onClick={() => handleDelete(e.id)} className="p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg">
                <Trash2 className="w-4 h-4" />
              </button>
            </li>
          ))}
          {!entries.length ? (
            <li className="px-4 py-8 text-center text-slate-400 text-sm">{t('accounting.noEntries')}</li>
          ) : null}
        </ul>
      </div>
    </div>
  );
};

export default SuperAdminAccounting;
