import React, { useEffect, useState } from 'react';
import { Link, useLocation, Outlet, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, Building2, Users, CreditCard, BarChart3,
  Settings, LogOut, ChevronRight,
  Ticket, Database, Activity, Menu, Zap, KeyRound, Wallet,
} from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from '../components/LanguageSelector';
import AccessibilityScale from '../components/AccessibilityScale';
import AppShellFooter from '../components/AppShellFooter';
import SwooshNavBar from '../components/SwooshNavBar';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { useAuth } from '../context/AuthContext';
import { fetchPasswordResetPendingCount } from '../services/superadminService';
import './SuperAdminLayout.css';

const SuperAdminLayout = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { languageCode, setLanguage } = useLanguagePreference();
  const { user, logout } = useAuth();
  const location = useLocation();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const [pendingResets, setPendingResets] = useState(0);
  const displayName =
    user?.first_name || user?.username || t('nav.saBadge');
  const initials = (displayName || 'SA')
    .split(' ')
    .map((w) => w[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const navGroups = [
    {
      label: t('nav.saGroupGlobal'),
      items: [
        { name: t('nav.saDashboard'), path: '/superadmin', icon: LayoutDashboard },
        { name: t('nav.saSchools'), path: '/superadmin/schools', icon: Building2 },
        { name: t('nav.saSubscriptions'), path: '/superadmin/subscriptions', icon: CreditCard },
        { name: t('nav.saUsers'), path: '/superadmin/users', icon: Users },
      ],
    },
    {
      label: t('nav.saGroupFinance'),
      items: [
        { name: t('nav.saTransactions'), path: '/superadmin/transactions', icon: CreditCard },
        { name: t('nav.saRevenues'), path: '/superadmin/revenues', icon: BarChart3 },
        { name: t('nav.saAccounting'), path: '/superadmin/accounting', icon: Wallet },
      ],
    },
    {
      label: t('nav.saGroupSystem'),
      items: [
        { name: t('nav.saReports'), path: '/superadmin/reports', icon: Activity },
        { name: t('nav.saBackups'), path: '/superadmin/backups', icon: Database },
        { name: t('nav.saTickets'), path: '/superadmin/tickets', icon: Ticket },
        {
          name: t('nav.saPasswordResets'),
          path: '/superadmin/password-resets',
          icon: KeyRound,
          badge: pendingResets,
        },
        { name: t('nav.saSettings'), path: '/superadmin/settings', icon: Settings },
      ],
    },
  ];

  const allNavPaths = navGroups.flatMap((g) => g.items.map((item) => item.path));

  /** Active si match exact, ou préfixe — sans activer un parent quand un enfant plus précis matche. */
  const isNavPathActive = (itemPath) => {
    const pathname = location.pathname;
    if (pathname === itemPath) return true;
    if (!pathname.startsWith(`${itemPath}/`)) return false;
    return !allNavPaths.some(
      (p) =>
        p !== itemPath
        && p.startsWith(`${itemPath}/`)
        && (pathname === p || pathname.startsWith(`${p}/`)),
    );
  };

  useEffect(() => {
    setIsSidebarOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onResize = () => {
      if (window.innerWidth >= 1024) setIsSidebarOpen(false);
    };
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  useEffect(() => {
    let cancelled = false;
    const load = () => {
      fetchPasswordResetPendingCount()
        .then((n) => { if (!cancelled) setPendingResets(Number(n) || 0); })
        .catch(() => { if (!cancelled) setPendingResets(0); });
    };
    load();
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') load();
    }, 35000);
    const onVis = () => {
      if (document.visibilityState === 'visible') load();
    };
    document.addEventListener('visibilitychange', onVis);
    window.addEventListener('focus', onVis);
    return () => {
      cancelled = true;
      clearInterval(timer);
      document.removeEventListener('visibilitychange', onVis);
      window.removeEventListener('focus', onVis);
    };
  }, [location.pathname]);

  return (
    <div className="sa-root">
      <div className="sa-bg-orb sa-bg-orb-1" aria-hidden="true" />
      <div className="sa-bg-orb sa-bg-orb-2" aria-hidden="true" />

      <AnimatePresence>
        {isSidebarOpen && (
          <motion.div
            key="sa-overlay"
            className="sa-overlay"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            onClick={() => setIsSidebarOpen(false)}
            aria-hidden="true"
          />
        )}
      </AnimatePresence>

      <motion.aside
        className="sa-sidebar"
        initial={false}
        animate={{ x: isSidebarOpen || window.innerWidth >= 1024 ? 0 : -280 }}
        transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
      >
        <div className="sa-logo-bar">
          <Link to="/" className="sa-logo-wrap" aria-label={t('landing.brandHome')}>
            <img src={logo} alt="EduCore" className="sa-logo" />
          </Link>
          <div className="sa-admin-badge">
            <Zap size={10} aria-hidden="true" />
            {t('nav.saBadge')}
          </div>
        </div>

        <nav className="sa-nav" aria-label={t('nav.saNav')}>
          {navGroups.map((group) => (
            <div key={group.label} className="sa-nav-group">
              <p className="label-caps sa-group-label">{group.label}</p>
              {group.items.map((item) => {
                const Icon = item.icon;
                const active = isNavPathActive(item.path);
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    onClick={() => setIsSidebarOpen(false)}
                    className={`sa-nav-item ${active ? 'active' : ''}`}
                    aria-current={active ? 'page' : undefined}
                  >
                    {active && (
                      <motion.div
                        layoutId="saActiveIndicator"
                        className="sa-nav-active-bg"
                        transition={{ type: 'spring', bounce: 0.15, duration: 0.4 }}
                      />
                    )}
                    <Icon className="sa-nav-icon" aria-hidden="true" />
                    <span className="sa-nav-label">{item.name}</span>
                    {item.badge > 0 ? (
                      <span className="sa-nav-badge" aria-label={`${item.badge}`}>
                        {item.badge > 99 ? '99+' : item.badge}
                      </span>
                    ) : null}
                    {active && <ChevronRight className="sa-nav-chevron" size={13} aria-hidden="true" />}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sa-sidebar-footer">
          <div className="sa-user-row">
            <div className="sa-avatar">{initials}</div>
            <div className="sa-user-info">
              <p className="sa-user-name">{displayName}</p>
              <p className="sa-user-status">
                <span className="sa-online-dot" aria-hidden="true" />
                {t('common.online')}
              </p>
            </div>
          </div>
          <div className="sa-sidebar-actions">
            <AccessibilityScale />
            <button
              type="button"
              className="sa-back-btn"
              disabled={loggingOut}
              title={t('common.logout')}
              aria-label={t('common.logout')}
              onClick={async () => {
                if (loggingOut) return;
                setLoggingOut(true);
                try {
                  await logout();
                  navigate('/login/platform', { replace: true });
                } finally {
                  setLoggingOut(false);
                }
              }}
            >
              <LogOut size={15} aria-hidden="true" />
              <span>{loggingOut ? t('common.loading') : t('common.logout')}</span>
            </button>
          </div>
        </div>
      </motion.aside>

      <div className="sa-content-area">
        <div className="sa-header-shell">
          <SwooshNavBar className="sa-header">
            <div className="sa-header-left">
              <button
                type="button"
                className="sa-menu-btn"
                onClick={() => setIsSidebarOpen((v) => !v)}
                aria-label={t('nav.openMenu')}
              >
                <Menu size={18} aria-hidden="true" />
              </button>
            </div>

            <div className="sa-header-right">
              <LanguageSelector
                compact
                value={languageCode}
                onChange={setLanguage}
                label={t('common.language')}
              />
              <div className="sa-header-user">
                <div className="sa-header-avatar">{initials}</div>
                <div className="sa-header-user-info">
                  <p className="sa-header-name">{displayName}</p>
                  <p className="sa-header-role">{t('nav.saBadge')}</p>
                </div>
              </div>
            </div>
          </SwooshNavBar>
        </div>

        <main className="sa-main">
          <div className="sa-main-motion">
            <Outlet />
          </div>
          <AppShellFooter />
        </main>
      </div>
    </div>
  );
};

export default SuperAdminLayout;
