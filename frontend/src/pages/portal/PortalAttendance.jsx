import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { fetchPortalAttendance, fetchPortalMe } from '../../services/portalService';

const STATUS_CLASS = {
  present: 'text-emerald-700',
  absent: 'text-rose-700',
  late: 'text-amber-700',
  excused: 'text-blue-700',
};

const PortalAttendance = () => {
  const { t } = useTranslation();
  const [profile, setProfile] = useState(null);
  const [rows, setRows] = useState([]);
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
      setRows([]);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const params = isParent && studentId ? { student_id: studentId } : {};
        const data = await fetchPortalAttendance(params);
        if (!cancelled) setRows(data);
      } catch {
        if (!cancelled) setRows([]);
      }
    })();
    return () => { cancelled = true; };
  }, [loading, isParent, studentId]);

  if (loading) return <p className="portal-empty">{t('common.loading')}</p>;

  return (
    <div>
      <h1 className="portal-title">{t('portal.attendanceTitle')}</h1>
      <p className="portal-sub">{t('portal.attendanceSub')}</p>

      {isParent && children.length > 1 ? (
        <div className="portal-child-select">
          <label htmlFor="portal-att-child" className="text-sm text-gray-600 block mb-1">
            {t('portal.selectChild')}
          </label>
          <Select
            id="portal-att-child"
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
          <p className="portal-empty">{t('portal.noAttendance')}</p>
        ) : (
          <table className="portal-table">
            <thead>
              <tr>
                {isParent ? <th>{t('portal.student')}</th> : null}
                <th>{t('common.date')}</th>
                <th>{t('common.status')}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  {isParent ? <td>{r.student_nom}</td> : null}
                  <td>{r.date}</td>
                  <td className={STATUS_CLASS[r.status] || ''}>{r.status_display}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default PortalAttendance;
