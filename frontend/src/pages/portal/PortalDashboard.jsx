import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { fetchPortalMe } from '../../services/portalService';

const PortalDashboard = () => {
  const { t } = useTranslation();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await fetchPortalMe();
        if (!cancelled) setProfile(data);
      } catch {
        if (!cancelled) setError(t('portal.loadError'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  if (loading) {
    return <p className="portal-empty">{t('common.loading')}</p>;
  }

  if (error) {
    return <p className="portal-empty">{error}</p>;
  }

  const isParent = profile?.role === 'parent';

  return (
    <div>
      <h1 className="portal-title">{t('portal.dashboardTitle')}</h1>
      <p className="portal-sub">{t('portal.dashboardSub')}</p>

      <div className="portal-card">
        {isParent ? (
          <>
            <h2 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '0.75rem' }}>
              {t('portal.children')}
            </h2>
            {(profile.children || []).length === 0 ? (
              <p className="portal-empty">{t('portal.noChildren')}</p>
            ) : (
              <ul style={{ margin: 0, paddingLeft: '1.25rem' }}>
                {profile.children.map((c) => (
                  <li key={c.id} style={{ marginBottom: '0.35rem' }}>
                    {c.prenom} {c.nom} — {c.classe_nom || t('common.withoutClass')}
                  </li>
                ))}
              </ul>
            )}
          </>
        ) : profile?.student ? (
          <>
            <h2 style={{ fontSize: '1.1rem', fontWeight: 700 }}>
              {profile.student.prenom} {profile.student.nom}
            </h2>
            <p className="portal-sub" style={{ marginBottom: 0 }}>
              {profile.student.matricule} · {profile.student.classe_nom || t('common.withoutClass')}
            </p>
          </>
        ) : (
          <p className="portal-empty">{t('portal.noProfile')}</p>
        )}
      </div>

      <div className="portal-card" style={{ marginTop: '1rem' }}>
        <h2 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '0.75rem' }}>
          {t('portal.quickLinks')}
        </h2>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
          <Link to="/portal/grades" className="text-primary text-sm font-medium hover:underline">
            {t('portal.navGrades')}
          </Link>
          <Link to="/portal/attendance" className="text-primary text-sm font-medium hover:underline">
            {t('portal.navAttendance')}
          </Link>
          <Link to="/portal/payments" className="text-primary text-sm font-medium hover:underline">
            {t('portal.navPayments')}
          </Link>
          <Link to="/portal/bulletins" className="text-primary text-sm font-medium hover:underline">
            {t('portal.navBulletins')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export default PortalDashboard;
