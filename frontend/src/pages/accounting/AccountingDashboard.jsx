import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Download, Loader2, Plus, Trash2 } from 'lucide-react';
import {
  createAccountingEntry,
  deleteAccountingEntry,
  downloadAccountingExport,
  fetchAccountingEntries,
  fetchAccountingSummary,
} from '../../services/accountingService';
import { downloadBlob, formatMoney, readApiError, toLocalDateString } from '../../utils/format';

const AccountingDashboard = () => {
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
        fetchAccountingSummary(),
        fetchAccountingEntries(),
      ]);
      setSummary(s);
      setEntries(Array.isArray(e) ? e : []);
    } catch (err) {
      setError(await readApiError(err, t('errors.loadFailed')));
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
      await createAccountingEntry({
        ...form,
        amount: Number(form.amount),
      });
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
      await deleteAccountingEntry(id);
      await load();
    } catch (err) {
      setError(await readApiError(err, t('errors.saveFailed')));
    }
  };

  const handleExport = async (format) => {
    setExporting(true);
    setError('');
    try {
      const blob = await downloadAccountingExport(format);
      const ext = format === 'pdf' ? 'pdf' : format === 'word' ? 'docx' : 'xlsx';
      downloadBlob(blob, `comptabilite.${ext}`);
    } catch (err) {
      setError(err?.message || await readApiError(err, t('errors.exportFailed')));
    } finally {
      setExporting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-slate-500">
        <Loader2 className="w-5 h-5 animate-spin mr-2" /> {t('common.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('accounting.title')}</h1>
          <p className="text-sm text-gray-500">{t('accounting.lede')}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {['excel', 'pdf', 'word'].map((fmt) => (
            <button
              key={fmt}
              type="button"
              disabled={exporting}
              onClick={() => handleExport(fmt)}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 text-sm hover:bg-slate-50 disabled:opacity-60"
            >
              {exporting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
              {fmt.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {error ? <p className="text-sm text-red-700 bg-red-50 rounded-xl px-3 py-2">{error}</p> : null}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-2xl p-4">
          <p className="text-xs text-slate-500">{t('accounting.income')}</p>
          <p className="text-xl font-bold text-emerald-700">{formatMoney(summary?.income)}</p>
        </div>
        <div className="bg-white border border-slate-200 rounded-2xl p-4">
          <p className="text-xs text-slate-500">{t('accounting.expense')}</p>
          <p className="text-xl font-bold text-rose-700">{formatMoney(summary?.expense)}</p>
        </div>
        <div className="bg-white border border-slate-200 rounded-2xl p-4">
          <p className="text-xs text-slate-500">{t('accounting.profit')}</p>
          <p className="text-xl font-bold text-primary">{formatMoney(summary?.profit)}</p>
        </div>
      </div>

      {summary?.breakdown ? (
        <div className="bg-slate-50 border border-slate-200 rounded-2xl p-4 text-sm text-slate-600 grid sm:grid-cols-2 gap-2">
          <p>{t('accounting.feesAndSales')}: {formatMoney(summary.breakdown.fees_and_sales)}</p>
          <p>{t('accounting.payroll')}: {formatMoney(summary.breakdown.payroll)}</p>
          <p>{t('accounting.manualIncome')}: {formatMoney(summary.breakdown.manual_income)}</p>
          <p>{t('accounting.manualExpense')}: {formatMoney(summary.breakdown.manual_expense)}</p>
        </div>
      ) : null}

      <form onSubmit={handleCreate} className="bg-white border border-slate-200 rounded-2xl p-5 space-y-3">
        <h2 className="font-semibold text-gray-900">{t('accounting.addEntry')}</h2>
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
        <button
          type="submit"
          disabled={busy}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-primary text-white text-sm font-medium disabled:opacity-60"
        >
          {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
          {t('common.save')}
        </button>
      </form>

      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-100 font-semibold">{t('accounting.manualEntries')}</div>
        <ul className="divide-y divide-slate-100">
          {entries.map((e) => (
            <li key={e.id} className="px-4 py-3 flex items-center justify-between gap-3 text-sm">
              <div>
                <p className="font-medium text-gray-900">{e.label}</p>
                <p className="text-slate-500">
                  {e.entry_date} · {e.kind_display} · {formatMoney(e.amount)}
                  {e.category ? ` · ${e.category}` : ''}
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

export default AccountingDashboard;
