import Select from '../../components/Select';
import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  ArrowDownLeft,
  ArrowUpRight,
  Calendar,
  CheckCircle2,
  DollarSign,
  Download,
  FileSpreadsheet,
  FileText,
  Layers,
  Loader2,
  Plus,
  Tag,
  Trash2,
  TrendingDown,
  TrendingUp,
  Wallet,
} from 'lucide-react';
import {
  createAccountingEntry,
  deleteAccountingEntry,
  downloadAccountingExport,
  fetchAccountingEntries,
  fetchAccountingSummary,
} from '../../services/accountingService';
import { downloadBlob, formatMoney, readApiError, toLocalDateString } from '../../utils/format';
import { InlineLoader } from '../../components/Loading';

const AccountingDashboard = () => {
  const { t } = useTranslation();
  const [summary, setSummary] = useState(null);
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [exportingFmt, setExportingFmt] = useState(null);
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
    if (!form.label.trim() || !form.amount) return;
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
    setExportingFmt(format);
    setError('');
    try {
      const blob = await downloadAccountingExport(format);
      const ext = format === 'pdf' ? 'pdf' : format === 'word' ? 'docx' : 'xlsx';
      downloadBlob(blob, `comptabilite.${ext}`);
    } catch (err) {
      setError(err?.message || await readApiError(err, t('errors.exportFailed')));
    } finally {
      setExportingFmt(null);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-24 text-slate-500">
        <InlineLoader label={t('common.loading')} />
      </div>
    );
  }

  const isProfitPositive = (summary?.profit ?? 0) >= 0;

  return (
    <div className="space-y-7 max-w-6xl mx-auto pb-12">
      {/* ── En-tête Pro SaaS ─────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-blue-50 border border-blue-200/60 text-xs font-semibold text-blue-700 tracking-wide mb-2 uppercase">
            <Wallet className="w-3.5 h-3.5" />
            {t('accounting.badge', { defaultValue: 'Comptabilité & Trésorerie' })}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('accounting.title')}
          </h1>
          <p className="text-sm text-slate-500 mt-1 max-w-2xl">
            {t('accounting.lede')}
          </p>
        </div>

        {/* Boutons d'export Pro */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={Boolean(exportingFmt)}
            onClick={() => handleExport('excel')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 hover:border-slate-300 shadow-sm transition-all disabled:opacity-50"
          >
            {exportingFmt === 'excel' ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin text-emerald-600" />
            ) : (
              <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-600" />
            )}
            Excel (.xlsx)
          </button>
          <button
            type="button"
            disabled={Boolean(exportingFmt)}
            onClick={() => handleExport('pdf')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 hover:border-slate-300 shadow-sm transition-all disabled:opacity-50"
          >
            {exportingFmt === 'pdf' ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin text-rose-600" />
            ) : (
              <FileText className="w-3.5 h-3.5 text-rose-600" />
            )}
            PDF
          </button>
          <button
            type="button"
            disabled={Boolean(exportingFmt)}
            onClick={() => handleExport('word')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 hover:border-slate-300 shadow-sm transition-all disabled:opacity-50"
          >
            {exportingFmt === 'word' ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-600" />
            ) : (
              <Download className="w-3.5 h-3.5 text-blue-600" />
            )}
            Word
          </button>
        </div>
      </div>

      {error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      ) : null}

      {/* ── 3 Grandes Cartes KPI SaaS ───────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        {/* Recettes */}
        <div className="relative overflow-hidden rounded-2xl bg-white border border-emerald-100 p-5 shadow-sm shadow-emerald-500/5 transition-all hover:shadow-md">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              {t('accounting.income')}
            </span>
            <div className="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <ArrowDownLeft className="w-5 h-5" />
            </div>
          </div>
          <div className="text-2xl sm:text-3xl font-extrabold text-emerald-600 tracking-tight">
            {formatMoney(summary?.income || 0)}
          </div>
          <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" />
            {t('accounting.incomeSub', { defaultValue: 'Encaissements scolaires et recettes diverses' })}
          </p>
        </div>

        {/* Dépenses */}
        <div className="relative overflow-hidden rounded-2xl bg-white border border-rose-100 p-5 shadow-sm shadow-rose-500/5 transition-all hover:shadow-md">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              {t('accounting.expense')}
            </span>
            <div className="w-9 h-9 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
              <ArrowUpRight className="w-5 h-5" />
            </div>
          </div>
          <div className="text-2xl sm:text-3xl font-extrabold text-rose-600 tracking-tight">
            {formatMoney(summary?.expense || 0)}
          </div>
          <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-rose-500 inline-block" />
            {t('accounting.expenseSub', { defaultValue: 'Paies, charges de fonctionnement et achats' })}
          </p>
        </div>

        {/* Bénéfice / Résultat */}
        <div className={`relative overflow-hidden rounded-2xl bg-white border ${
          isProfitPositive ? 'border-blue-100 shadow-blue-500/5' : 'border-amber-100 shadow-amber-500/5'
        } p-5 shadow-sm transition-all hover:shadow-md`}>
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              {t('accounting.profit')}
            </span>
            <div className={`w-9 h-9 rounded-xl ${
              isProfitPositive ? 'bg-blue-50 text-blue-600' : 'bg-amber-50 text-amber-600'
            } flex items-center justify-center`}>
              {isProfitPositive ? <TrendingUp className="w-5 h-5" /> : <TrendingDown className="w-5 h-5" />}
            </div>
          </div>
          <div className={`text-2xl sm:text-3xl font-extrabold tracking-tight ${
            isProfitPositive ? 'text-blue-600' : 'text-amber-600'
          }`}>
            {formatMoney(summary?.profit || 0)}
          </div>
          <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
            <span className={`w-1.5 h-1.5 rounded-full ${
              isProfitPositive ? 'bg-blue-500' : 'bg-amber-500'
            } inline-block`} />
            {t('accounting.profitSub', { defaultValue: "Solde net d'exploitation actuel" })}
          </p>
        </div>
      </div>

      {/* ── Ventilation détaillée des flux ──────────────────────────── */}
      {summary?.breakdown ? (
        <div className="rounded-2xl border border-slate-200/90 bg-gradient-to-br from-slate-50/80 via-white to-blue-50/30 p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-3.5">
            <Layers className="w-4 h-4 text-blue-600" />
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-600">
              {t('accounting.cashflowBreakdown', { defaultValue: 'Ventilation des flux de trésorerie' })}
            </h3>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
            <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs">
              <p className="text-xs text-slate-500 font-medium">{t('accounting.feesAndSales')}</p>
              <p className="text-base font-bold text-slate-800 mt-1">
                {formatMoney(summary.breakdown.fees_and_sales || 0)}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs">
              <p className="text-xs text-slate-500 font-medium">{t('accounting.payroll')}</p>
              <p className="text-base font-bold text-slate-800 mt-1">
                {formatMoney(summary.breakdown.payroll || 0)}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs">
              <p className="text-xs text-slate-500 font-medium">{t('accounting.manualIncome')}</p>
              <p className="text-base font-bold text-emerald-600 mt-1">
                {formatMoney(summary.breakdown.manual_income || 0)}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs">
              <p className="text-xs text-slate-500 font-medium">{t('accounting.manualExpense')}</p>
              <p className="text-base font-bold text-rose-600 mt-1">
                {formatMoney(summary.breakdown.manual_expense || 0)}
              </p>
            </div>
          </div>
        </div>
      ) : null}

      {/* ── Deux colonnes : Saisie écriture + Journal des écritures ── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Formulaire de saisie d'écriture */}
        <form
          onSubmit={handleCreate}
          className="lg:col-span-5 rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm space-y-4"
        >
          <div className="border-b border-slate-100 pb-3">
            <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
              <Plus className="w-4 h-4 text-primary" />
              {t('accounting.addEntry')}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              {t('accounting.addEntrySub', { defaultValue: "Enregistrez manuellement une recette ou une charge d'exploitation." })}
            </p>
          </div>

          {/* Toggle Type d'écriture (Recette / Dépense) */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              {t('accounting.operationType', { defaultValue: "Type d'opération" })}
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setForm((f) => ({ ...f, kind: 'expense' }))}
                className={`py-2 px-3 rounded-xl text-xs font-bold border transition-all flex items-center justify-center gap-1.5 ${
                  form.kind === 'expense'
                    ? 'bg-rose-50 border-rose-300 text-rose-700 shadow-2xs'
                    : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                <ArrowUpRight className="w-3.5 h-3.5" />
                {t('accounting.expense')}
              </button>
              <button
                type="button"
                onClick={() => setForm((f) => ({ ...f, kind: 'income' }))}
                className={`py-2 px-3 rounded-xl text-xs font-bold border transition-all flex items-center justify-center gap-1.5 ${
                  form.kind === 'income'
                    ? 'bg-emerald-50 border-emerald-300 text-emerald-700 shadow-2xs'
                    : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                <ArrowDownLeft className="w-3.5 h-3.5" />
                {t('accounting.income')}
              </button>
            </div>
          </div>

          {/* Libellé & Montant */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              {t('accounting.label')} *
            </label>
            <input
              required
              placeholder={t('accounting.labelPlaceholder', { defaultValue: 'Ex: Achat fournitures bureau, Donateur...' })}
              value={form.label}
              onChange={(e) => setForm((f) => ({ ...f, label: e.target.value }))}
              className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all placeholder:text-slate-400"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                {t('accounting.amount')} (FCFA) *
              </label>
              <input
                required
                type="number"
                min="1"
                step="1"
                placeholder="Ex: 50000"
                value={form.amount}
                onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all placeholder:text-slate-400 placeholder:font-normal"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                {t('accounting.operationDate', { defaultValue: "Date d'opération" })} *
              </label>
              <input
                required
                type="date"
                value={form.entry_date}
                onChange={(e) => setForm((f) => ({ ...f, entry_date: e.target.value }))}
                className="w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all text-slate-700"
              />
            </div>
          </div>

          {/* Catégorie */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              {t('accounting.category')} ({t('common.optional', { defaultValue: 'optionnel' })})
            </label>
            <input
              placeholder={t('accounting.categoryPlaceholder', { defaultValue: 'Ex: Maintenance, Événement, Don...' })}
              value={form.category}
              onChange={(e) => setForm((f) => ({ ...f, category: e.target.value }))}
              className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all placeholder:text-slate-400"
            />
          </div>

          <button
            type="submit"
            disabled={busy || !form.label.trim() || !form.amount}
            className="w-full mt-2 inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold shadow-md shadow-blue-600/25 transition-all disabled:opacity-50"
          >
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
            {t('accounting.saveEntry', { defaultValue: "Enregistrer l'écriture" })}
          </button>
        </form>

        {/* Journal des écritures */}
        <div className="lg:col-span-7 rounded-2xl border border-slate-200/90 bg-white shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
            <div>
              <h2 className="font-bold text-slate-900 text-base">
                {t('accounting.manualEntries')}
              </h2>
              <p className="text-xs text-slate-500">
                {entries.length} {t('accounting.operationsRecorded', { defaultValue: 'opération(s) enregistrée(s)' })}
              </p>
            </div>
            <span className="text-xs px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 font-medium">
              {t('accounting.liveHistory', { defaultValue: 'Historique en direct' })}
            </span>
          </div>

          <div className="divide-y divide-slate-100 max-h-[520px] overflow-y-auto">
            {entries.map((e) => {
              const isInc = e.kind === 'income';
              return (
                <div
                  key={e.id}
                  className="px-5 py-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/80 transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div
                      className={`w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0 ${
                        isInc ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'
                      }`}
                    >
                      {isInc ? <ArrowDownLeft className="w-4 h-4" /> : <ArrowUpRight className="w-4 h-4" />}
                    </div>
                    <div className="min-w-0">
                      <p className="font-semibold text-slate-900 text-sm truncate">
                        {e.label}
                      </p>
                      <div className="flex items-center gap-2 text-xs text-slate-500 mt-0.5">
                        <span className="inline-flex items-center gap-1">
                          <Calendar className="w-3 h-3 text-slate-400" />
                          {e.entry_date}
                        </span>
                        {e.category ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-100 text-slate-600 font-medium">
                            <Tag className="w-2.5 h-2.5 text-slate-400" />
                            {e.category}
                          </span>
                        ) : null}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 flex-shrink-0">
                    <span
                      className={`text-sm font-bold ${
                        isInc ? 'text-emerald-600' : 'text-rose-600'
                      }`}
                    >
                      {isInc ? '+' : '-'}{formatMoney(e.amount)}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleDelete(e.id)}
                      title={t('common.delete')}
                      className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              );
            })}
            {!entries.length ? (
              <div className="px-5 py-12 text-center text-slate-400 text-sm">
                <Wallet className="w-10 h-10 text-slate-300 mx-auto mb-2 opacity-60" />
                {t('accounting.noEntries')}
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AccountingDashboard;
