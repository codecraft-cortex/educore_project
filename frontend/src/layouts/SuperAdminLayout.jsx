import React, { useEffect, useMemo, useState } from 'react';
import { Link, useLocation, Outlet, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, Building2, Users, CreditCard, BarChart3,
  Settings, LogOut, Ticket, Database, Activity, Menu, X,
  KeyRound, Wallet, Search, ShieldCheck, Command, ArrowRight,
} from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from '../components/LanguageSelector';
import AccessibilityScale from '../components/AccessibilityScale';
import AppShellFooter from '../components/AppShellFooter';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { useAuth } from '../context/AuthContext';
import { fetchPasswordResetPendingCount } from '../services/superadminService';
import './SuperAdminLayout.css';
import './SuperAdminDark.css';

const SuperAdminLayout = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { languageCode, setLanguage } = useLanguagePreference();
  const { user, logout } = useAuth();
  const location = useLocation();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [cmdQuery, setCmdQuery] = useState('');
  const [loggingOut, setLoggingOut] = useState(false);
  const [pendingResets, setPendingResets] = useState(0);

  const displayName = user?.first_name || user?.username || t('nav.saBadge');
  const initials = (displayName || 'SA')
    .split(' ')
    .map((w) => w[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const navGroups = useMemo(() => [
    {
      id: 'global',
      label: t('nav.saGroupGlobal'),
      items: [
        { name: t('nav.saDashboard'), path: '/superadmin', icon: LayoutDashboard },
        { name: t('nav.saSchools'), path: '/superadmin/schools', icon: Building2 },
        { name: t('nav.saSubscriptions'), path: '/superadmin/subscriptions', icon: CreditCard },
        { name: t('nav.saUsers'), path: '/superadmin/users', icon: Users },
      ],
    },
    {
      id: 'finance',
      label: t('nav.saGroupFinance'),
      items: [
        { name: t('nav.saTransactions'), path: '/superadmin/transactions', icon: CreditCard },
        { name: t('nav.saRevenues'), path: '/superadmin/revenues', icon: BarChart3 },
        { name: t('nav.saAccounting'), path: '/superadmin/accounting', icon: Wallet },
      ],
    },
    {
      id: 'system',
      label: t('nav.saGroupSystem'),
      alertCount: pendingResets,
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
  ], [t, pendingResets]);

  const allNavItems = useMemo(
    () => navGroups.flatMap((g) => g.items.map((it) => ({ ...it, groupId: g.id, groupLabel: g.label }))),
    [navGroups],
  );
  const allNavPaths = useMemo(() => allNavItems.map((i) => i.path), [allNavItems]);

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

  const activeGroup = useMemo(() => {
    const matched = allNavItems.find((item) => isNavPathActive(item.path));
    return navGroups.find((g) => g.id === matched?.groupId) || navGroups[0];
  }, [allNavItems, navGroups, location.pathname]);

  const filteredCmdItems = useMemo(() => {
    const q = cmdQuery.trim().toLowerCase();
    if (!q) return allNavItems;
    return allNavItems.filter(
      (it) => it.name.toLowerCase().includes(q) || it.groupLabel.toLowerCase().includes(q),
    );
  }, [allNavItems, cmdQuery]);

  useEffect(() => {
    setMobileMenuOpen(false);
    setCmdOpen(false);
    setCmdQuery('');
  }, [location.pathname]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdOpen((v) => !v);
      } else if (e.key === 'Escape') {
        setCmdOpen(false);
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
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

  const handleLogout = async () => {
    if (loggingOut) return;
    setLoggingOut(true);
    try {
      await logout();
      navigate('/login/platform', { replace: true });
    } finally {
      setLoggingOut(false);
    }
  };

  return (
    <div className="sa-root sa-cp-shell">
      <div className="sa-cp-grid-bg" aria-hidden="true" />
      <div className="sa-cp-aurora" aria-hidden="true" />

      {/* ── TIER 1 : Master Control Bar ── */}
      <header className="sa-cp-topbar">
        <div className="sa-cp-topbar-inner">
          {/* Brand & Control Plane identity */}
          <div className="sa-cp-brand">
            <Link to="/superadmin" className="sa-cp-logo-link" aria-label={t('landing.brandHome')}>
              <img src={logo} alt="EduCore" className="sa-cp-logo" />
            </Link>
            <span className="sa-cp-slash" aria-hidden="true">/</span>
            <div className="sa-cp-env-badge">
              <ShieldCheck size={12} aria-hidden="true" />
              <span>CONTROL PLANE</span>
            </div>
            <div className="sa-cp-live-pill" title="Platform operational">
              <span className="sa-cp-live-dot" />
              <span>LIVE</span>
            </div>
          </div>

          {/* Center Domain Switcher (Desktop) */}
          <nav className="sa-cp-domains" aria-label={t('nav.saNav')}>
            {navGroups.map((group) => {
              const isCurrent = group.id === activeGroup.id;
              return (
                <button
                  key={group.id}
                  type="button"
                  onClick={() => navigate(group.items[0].path)}
                  className={`sa-cp-domain-btn ${isCurrent ? 'active' : ''}`}
                >
                  {isCurrent && (
                    <motion.span
                      layoutId="saDomainPill"
                      className="sa-cp-domain-pill"
                      transition={{ type: 'spring', bounce: 0.16, duration: 0.35 }}
                    />
                  )}
                  <span className="sa-cp-domain-label">{group.label}</span>
                  {group.alertCount > 0 ? (
                    <span className="sa-cp-domain-dot" aria-label={`${group.alertCount}`} />
                  ) : null}
                </button>
              );
            })}
          </nav>

          {/* Right Executive Utilities */}
          <div className="sa-cp-utils">
            <button
              type="button"
              className="sa-cp-cmd-btn"
              onClick={() => setCmdOpen(true)}
              title="Ctrl+K"
            >
              <Search size={14} aria-hidden="true" />
              <span className="sa-cp-cmd-text">{t('common.search') || 'Aller à…'}</span>
              <kbd className="sa-cp-kbd">
                <Command size={10} aria-hidden="true" />K
              </kbd>
            </button>

            {pendingResets > 0 ? (
              <Link
                to="/superadmin/password-resets"
                className="sa-cp-alert-chip"
                title={t('nav.saPasswordResets')}
              >
                <KeyRound size={13} aria-hidden="true" />
                <span>{pendingResets > 99 ? '99+' : pendingResets}</span>
              </Link>
            ) : null}

            <LanguageSelector
              compact
              value={languageCode}
              onChange={setLanguage}
              label={t('common.language')}
            />

            <div className="sa-cp-a11y">
              <AccessibilityScale />
            </div>

            <div className="sa-cp-user-chip">
              <div className="sa-cp-avatar">{initials}</div>
              <div className="sa-cp-user-meta">
                <span className="sa-cp-user-name">{displayName}</span>
                <span className="sa-cp-user-role">{t('nav.saBadge')}</span>
              </div>
            </div>

            <button
              type="button"
              className="sa-cp-logout-btn"
              disabled={loggingOut}
              onClick={handleLogout}
              title={t('common.logout')}
              aria-label={t('common.logout')}
            >
              <LogOut size={15} aria-hidden="true" />
            </button>

            <button
              type="button"
              className="sa-cp-mobile-toggle"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label={t('nav.openMenu')}
            >
              {mobileMenuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>
      </header>

      {/* ── TIER 2 : Contextual Sub-Navigation Ribbon ── */}
      <div className="sa-cp-subnav">
        <div className="sa-cp-subnav-inner">
          <div className="sa-cp-subtabs">
            {activeGroup.items.map((item) => {
              const Icon = item.icon;
              const active = isNavPathActive(item.path);
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`sa-cp-subtab ${active ? 'active' : ''}`}
                  aria-current={active ? 'page' : undefined}
                >
                  <Icon size={15} className="sa-cp-subtab-icon" aria-hidden="true" />
                  <span>{item.name}</span>
                  {item.badge > 0 ? (
                    <span className="sa-cp-subtab-badge">
                      {item.badge > 99 ? '99+' : item.badge}
                    </span>
                  ) : null}
                  {active && (
                    <motion.span
                      layoutId="saSubTabUnderline"
                      className="sa-cp-subtab-line"
                      transition={{ type: 'spring', bounce: 0.15, duration: 0.35 }}
                    />
                  )}
                </Link>
              );
            })}
          </div>
          <div className="sa-cp-subnav-meta">
            <span className="sa-cp-crumb-group">{activeGroup.label}</span>
          </div>
        </div>
      </div>

      {/* ── Mobile Command Drawer ── */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <motion.div
            key="sa-mobile-drawer"
            className="sa-cp-mobile-drawer"
            initial={{ opacity: 0, y: -12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -12 }}
            transition={{ duration: 0.18 }}
          >
            {navGroups.map((group) => (
              <div key={group.id} className="sa-cp-mobile-group">
                <p className="sa-cp-mobile-group-label">{group.label}</p>
                <div className="sa-cp-mobile-links">
                  {group.items.map((item) => {
                    const Icon = item.icon;
                    const active = isNavPathActive(item.path);
                    return (
                      <Link
                        key={item.path}
                        to={item.path}
                        onClick={() => setMobileMenuOpen(false)}
                        className={`sa-cp-mobile-link ${active ? 'active' : ''}`}
                      >
                        <Icon size={15} aria-hidden="true" />
                        <span>{item.name}</span>
                        {item.badge > 0 ? (
                          <span className="sa-cp-subtab-badge">{item.badge}</span>
                        ) : null}
                      </Link>
                    );
                  })}
                </div>
              </div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Quick Jump Command Palette (Ctrl+K) ── */}
      <AnimatePresence>
        {cmdOpen && (
          <motion.div
            key="sa-cmd-backdrop"
            className="sa-cp-cmd-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setCmdOpen(false)}
          >
            <motion.div
              className="sa-cp-cmd-modal"
              initial={{ opacity: 0, scale: 0.96, y: -10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.96, y: -10 }}
              transition={{ duration: 0.16 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="sa-cp-cmd-input-row">
                <Search size={16} className="sa-cp-cmd-icon" />
                <input
                  type="text"
                  autoFocus
                  value={cmdQuery}
                  onChange={(e) => setCmdQuery(e.target.value)}
                  placeholder="Jump to module, schools, revenues, backups…"
                  className="sa-cp-cmd-input"
                />
                <button
                  type="button"
                  onClick={() => setCmdOpen(false)}
                  className="sa-cp-cmd-esc"
                >
                  ESC
                </button>
              </div>
              <div className="sa-cp-cmd-list">
                {filteredCmdItems.map((it) => {
                  const Icon = it.icon;
                  return (
                    <button
                      key={it.path}
                      type="button"
                      className="sa-cp-cmd-item"
                      onClick={() => {
                        navigate(it.path);
                        setCmdOpen(false);
                      }}
                    >
                      <Icon size={15} className="sa-cp-cmd-item-icon" />
                      <span className="sa-cp-cmd-item-name">{it.name}</span>
                      <span className="sa-cp-cmd-item-group">{it.groupLabel}</span>
                      <ArrowRight size={13} className="sa-cp-cmd-item-arrow" />
                    </button>
                  );
                })}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Main Content Workspace ── */}
      <main className="sa-cp-main">
        <div className="sa-cp-container">
          <Outlet />
        </div>
        <div className="sa-cp-footer-wrap">
          <AppShellFooter />
        </div>
      </main>
    </div>
  );
};

export default SuperAdminLayout;
