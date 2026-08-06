import React from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import LanguageSelector from '../components/LanguageSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import './PortalLayout.css';

const PortalLayout = () => {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const { logout, user, activeSchool } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const navClass = ({ isActive }) => (isActive ? 'active' : '');

  return (
    <div className="portal-root">
      <header className="portal-header">
        <div>
          <div className="portal-brand">{t('portal.brand')}</div>
          {activeSchool?.name ? (
            <div style={{ fontSize: '0.75rem', color: '#6b7280' }}>{activeSchool.name}</div>
          ) : null}
        </div>
        <nav className="portal-nav" aria-label={t('portal.navLabel')}>
          <NavLink to="/portal" end className={navClass}>{t('portal.navHome')}</NavLink>
          <NavLink to="/portal/grades" className={navClass}>{t('portal.navGrades')}</NavLink>
          <NavLink to="/portal/attendance" className={navClass}>{t('portal.navAttendance')}</NavLink>
          <NavLink to="/portal/payments" className={navClass}>{t('portal.navPayments')}</NavLink>
          <NavLink to="/portal/bulletins" className={navClass}>{t('portal.navBulletins')}</NavLink>
        </nav>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <LanguageSelector compact value={languageCode} onChange={setLanguage} label={t('common.language')} />
          <span style={{ fontSize: '0.8125rem', color: '#374151' }}>
            {user?.first_name || user?.username}
          </span>
          <button type="button" className="portal-logout" onClick={handleLogout}>
            {t('common.logout')}
          </button>
        </div>
      </header>
      <main className="portal-main">
        <Outlet />
      </main>
    </div>
  );
};

export default PortalLayout;
