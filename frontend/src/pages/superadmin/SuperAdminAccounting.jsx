import Select from '../../components/Select';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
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
  Filter,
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
  createSaAccountingEntry,
  deleteSaAccountingEntry,
  downloadSaAccountingExport,
  fetchSaAccountingEntries,
  fetchSaAccountingSummary,
} from '../../services/accountingService';
import { downloadBlob, formatMoney, readApiError, toLocalDateString } from '../../utils/format';
import { SaError, SaLoading } from './saShared';

const SuperAdminAccounting = () => {
  const { t } = useTranslation();
  const [summary, setSummary] = useState(null);
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [exportingFmt, setExportingFmt] = useState(null);
  const [filterKind, setFilterKind] = useState('all'); // 'all' | 'income' | 'expense'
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
    if (!form.label.trim() || !form.amount) return;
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
    setExportingFmt(format);
    setError('');
    try {
      const blob = await downloadSaAccountingExport(format);
      const ext = format === 'pdf' ? 'pdf' : format === 'word' ? 'docx' : 'xlsx';
      downloadBlob(blob, `comptabilite_plateforme.${ext}`);
    } catch (err) {
      setError(err?.message || await readApiError(err, t('errors.exportFailed')));
    } finally {
      setExportingFmt(null);
    }
  };

  const isProfitPositive = (summary?.profit ?? 0) >= 0;

  const filteredEntries = useMemo(() => {
    if (filterKind === 'all') return entries;
    return entries.filter((e) => e.kind === filterKind);
  }, [entries, filterKind]);

  if (loading) return <SaLoading />;

  return (
    <div className="space-y-7 max-w-7xl mx-auto pb-12">
      {/* ── En-tête Pro SaaS SuperAdmin ───────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-blue-50 border border-blue-200/60 text-xs font-semibold text-blue-700 tracking-wide mb-2 uppercase">
            <Wallet className="w-3.5 h-3.5" />
            Trésorerie & Comptabilité Globale Plateforme
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('accounting.saTitle')}
          </h1>
          <p className="text-sm text-slate-500 mt-1 max-w-2xl">
            {t('accounting.saLede')}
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
            Word (.docx)
          </button>
        </div>
      </div>

      <SaError message={error} />

      {/* ── 3 Grandes Cartes KPI SaaS ───────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        {/* Recettes de la plateforme */}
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
            Abonnements des établissements et recettes manuelles
          </p>
        </div>

        {/* Dépenses d'exploitation de la plateforme */}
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
            Infrastructures cloud, passerelles SMS et charges plateforme
          </p>
        </div>

        {/* Résultat net d'exploitation SaaS */}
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
            Marge opérationnelle nette de la plateforme
          </p>
        </div>
      </div>

      {/* ── Ventilation détaillée des flux plateforme ───────────────── */}
      {summary?.breakdown ? (
        <div className="sa-cp-panel p-5">
          <div className="flex items-center gap-2 mb-4">
            <Layers className="w-4 h-4 text-amber-400" />
            <h3 className="font-mono text-[11px] font-bold uppercase tracking-[0.14em] text-slate-400">
              Ventilation des flux financiers globaux
            </h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
            <div className="rounded-xl border border-slate-800 bg-[#080D18] p-4">
              <p className="text-xs text-slate-400 font-medium">{t('accounting.subscriptions')}</p>
              <p className="text-xl font-extrabold text-emerald-400 mt-1 tabular-nums">
                {formatMoney(summary.breakdown.subscriptions || 0)}
              </p>
              <span className="text-[11px] text-slate-500 block mt-1">Souscriptions d&apos;écoles validées</span>
            </div>
            <div className="rounded-xl border border-slate-800 bg-[#080D18] p-4">
              <p className="text-xs text-slate-400 font-medium">{t('accounting.manualIncome')}</p>
              <p className="text-xl font-extrabold text-sky-400 mt-1 tabular-nums">
                {formatMoney(summary.breakdown.manual_income || 0)}
              </p>
              <span className="text-[11px] text-slate-500 block mt-1">Prestations & commissions directes</span>
            </div>
            <div className="rounded-xl border border-slate-800 bg-[#080D18] p-4">
              <p className="text-xs text-slate-400 font-medium">{t('accounting.manualExpense')}</p>
              <p className="text-xl font-extrabold text-rose-400 mt-1 tabular-nums">
                {formatMoney(summary.breakdown.manual_expense || 0)}
              </p>
              <span className="text-[11px] text-slate-500 block mt-1">Frais de serveurs, passerelles & prestataires</span>
            </div>
          </div>
        </div>
      ) : null}

      {/* ── Formulaire de saisie + Grand Livre des écritures ─────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Formulaire de saisie d'opération comptable */}
        <div className="lg:col-span-5 bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="pb-2 border-b border-slate-100">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Plus className="w-4 h-4 text-primary" />
              {t('accounting.addEntry')}
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              {t('accounting.saEntryHint')}
            </p>
          </div>

          <form onSubmit={handleCreate} className="space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
                Type de flux
              </label>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setForm((f) => ({ ...f, kind: 'income' }))}
                  className={`py-2 px-3 rounded-xl border text-xs font-bold transition-all cursor-pointer ${
                    form.kind === 'income'
                      ? 'border-emerald-500 bg-emerald-500/15 text-emerald-300 shadow-2xs'
                      : 'border-slate-800 bg-[#080D18] text-slate-400 hover:text-slate-200'
                  }`}
                >
                  + Recette (Entrée)
                </button>
                <button
                  type="button"
                  onClick={() => setForm((f) => ({ ...f, kind: 'expense' }))}
                  className={`py-2 px-3 rounded-xl border text-xs font-bold transition-all cursor-pointer ${
                    form.kind === 'expense'
                      ? 'border-rose-500 bg-rose-500/15 text-rose-300 shadow-2xs'
                      : 'border-slate-800 bg-[#080D18] text-slate-400 hover:text-slate-200'
                  }`}
                >
                  - Dépense (Sortie)
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
                  Date
                </label>
                <input
                  required
                  type="date"
                  value={form.entry_date}
                  onChange={(e) => setForm((f) => ({ ...f, entry_date: e.target.value }))}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
                  {t('accounting.amount')}
                </label>
                <input
                  required
                  type="number"
                  min="0"
                  step="1"
                  placeholder="0"
                  value={form.amount}
                  onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-900"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
                {t('accounting.label')}
              </label>
              <input
                required
                placeholder="Ex: Facture serveur AWS / Hébergement OVH..."
                value={form.label}
                onChange={(e) => setForm((f) => ({ ...f, label: e.target.value }))}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
                {t('accounting.category')}
              </label>
              <input
                placeholder="Ex: Infrastructure, Marketing, SMS, Support..."
                value={form.category}
                onChange={(e) => setForm((f) => ({ ...f, category: e.target.value }))}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
                Notes ou référence
              </label>
              <textarea
                rows={2}
                placeholder="Détails complémentaires optionnels..."
                value={form.notes}
                onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800"
              />
            </div>

            <button
              type="submit"
              disabled={busy}
              className="w-full inline-flex justify-center items-center gap-2 px-4 py-2.5 rounded-xl bg-primary text-white text-xs font-bold hover:bg-primary-hover shadow-sm shadow-primary/20 transition-all disabled:opacity-60"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
              {t('common.save')}
            </button>
          </form>
        </div>

        {/* Grand Livre des écritures manuelles */}
        <div className="lg:col-span-7 bg-white border border-slate-200/90 rounded-2xl shadow-sm overflow-hidden">
          <div className="p-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Layers size={16} className="text-primary" />
              {t('accounting.manualEntries')}
            </h2>

            {/* Onglets de filtrage */}
            <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-xl text-xs">
              <button
                type="button"
                onClick={() => setFilterKind('all')}
                className={`px-3 py-1 rounded-lg font-semibold transition-all ${
                  filterKind === 'all' ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                Tous ({entries.length})
              </button>
              <button
                type="button"
                onClick={() => setFilterKind('income')}
                className={`px-3 py-1 rounded-lg font-semibold transition-all ${
                  filterKind === 'income' ? 'bg-emerald-600 text-white shadow-2xs' : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                Recettes
              </button>
              <button
                type="button"
                onClick={() => setFilterKind('expense')}
                className={`px-3 py-1 rounded-lg font-semibold transition-all ${
                  filterKind === 'expense' ? 'bg-rose-600 text-white shadow-2xs' : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                Dépenses
              </button>
            </div>
          </div>

          <div className="divide-y divide-slate-100 max-h-[520px] overflow-y-auto custom-scrollbar">
            {filteredEntries.map((e) => {
              const isIncome = e.kind === 'income';
              return (
                <div
                  key={e.id}
                  className="px-5 py-3.5 flex items-center justify-between gap-4 hover:bg-slate-50/80 transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 ${
                      isIncome ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'
                    }`}>
                      {isIncome ? <ArrowDownLeft size={16} /> : <ArrowUpRight size={16} />}
                    </div>
                    <div className="truncate">
                      <p className="text-xs font-bold text-slate-900 truncate">{e.label}</p>
                      <div className="flex items-center gap-2 text-[11px] text-slate-400 mt-0.5">
                        <span>{e.entry_date}</span>
                        {e.category && (
                          <>
                            <span>•</span>
                            <span className="bg-slate-100 text-slate-600 px-1.5 py-0.2 rounded text-[10px]">
                              {e.category}
                            </span>
                          </>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    <span className={`text-sm font-extrabold ${isIncome ? 'text-emerald-600' : 'text-rose-600'}`}>
                      {isIncome ? '+' : '-'}{formatMoney(e.amount)}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleDelete(e.id)}
                      className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors"
                      title={t('common.delete')}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}

            {!filteredEntries.length && (
              <div className="px-5 py-16 text-center text-slate-400 text-xs">
                {t('accounting.noEntries')}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminAccounting;
