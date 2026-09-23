import React, { useState, useEffect } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard,
  Users,
  GraduationCap,
  CreditCard,
  Settings,
  LogOut,
  Calendar as CalendarIcon,
  Briefcase,
  Package,
  Building2,
  ShieldCheck,
  ChevronRight,
  ClipboardCheck,
  BookOpen,
  CalendarClock,
  Wallet,
} from 'lucide-react';
import logo from '../assets/logo.png';
import LanguageSelector from '../components/LanguageSelector';
import { NotificationBell } from '../components/HeaderInbox';

import AccessibilityScale from '../components/AccessibilityScale';
import AppShellFooter from '../components/AppShellFooter';
import SwooshNavBar from '../components/SwooshNavBar';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { displayFirstName } from '../utils/userDisplay';
import { hydrateOfflineCache } from '../services/db';
import './MainLayout.css';

/** Prefetch lazy route chunks on hover/focus (faster sidebar nav). */
const ROUTE_PREFETCH = {
  '/': () => import('../pages/Dashboard'),
  '/students': () => import('../pages/students/StudentsList'),
  '/finances': () => import('../pages/finances/FinanceDashboard'),
  '/academics': () => import('../pages/academics/AcademicsDashboard'),
  '/exams': () => import('../pages/exams/ExamsDashboard'),
  '/hr': () => import('../pages/hr/HRDashboard'),
  '/stock': () => import('../pages/stock/StockDashboard'),
  '/accounting': () => import('../pages/accounting/AccountingDashboard'),
  '/settings': () => import('../pages/settings/Settings'),
  '/timetable': () => import('../pages/exams/ExamCalendar'),
  '/subjects': () => import('../pages/subjects/SubjectsHub'),
};

function prefetchRoute(path) {
  const loader = ROUTE_PREFETCH[path];
  if (loader) void loader();
}

const MorphMenu = ({ isOpen, onClick, openLabel, closeLabel }) => (
  <button
    onClick={onClick}
    className="ml-menu-btn"
    aria-label={isOpen ? closeLabel : openLabel}
  >
    <svg width="18" height="18" viewBox="0 0 14 14" fill="none" aria-hidden="true">
      <motion.line
        x1="2" y1="3.5" x2="12" y2="3.5"
        stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"
        animate={isOpen
          ? { x1: 2, y1: 7, x2: 12, y2: 7, rotate: 45, originX: '50%', originY: '50%' }
          : { x1: 2, y1: 3.5, x2: 12, y2: 3.5 }
        }
        transition={{ duration: 0.25, ease: [0.23, 1, 0.32, 1] }}
      />
      <motion.line
        x1="2" y1="7" x2="12" y2="7"
        stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"
        animate={{ opacity: isOpen ? 0 : 1, scaleX: isOpen ? 0 : 1 }}
        transition={{ duration: 0.2 }}
      />
      <motion.line
        x1="2" y1="10.5" x2="12" y2="10.5"
        stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"
        animate={isOpen
          ? { x1: 2, y1: 7, x2: 12, y2: 7, rotate: -45, originX: '50%', originY: '50%' }
          : { x1: 2, y1: 10.5, x2: 12, y2: 10.5 }
        }
        transition={{ duration: 0.25, ease: [0.23, 1, 0.32, 1] }}
      />
    </svg>
  </button>
);

/** Active si match exact, ou préfixe — sans activer un parent quand un enfant plus précis matche. */
function isNavPathActive(pathname, itemPath, allPaths) {
  if (pathname === itemPath) return true;
  if (!pathname.startsWith(`${itemPath}/`)) return false;
  const hasMoreSpecific = allPaths.some(
    (p) =>
      p !== itemPath
      && p.startsWith(`${itemPath}/`)
      && (pathname === p || pathname.startsWith(`${p}/`)),
  );
  return !hasMoreSpecific;
}

const NavItem = ({ item, isActive, onClick }) => {
  const Icon = item.icon;
  return (
    <Link
      to={item.path}
      onClick={onClick}
      onMouseEnter={() => prefetchRoute(item.path)}
      onFocus={() => prefetchRoute(item.path)}
      className={`ml-nav-item ${isActive ? 'active' : ''}`}
      aria-current={isActive ? 'page' : undefined}
    >
      {isActive && (
        <motion.div
          layoutId="activeIndicator"
          className="ml-nav-active-bg"
          transition={{ type: 'spring', bounce: 0.15, duration: 0.4 }}
        />
      )}
      <Icon className="ml-nav-icon" aria-hidden="true" />
      <span className="ml-nav-label">{item.name}</span>
      {isActive && <ChevronRight className="ml-nav-chevron" size={14} aria-hidden="true" />}
    </Link>
  );
};

const MainLayout = () => {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const { user, logout, affiliations, activeSchool, activeRole, effectiveRole, switchSchool, switchRole } = useAuth();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [switching, setSwitching] = useState(false);
  const location = useLocation();

  useEffect(() => {
    if (!activeSchool?.id || !navigator.onLine) return undefined;
    // Defer offline hydrate so dashboard APIs win the first paint after login.
    let cancelled = false;
    const run = () => {
      if (!cancelled) void hydrateOfflineCache({ force: false, includeRosters: false });
    };
    let idleId;
    let timeoutId;
    if (typeof window !== 'undefined' && 'requestIdleCallback' in window) {
      idleId = window.requestIdleCallback(run, { timeout: 4000 });
    } else {
      timeoutId = window.setTimeout(run, 2500);
    }
    return () => {
      cancelled = true;
      if (idleId != null && typeof window.cancelIdleCallback === 'function') {
        window.cancelIdleCallback(idleId);
      }
      if (timeoutId != null) window.clearTimeout(timeoutId);
    };
  }, [activeSchool?.id]);

  const roleMatches = (allowed) => {
    if (!allowed) return true;
    if (!effectiveRole) return false;
    return allowed.includes(effectiveRole);
  };

  const navItems = [
    { name: t('nav.dashboard'), path: '/dashboard', icon: LayoutDashboard, roles: null },
    { name: t('nav.students'), path: '/students', icon: Users, roles: ['admin', 'teacher', 'surveillant', 'readonly'] },
    { name: t('nav.classes'), path: '/classes', icon: Building2, roles: ['admin', 'teacher', 'surveillant'] },
    { name: t('nav.attendance'), path: '/academics/attendance', icon: ClipboardCheck, roles: ['admin', 'teacher', 'surveillant'] },
    { name: t('nav.academics'), path: '/academics', icon: GraduationCap, roles: ['admin', 'teacher', 'readonly'] },
    { name: t('nav.subjects'), path: '/subjects', icon: BookOpen, roles: ['admin', 'teacher'] },
    { name: t('nav.timetable'), path: '/timetable', icon: CalendarClock, roles: ['admin', 'teacher'] },
    { name: t('nav.exams'), path: '/exams', icon: CalendarIcon, roles: ['admin', 'teacher'] },
    { name: t('nav.finances'), path: '/finances', icon: CreditCard, roles: ['admin', 'accountant'] },
    { name: t('nav.accounting'), path: '/accounting', icon: Wallet, roles: ['admin', 'accountant'] },
    { name: t('nav.verification'), path: '/finances/verify', icon: ShieldCheck, roles: ['admin', 'accountant'] },
    { name: t('nav.hr'), path: '/hr', icon: Briefcase, roles: ['admin', 'accountant'] },
    { name: t('nav.stock'), path: '/stock', icon: Package, roles: ['admin', 'accountant'] },
  ];

  const settingsItems = [
    { name: t('nav.settingsGeneral'), path: '/settings', icon: Settings, roles: ['admin'] },
    { name: t('nav.settingsAdvanced'), path: '/settings/advanced', icon: ShieldCheck, roles: ['admin'] },
  ];

  const canSee = (item) => roleMatches(item.roles);
  const visibleNav = navItems.filter(canSee);
  const visibleSettings = settingsItems.filter(canSee);
  const navPaths = visibleNav.map((item) => item.path);
  const settingsPaths = visibleSettings.map((item) => item.path);

  const activeAff = affiliations?.find((a) => a.school_id === activeSchool?.id);
  const rolesForActive = activeAff?.roles?.length
    ? activeAff.roles
    : activeRole
      ? [{ role: activeRole }]
      : [];

  const handleSwitchSchool = async (e) => {
    const schoolId = Number(e.target.value);
    if (!schoolId || schoolId === activeSchool?.id) return;
    const aff = affiliations.find((a) => a.school_id === schoolId);
    const nextRole = aff?.roles?.[0]?.role || aff?.role;
    if (!nextRole) return;
    setSwitching(true);
    try {
      await switchSchool(schoolId, nextRole);
      window.location.reload();
    } catch (err) {
      console.error(err);
    } finally {
      setSwitching(false);
    }
  };

  const handleSwitchRole = async (e) => {
    const next = e.target.value;
    if (!next || next === activeRole) return;
    setSwitching(true);
    try {
      await switchRole(next);
      window.location.reload();
    } catch (err) {
      console.error(err);
    } finally {
      setSwitching(false);
    }
  };

  useEffect(() => {
    const main = document.getElementById('ml-main-content');
    if (!main) return;
    const onScroll = () => setScrolled(main.scrollTop > 10);
    main.addEventListener('scroll', onScroll, { passive: true });
    return () => main.removeEventListener('scroll', onScroll);
  }, []);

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

  const ROLE_LABELS = {
    admin: t('roles.admin'),
    accountant: t('roles.accountant'),
    teacher: t('roles.teacher'),
    surveillant: t('roles.surveillant'),
    readonly: t('roles.readonly'),
    super_admin: t('nav.saBadge'),
  };
  const roleLabel = ROLE_LABELS[effectiveRole] || ROLE_LABELS[activeRole] || effectiveRole || '—';

  const firstName = displayFirstName(user, t('nav.userFallback'));
  const initials = (user?.first_name || user?.last_name || user?.username || 'U')
    .split(' ')
    .map((w) => w[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);

  return (
    <div className="ml-root">
      <div className="ml-bg-orb ml-bg-orb-1" aria-hidden="true" />
      <div className="ml-bg-orb ml-bg-orb-2" aria-hidden="true" />

      <AnimatePresence>
        {isSidebarOpen && (
          <motion.div
            key="overlay"
            className="ml-overlay"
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
        className="ml-sidebar glass-sidebar"
        initial={false}
        animate={{ x: isSidebarOpen || window.innerWidth >= 1024 ? 0 : -280 }}
        transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
      >
        <div className="ml-sidebar-logo">
          <Link to="/" className="ml-logo-home" aria-label={t('landing.brandHome')}>
            <img src={logo} alt="EduCore" className="ml-logo-img" />
          </Link>
          <span className="ml-logo-badge">PRO</span>
        </div>

        <nav className="ml-nav" aria-label={t('nav.main')}>
          <div className="ml-nav-section">
            {visibleNav.map((item) => (
              <NavItem
                key={item.path}
                item={item}
                isActive={isNavPathActive(location.pathname, item.path, navPaths)}
                onClick={() => setIsSidebarOpen(false)}
              />
            ))}
          </div>

          {visibleSettings.length > 0 && (
            <>
              <div className="ml-nav-divider" />
              <div className="ml-nav-section">
                <p className="label-caps ml-section-label">{t('nav.settingsSection')}</p>
                {visibleSettings.map((item) => (
                  <NavItem
                    key={item.path}
                    item={item}
                    isActive={isNavPathActive(location.pathname, item.path, settingsPaths)}
                    onClick={() => setIsSidebarOpen(false)}
                  />
                ))}
              </div>
            </>
          )}
        </nav>

        <div className="ml-sidebar-footer">
          <div className="ml-user-card">
            <div className="ml-user-avatar">
              {initials}
              <span className="ml-user-status" aria-label={t('common.online')} />
            </div>
            <div className="ml-user-info">
              <p className="ml-user-name">{firstName}</p>
              <p className="ml-user-role">{roleLabel}</p>
            </div>
          </div>
          <div className="ml-sidebar-actions">
            <AccessibilityScale />
            <button onClick={logout} className="ml-logout-btn" aria-label={t('common.logout')}>
              <LogOut size={16} aria-hidden="true" />
              <span>{t('common.logout')}</span>
            </button>
          </div>
        </div>
      </motion.aside>

      <div className="ml-content-area">
        <div className={`ml-header-shell ${scrolled ? 'scrolled' : ''}`}>
          <SwooshNavBar className="ml-header">
            <div className="ml-header-left">
              <MorphMenu
                isOpen={isSidebarOpen}
                onClick={() => setIsSidebarOpen((v) => !v)}
                openLabel={t('nav.openMenu')}
                closeLabel={t('nav.closeMenu')}
              />

            </div>

            <div className="ml-header-right">
              <LanguageSelector
                compact
                className="ml-lang"
                value={languageCode}
                onChange={setLanguage}
                label={t('common.language')}
              />
              <NotificationBell autoFetch pollInterval={35000} />
              {affiliations?.length > 0 && (
                <label className="ml-school-switch">
                  <Building2 size={16} aria-hidden="true" />
                  <select
                    aria-label={t('nav.switchSchool')}
                    value={activeSchool?.id || ''}
                    onChange={handleSwitchSchool}
                    disabled={switching || affiliations.length < 2}
                  >
                    {affiliations.map((a) => (
                      <option key={a.school_id} value={a.school_id}>
                        {a.name}
                      </option>
                    ))}
                  </select>
                  {rolesForActive.length > 1 && (
                    <select
                      aria-label={t('nav.switchRole')}
                      value={activeRole || ''}
                      onChange={handleSwitchRole}
                      disabled={switching}
                    >
                      {rolesForActive.map((r) => (
                        <option key={r.role} value={r.role}>
                          {ROLE_LABELS[r.role] || r.role_display || r.role}
                        </option>
                      ))}
                    </select>
                  )}
                </label>
              )}

              <div className="ml-header-user">
                <div className="ml-header-avatar">{initials}</div>
                <div className="ml-header-user-info">
                  <p className="ml-header-name">{firstName}</p>
                  <p className="ml-header-role">{roleLabel}</p>
                </div>
              </div>
            </div>
          </SwooshNavBar>
        </div>

        <main id="ml-main-content" className="ml-main">
          <div className="ml-main-page">
            <Outlet />
          </div>
          <AppShellFooter />
        </main>
      </div>
    </div>
  );
};

export default MainLayout;
