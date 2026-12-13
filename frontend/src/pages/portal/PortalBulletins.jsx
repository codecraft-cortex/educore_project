import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../services/api';
import { downloadBlob } from '../../utils/format';
import {
  fetchPortalBulletins,
  fetchPortalMe,
} from '../../services/portalService';

const PortalBulletins = () => {
  const { t } = useTranslation();
  const [profile, setProfile] = useState(null);
  const [rows, setRows] = useState([]);
  const [studentId, setStudentId] = useState('');
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(null);

  const isParent = profile?.role === 'parent';
  const children = profile?.children || [];

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const me = await fetchPortalMe();
        if (cancelled) return;
        setProfile(me);
        if (me.role === 'parent' && me.children?.length === 1) {
          setStudentId(String(me.children[0].id));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (loading) return;
    if (isParent && !studentId) {
      setRows([]);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const params = isParent && studentId ? { student_id: studentId } : {};
        const data = await fetchPortalBulletins(params);
        if (!cancelled) setRows(data);
      } catch {
        if (!cancelled) setRows([]);
      }
    })();
    return () => { cancelled = true; };
  }, [loading, isParent, studentId]);

  const handleDownload = async (id, label, lang = 'fr') => {
    const key = `${id}-${lang}`;
    setDownloading(key);
    try {
      const { data } = await api.get(`/portal/bulletins/${id}/download/`, {
        params: { lang },
        responseType: 'blob',
      });
      downloadBlob(data, `${label || 'bulletin'}_${lang.toUpperCase()}.pdf`);
    } catch {
      /* ignore */
    } finally {
      setDownloading(null);
    }
  };

  if (loading) return <p className="portal-empty">{t('common.loading')}</p>;

  return (
    <div>
      <h1 className="portal-title">{t('portal.bulletinsTitle')}</h1>
      <p className="portal-sub">{t('portal.bulletinsSub')}</p>

      {isParent && children.length > 1 ? (
        <div className="portal-child-select">
          <label htmlFor="portal-bul-child" className="text-sm text-gray-600 block mb-1">
            {t('portal.selectChild')}
          </label>
          <Select
            id="portal-bul-child"
            value={studentId}
            onChange={(e) => setStudentId(e.target.value)}
          >
            <option value="">{t('portal.chooseChild')}</option>
            {children.map((c) => (
              <option key={c.id} value={c.id}>{c.prenom} {c.nom}</option>
            ))}
          </Select>
        </div>
      ) : null}

      <div className="portal-card">
        {rows.length === 0 ? (
          <p className="portal-empty">{t('portal.noBulletins')}</p>
        ) : (
          <table className="portal-table">
            <thead>
              <tr>
                {isParent ? <th>{t('portal.student')}</th> : null}
                <th>{t('portal.period')}</th>
                <th>{t('portal.average')}</th>
                <th>{t('portal.rank')}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.map((b) => (
                <tr key={b.id}>
                  {isParent ? <td>{b.student_nom}</td> : null}
                  <td>{b.periode_nom}</td>
                  <td>{b.moyenne_generale ?? '—'}</td>
                  <td>
                    {b.rang && b.effectif_classe
                      ? `${b.rang}/${b.effectif_classe}`
                      : '—'}
                  </td>
                  <td className="text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        className="px-2.5 py-1 rounded-md text-xs font-semibold bg-primary/10 text-primary hover:bg-primary/20 disabled:opacity-50 transition-colors"
                        disabled={downloading === `${b.id}-fr`}
                        onClick={() => handleDownload(b.id, `bulletin_${b.periode_nom}`, 'fr')}
                        title="Télécharger le bulletin en Français"
                      >
                        {downloading === `${b.id}-fr` ? '...' : 'PDF (FR)'}
                      </button>
                      <button
                        type="button"
                        className="px-2.5 py-1 rounded-md text-xs font-semibold bg-indigo-50 text-indigo-700 hover:bg-indigo-100 disabled:opacity-50 transition-colors"
                        disabled={downloading === `${b.id}-en`}
                        onClick={() => handleDownload(b.id, `bulletin_${b.periode_nom}`, 'en')}
                        title="Download report card in English"
                      >
                        {downloading === `${b.id}-en` ? '...' : 'PDF (EN)'}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default PortalBulletins;
