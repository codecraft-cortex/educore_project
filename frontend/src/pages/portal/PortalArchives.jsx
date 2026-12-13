import Select from '../../components/Select';
import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Archive, Loader2, Printer } from 'lucide-react';
import api from '../../services/api';
import { downloadBlob } from '../../utils/format';
import {
  fetchPortalArchiveDossier,
  fetchPortalArchiveYears,
  portalArchiveHonorRollDownloadUrl,
} from '../../services/portalService';

/**
 * Portail élève / parent — rubrique « Archives » : consulter les années
 * scolaires passées (bulletins, tableaux d'honneur, paiements) et imprimer.
 */
const PortalArchives = () => {
  const { t } = useTranslation();
  const [years, setYears] = useState([]);
  const [year, setYear] = useState('');
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dossierLoading, setDossierLoading] = useState(false);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await fetchPortalArchiveYears();
        if (cancelled) return;
        setYears(data);
        if (data.length) setYear(data[0].label);
        else setError(t('portalArchives.empty'));
      } catch {
        if (!cancelled) setError(t('errors.loadFailed'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  useEffect(() => {
    if (!year) return;
    let cancelled = false;
    setDossierLoading(true);
    (async () => {
      try {
        const data = await fetchPortalArchiveDossier(year);
        if (!cancelled) setRows(data);
      } catch {
        if (!cancelled) setRows([]);
      } finally {
        if (!cancelled) setDossierLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [year]);

  const downloadPdf = async (url, filename) => {
    setBusyId(url);
    try {
      const { data } = await api.get(url, { responseType: 'blob' });
      downloadBlob(data, `${filename}.pdf`);
    } finally {
      setBusyId(null);
    }
  };

  const honorAwards = useMemo(
    () => rows.flatMap((r) => (
      r.honor_awards.map((a) => ({ ...a, student: r.student }))
    )),
    [rows],
  );

  if (loading) {
    return <p className="portal-empty">{t('common.loading')}</p>;
  }

  return (
    <div>
      <h1 className="portal-title">{t('portalArchives.title')}</h1>
      <p className="portal-sub">{t('portalArchives.lede')}</p>

      {error ? <p className="portal-empty text-red-600">{error}</p> : null}

      {!error && (
        <>
          {years.length > 1 ? (
            <label className="portal-child-select block mb-4" style={{ maxWidth: 260 }}>
              <Select
                value={year}
                onChange={(e) => setYear(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg text-sm"
                aria-label={t('portalArchives.selectYear')}
              >
                {years.map((y) => (<option key={y.label} value={y.label}>{y.label}</option>))}
              </Select>
            </label>
          ) : null}

          {dossierLoading ? (
            <p className="portal-empty">{t('common.loading')}</p>
          ) : (
            <>
              {rows.map((r) => (
                <div key={r.student.id} className="portal-card mb-4">
                  <h2 className="text-base font-semibold text-gray-900 mb-2">
                    {r.student.nom_complet || `${r.student.prenom} ${r.student.nom}`}
                    {r.classe_nom ? (
                      <span className="text-sm text-gray-500 font-normal"> · {r.classe_nom}</span>
                    ) : null}
                  </h2>

                  <h3 className="text-sm font-bold text-gray-700 mt-3 mb-2">
                    {t('portalArchives.bulletins')}
                  </h3>
                  {r.bulletins.length === 0 ? (
                    <p className="text-sm text-gray-400">{t('portalArchives.none')}</p>
                  ) : (
                    <ul className="space-y-2">
                      {r.bulletins.map((b) => (
                        <li key={b.id} className="flex items-center justify-between text-sm">
                          <span>
                            {b.periode_nom}
                            {b.moyenne_generale != null ? ` · ${b.moyenne_generale}/20` : ''}
                            {b.rang ? ` · ${t('portalArchives.rank', { rank: b.rang })}` : ''}
                          </span>
                          <DownloadButton
                            busy={busyId === `/portal/bulletins/${b.id}/download/`}
                            onClick={() => downloadPdf(
                              `/portal/bulletins/${b.id}/download/`,
                              `bulletin_${r.student.matricule ?? ''}_${b.periode_nom}`,
                            )}
                          />
                        </li>
                      ))}
                    </ul>
                  )}

                  <h3 className="text-sm font-bold text-gray-700 mt-3 mb-2">
                    {t('portalArchives.payments')}
                  </h3>
                  <p className="text-sm">
                    {t('portalArchives.totalPaid')}&nbsp;
                    <strong>{r.payments_total}</strong>
                  </p>
                </div>
              ))}

              <div className="portal-card">
                <h2 className="flex items-center gap-2 text-base font-semibold text-gray-900 mb-2">
                  <Archive size={16} className="text-primary" />
                  {t('portalArchives.honor')}
                </h2>
                {honorAwards.length === 0 ? (
                  <p className="text-sm text-gray-400">{t('portalArchives.none')}</p>
                ) : (
                  <ul className="space-y-2">
                    {honorAwards.map((a) => (
                      <li key={a.id} className="flex items-center justify-between text-sm">
                        <span>
                          {a.student.nom_complet || `${a.student.prenom} ${a.student.nom}`}
                          {' · '}{a.periode_nom}
                        </span>
                        <DownloadButton
                          busy={busyId === portalArchiveHonorRollDownloadUrl(a.id)}
                          onClick={() => downloadPdf(
                            portalArchiveHonorRollDownloadUrl(a.id),
                            `tableau_honneur_${a.student.matricule ?? ''}_${a.periode_nom}`,
                          )}
                        />
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
};

const DownloadButton = ({ busy, onClick }) => {
  const { t } = useTranslation();
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={busy}
      className="text-primary hover:underline text-sm flex items-center gap-1 disabled:opacity-50"
    >
      {busy ? <Loader2 size={14} className="animate-spin" /> : <Printer size={14} />}
      {t('portalArchives.print')}
    </button>
  );
};

export default PortalArchives;
