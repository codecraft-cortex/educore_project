import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Loader2,
  Lock,
  Save,
  Unlock,
  AlertCircle,
  Sparkles,
} from 'lucide-react';
import {
  fetchPeriodes,
  updatePeriode,
} from '../../services/academicService';

/**
 * Gestion école des périodes d'évaluation (dates + clôture).
 * Les périodes sont auto-seedées par l'API selon le mode bulletin.
 */
export default function PeriodesSettings({ isAdmin, anneeScolaire }) {
  const { t } = useTranslation();
  const [periodes, setPeriodes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busyId, setBusyId] = useState(null);
  const [drafts, setDrafts] = useState({});

  const load = useCallback(async () => {
    if (!anneeScolaire) {
      setPeriodes([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const data = await fetchPeriodes({ annee: anneeScolaire, page_size: 100 });
      const list = Array.isArray(data) ? data : data.results || [];
      setPeriodes(list);
      const next = {};
      list.forEach((p) => {
        next[p.id] = {
          date_debut: p.date_debut || '',
          date_fin: p.date_fin || '',
          nom: p.nom || '',
        };
      });
      setDrafts(next);
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.loadFailed'));
      setPeriodes([]);
    } finally {
      setLoading(false);
    }
  }, [anneeScolaire, t]);

  useEffect(() => {
    load();
  }, [load]);

  const sorted = useMemo(() => {
    const order = { sequence: 0, trimestre: 1, annuel: 2 };
    return [...periodes].sort((a, b) => {
      const oa = order[a.type_periode] ?? 9;
      const ob = order[b.type_periode] ?? 9;
      if (oa !== ob) return oa - ob;
      return (a.numero || 0) - (b.numero || 0);
    });
  }, [periodes]);

  const typeLabel = (type) => {
    if (type === 'sequence') return t('settings.periodTypeSequence');
    if (type === 'trimestre') return t('settings.periodTypeTrimester');
    if (type === 'annuel') return t('settings.periodTypeAnnual');
    return type;
  };

  const handleSaveDates = async (periode) => {
    if (!isAdmin) return;
    const draft = drafts[periode.id];
    if (!draft) return;
    setBusyId(periode.id);
    setError('');
    setMessage('');
    try {
      await updatePeriode(periode.id, {
        nom: draft.nom.trim() || periode.nom,
        date_debut: draft.date_debut || null,
        date_fin: draft.date_fin || null,
      });
      setMessage(t('settings.periodSaved'));
      await load();
    } catch (err) {
      setError(
        err?.response?.data?.detail
        || err?.response?.data?.error
        || Object.values(err?.response?.data || {})?.[0]?.[0]
        || t('errors.saveFailed'),
      );
    } finally {
      setBusyId(null);
    }
  };

  const handleToggleClose = async (periode) => {
    if (!isAdmin) return;
    const closing = !periode.is_closed;
    if (closing && !window.confirm(t('settings.periodCloseConfirm', { name: periode.nom }))) {
      return;
    }
    setBusyId(periode.id);
    setError('');
    setMessage('');
    try {
      await updatePeriode(periode.id, { is_closed: closing });
      setMessage(
        closing
          ? t('settings.periodClosed', { name: periode.nom })
          : t('settings.periodReopened', { name: periode.nom }),
      );
      await load();
    } catch (err) {
      setError(err?.response?.data?.detail || err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusyId(null);
    }
  };

  if (!anneeScolaire) {
    return (
      <div className="md:col-span-2 p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-sm flex items-center gap-2">
        <AlertCircle className="w-4 h-4 shrink-0" />
        <span>{t('settings.periodNeedYear')}</span>
      </div>
    );
  }

  return (
    <div className="md:col-span-2 space-y-3.5 pt-4 border-t border-slate-100">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-primary" />
            <h3 className="text-sm font-bold text-slate-900 tracking-tight">{t('settings.periodsTitle')}</h3>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">{t('settings.periodsLede')}</p>
        </div>
        <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 border border-slate-200">
          {sorted.length} {t('settings.configuredPeriods', { count: sorted.length, defaultValue: sorted.length > 1 ? 'périodes configurées' : 'période' })}
        </span>
      </div>

      {message ? (
        <div className="flex items-center gap-2 text-sm text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-xl px-3.5 py-2.5 animate-fadeIn">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{message}</span>
        </div>
      ) : null}
      {error ? (
        <div className="flex items-center gap-2 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-xl px-3.5 py-2.5 animate-fadeIn">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {loading ? (
        <div className="p-8 text-center text-slate-400 text-sm flex items-center justify-center gap-2.5">
          <Loader2 className="w-4 h-4 animate-spin text-primary" /> {t('common.loading')}
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-xs">
          <div className="overflow-x-auto">
            <table className="min-w-full text-xs sm:text-sm">
              <thead className="bg-slate-50/90 border-b border-slate-200/80 text-[11px] uppercase tracking-wider font-bold text-slate-500">
                <tr>
                  <th className="px-4 py-3 text-left">{t('settings.periodColName')}</th>
                  <th className="px-3 py-3 text-left">{t('settings.periodColType')}</th>
                  <th className="px-3 py-3 text-left">{t('settings.periodColStart')}</th>
                  <th className="px-3 py-3 text-left">{t('settings.periodColEnd')}</th>
                  <th className="px-3 py-3 text-left">{t('common.status')}</th>
                  {isAdmin ? (
                    <th className="px-4 py-3 text-right">{t('common.actions')}</th>
                  ) : null}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {sorted.map((p) => {
                  const draft = drafts[p.id] || { date_debut: '', date_fin: '', nom: p.nom };
                  const busy = busyId === p.id;
                  return (
                    <tr
                      key={p.id}
                      className={`transition-colors ${
                        p.is_closed ? 'bg-slate-50/70 opacity-80' : 'hover:bg-slate-50/50'
                      }`}
                    >
                      <td className="px-4 py-2.5">
                        {isAdmin && !p.is_closed ? (
                          <input
                            value={draft.nom}
                            onChange={(e) => setDrafts((d) => ({
                              ...d,
                              [p.id]: { ...draft, nom: e.target.value },
                            }))}
                            className="w-full min-w-[7.5rem] rounded-xl border border-slate-200 bg-slate-50/60 px-2.5 py-1.5 text-xs sm:text-sm font-medium text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                          />
                        ) : (
                          <span className="font-semibold text-slate-900">{p.nom}</span>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-slate-600 whitespace-nowrap">
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-lg bg-slate-100 text-slate-700 text-xs font-medium">
                          {typeLabel(p.type_periode)}
                          {p.numero ? ` ${p.numero}` : ''}
                        </span>
                      </td>
                      <td className="px-3 py-2.5">
                        <input
                          type="date"
                          disabled={!isAdmin || p.is_closed}
                          value={draft.date_debut}
                          onChange={(e) => setDrafts((d) => ({
                            ...d,
                            [p.id]: { ...draft, date_debut: e.target.value },
                          }))}
                          className="rounded-xl border border-slate-200 bg-slate-50/60 px-2.5 py-1.5 text-xs text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60 transition-all"
                        />
                      </td>
                      <td className="px-3 py-2.5">
                        <input
                          type="date"
                          disabled={!isAdmin || p.is_closed}
                          value={draft.date_fin}
                          onChange={(e) => setDrafts((d) => ({
                            ...d,
                            [p.id]: { ...draft, date_fin: e.target.value },
                          }))}
                          className="rounded-xl border border-slate-200 bg-slate-50/60 px-2.5 py-1.5 text-xs text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60 transition-all"
                        />
                      </td>
                      <td className="px-3 py-2.5 whitespace-nowrap">
                        <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold ${
                          p.is_closed
                            ? 'bg-slate-100 text-slate-600 border border-slate-200'
                            : p.is_emise
                              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                              : 'bg-blue-50 text-blue-700 border border-blue-200'
                        }`}>
                          <span className={`w-1.5 h-1.5 rounded-full ${
                            p.is_closed ? 'bg-slate-400' : p.is_emise ? 'bg-emerald-500 animate-pulse' : 'bg-blue-500'
                          }`} />
                          {p.is_closed
                            ? t('settings.periodStatusClosed')
                            : p.is_emise
                              ? t('settings.periodStatusOpen')
                              : t('settings.periodStatusInactive')}
                        </span>
                      </td>
                      {isAdmin ? (
                        <td className="px-4 py-2.5 text-right whitespace-nowrap">
                          <div className="inline-flex items-center gap-1.5 justify-end">
                            {!p.is_closed ? (
                              <button
                                type="button"
                                disabled={busy}
                                onClick={() => handleSaveDates(p)}
                                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold text-primary bg-primary/10 hover:bg-primary hover:text-white transition-all disabled:opacity-50"
                              >
                                {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
                                <span>{t('common.save')}</span>
                              </button>
                            ) : null}
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => handleToggleClose(p)}
                              className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition-all disabled:opacity-50 ${
                                p.is_closed
                                  ? 'text-emerald-700 bg-emerald-50 hover:bg-emerald-600 hover:text-white border border-emerald-200/80'
                                  : 'text-amber-700 bg-amber-50 hover:bg-amber-600 hover:text-white border border-amber-200/80'
                              }`}
                            >
                              {p.is_closed ? <Unlock className="w-3.5 h-3.5" /> : <Lock className="w-3.5 h-3.5" />}
                              <span>{p.is_closed ? t('settings.periodReopen') : t('settings.periodClose')}</span>
                            </button>
                          </div>
                        </td>
                      ) : null}
                    </tr>
                  );
                })}
                {sorted.length === 0 ? (
                  <tr>
                    <td colSpan={isAdmin ? 6 : 5} className="px-4 py-8 text-center text-slate-400 text-xs">
                      {t('settings.noPeriods')}
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
