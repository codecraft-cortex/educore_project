import Select from '../../components/Select';
import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { fetchPortalGrades, fetchPortalMe } from '../../services/portalService';

const PortalGrades = () => {
  const { t } = useTranslation();
  const [profile, setProfile] = useState(null);
  const [grades, setGrades] = useState([]);
  const [studentId, setStudentId] = useState('');
  const [loading, setLoading] = useState(true);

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
      setGrades([]);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const params = isParent && studentId ? { student_id: studentId } : {};
        const rows = await fetchPortalGrades(params);
        if (!cancelled) setGrades(rows);
      } catch {
        if (!cancelled) setGrades([]);
      }
    })();
    return () => { cancelled = true; };
  }, [loading, isParent, studentId]);

  const grouped = useMemo(() => {
    const map = new Map();
    grades.forEach((g) => {
      const key = g.periode;
      if (!map.has(key)) map.set(key, []);
      map.get(key).push(g);
    });
    return map;
  }, [grades]);

  if (loading) return <p className="portal-empty">{t('common.loading')}</p>;

  return (
    <div>
      <h1 className="portal-title">{t('portal.gradesTitle')}</h1>
      <p className="portal-sub">{t('portal.gradesSub')}</p>

      {isParent && children.length > 1 ? (
        <div className="portal-child-select">
          <label htmlFor="portal-grade-child" className="text-sm text-gray-600 block mb-1">
            {t('portal.selectChild')}
          </label>
          <Select
            id="portal-grade-child"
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

      {grades.length === 0 ? (
        <div className="portal-card">
          <p className="portal-empty">{t('portal.noGrades')}</p>
        </div>
      ) : (
        [...grouped.entries()].map(([periodeId, notes]) => (
          <div key={periodeId} className="portal-card">
            <h2 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '0.75rem' }}>
              {notes[0]?.periode_nom || t('portal.period')}
            </h2>
            <table className="portal-table">
              <thead>
                <tr>
                  <th>{t('portal.subject')}</th>
                  <th>{t('portal.grade')}</th>
                  <th>{t('portal.on20')}</th>
                </tr>
              </thead>
              <tbody>
                {notes.map((n) => (
                  <tr key={n.id}>
                    <td>{n.matiere_nom}</td>
                    <td>{n.note}/{n.note_max}</td>
                    <td>{n.note_sur_20?.toFixed?.(2) ?? n.note_sur_20}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))
      )}
    </div>
  );
};

export default PortalGrades;
