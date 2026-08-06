import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Loader2, Lock, Unlock } from 'lucide-react';
import {
  downloadPeriodesTemplate,
  fetchPeriodes,
  importPeriodesFile,
  updatePeriode,
} from '../../services/academicService';
import ImportExcelButton from '../../components/ImportExcelButton';
import { formatImportResultMessage } from '../../services/excelImportService';
import { downloadBlob } from '../../utils/format';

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
      <p className="text-sm text-slate-500">{t('settings.periodNeedYear')}</p>
    );
  }

  return (
    <div className="md:col-span-2 space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-800">{t('settings.periodsTitle')}</h3>
          <p className="text-xs text-slate-500 mt-1">{t('settings.periodsLede')}</p>
        </div>
        {isAdmin ? (
          <ImportExcelButton
            label={t('common.importExcel')}
            importingLabel={t('common.importing')}
            templateLabel={t('common.importTemplate')}
            onImport={async (file) => {
              try {
                const result = await importPeriodesFile(file);
                alert(formatImportResultMessage(result, t));
                await load();
              } catch (err) {
                const data = err?.response?.data;
                alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
              }
            }}
            onDownloadTemplate={async () => {
              const blob = await downloadPeriodesTemplate();
              downloadBlob(blob, 'template_import_periodes.xlsx');
            }}
          />
        ) : null}
      </div>

      {message ? (
        <p className="text-sm text-green-700 bg-green-50 border border-green-100 rounded-lg px-3 py-2">{message}</p>
      ) : null}
      {error ? (
        <p className="text-sm text-red-700 bg-red-50 border border-red-100 rounded-lg px-3 py-2">{error}</p>
      ) : null}

      {loading ? (
        <p className="text-sm text-slate-500 inline-flex items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin" /> {t('common.loading')}
        </p>
      ) : (
        <div className="rounded-xl border border-slate-200 overflow-hidden">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-3 py-2 text-left font-medium">{t('settings.periodColName')}</th>
                <th className="px-3 py-2 text-left font-medium">{t('settings.periodColType')}</th>
                <th className="px-3 py-2 text-left font-medium">{t('settings.periodColStart')}</th>
                <th className="px-3 py-2 text-left font-medium">{t('settings.periodColEnd')}</th>
                <th className="px-3 py-2 text-left font-medium">{t('common.status')}</th>
                {isAdmin ? (
                  <th className="px-3 py-2 text-right font-medium">{t('common.actions')}</th>
                ) : null}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {sorted.map((p) => {
                const draft = drafts[p.id] || { date_debut: '', date_fin: '', nom: p.nom };
                const busy = busyId === p.id;
                return (
                  <tr key={p.id} className={p.is_closed ? 'bg-slate-50/80' : ''}>
                    <td className="px-3 py-2">
                      {isAdmin && !p.is_closed ? (
                        <input
                          value={draft.nom}
                          onChange={(e) => setDrafts((d) => ({
                            ...d,
                            [p.id]: { ...draft, nom: e.target.value },
                          }))}
                          className="w-full min-w-[7rem] rounded-lg border border-slate-200 px-2 py-1.5 text-sm"
                        />
                      ) : (
                        <span className="font-medium text-slate-900">{p.nom}</span>
                      )}
                    </td>
                    <td className="px-3 py-2 text-slate-600 whitespace-nowrap">
                      {typeLabel(p.type_periode)}
                      {p.numero ? ` ${p.numero}` : ''}
                    </td>
                    <td className="px-3 py-2">
                      <input
                        type="date"
                        disabled={!isAdmin || p.is_closed}
                        value={draft.date_debut}
                        onChange={(e) => setDrafts((d) => ({
                          ...d,
                          [p.id]: { ...draft, date_debut: e.target.value },
                        }))}
                        className="rounded-lg border border-slate-200 px-2 py-1.5 text-sm disabled:bg-slate-50"
                      />
                    </td>
                    <td className="px-3 py-2">
                      <input
                        type="date"
                        disabled={!isAdmin || p.is_closed}
                        value={draft.date_fin}
                        onChange={(e) => setDrafts((d) => ({
                          ...d,
                          [p.id]: { ...draft, date_fin: e.target.value },
                        }))}
                        className="rounded-lg border border-slate-200 px-2 py-1.5 text-sm disabled:bg-slate-50"
                      />
                    </td>
                    <td className="px-3 py-2">
                      <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-semibold ${
                        p.is_closed
                          ? 'bg-slate-200 text-slate-700'
                          : p.is_emise
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-blue-50 text-blue-800'
                      }`}>
                        {p.is_closed
                          ? t('settings.periodStatusClosed')
                          : p.is_emise
                            ? t('settings.periodStatusOpen')
                            : t('settings.periodStatusInactive')}
                      </span>
                    </td>
                    {isAdmin ? (
                      <td className="px-3 py-2 text-right whitespace-nowrap">
                        {!p.is_closed ? (
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => handleSaveDates(p)}
                            className="text-xs font-medium text-primary hover:underline mr-2 disabled:opacity-50"
                          >
                            {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin inline" /> : t('common.save')}
                          </button>
                        ) : null}
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => handleToggleClose(p)}
                          className={`inline-flex items-center gap-1 text-xs font-medium disabled:opacity-50 ${
                            p.is_closed ? 'text-emerald-700 hover:underline' : 'text-amber-700 hover:underline'
                          }`}
                        >
                          {p.is_closed ? <Unlock className="w-3.5 h-3.5" /> : <Lock className="w-3.5 h-3.5" />}
                          {p.is_closed ? t('settings.periodReopen') : t('settings.periodClose')}
                        </button>
                      </td>
                    ) : null}
                  </tr>
                );
              })}
              {sorted.length === 0 ? (
                <tr>
                  <td colSpan={isAdmin ? 6 : 5} className="px-3 py-8 text-center text-slate-400">
                    {t('settings.noPeriods')}
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
