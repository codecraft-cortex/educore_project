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
  Bell,
  Search,
  Calendar as CalendarIcon,
  Briefcase,
  Package,
  Building2,
  ShieldCheck,
  ChevronRight,
} from 'lucide-react';
import logo from '../assets/logo.png';
import LanguageSelector from '../components/LanguageSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import './MainLayout.css';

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

const NavItem = ({ item, isActive, onClick }) => {
  const Icon = item.icon;
  return (
    <Link
      to={item.path}
      onClick={onClick}
      className={`ml-nav-item ${isActive ? 'active' : ''}`}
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
  const { user, logout, affiliations, activeSchool, activeRole, effectiveRole, switchSchool } = useAuth();
  const isPlatformAdmin =
    Boolean(user?.is_platform_admin) ||
    Boolean(user?.is_superuser) ||
    user?.role === 'super_admin';
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [switching, setSwitching] = useState(false);
  const location = useLocation();

  const navItems = [
    { name: t('nav.dashboard'), path: '/dashboard', icon: LayoutDashboard, roles: null },
    { name: t('nav.students'), path: '/students', icon: Users, roles: ['admin', 'accountant', 'teacher', 'super_admin'] },
    { name: t('nav.classes'), path: '/classes', icon: Building2, roles: ['admin', 'teacher', 'super_admin'] },
    { name: t('nav.academics'), path: '/academics', icon: GraduationCap, roles: ['admin', 'teacher', 'super_admin'] },
    { name: t('nav.exams'), path: '/exams', icon: CalendarIcon, roles: ['admin', 'teacher', 'super_admin'] },
    { name: t('nav.finances'), path: '/finances', icon: CreditCard, roles: ['admin', 'accountant', 'super_admin'] },
    { name: t('nav.hr'), path: '/hr', icon: Briefcase, roles: ['admin', 'super_admin'] },
    { name: t('nav.stock'), path: '/stock', icon: Package, roles: ['admin', 'accountant', 'super_admin'] },
  ];

  const settingsItems = [
    { name: t('nav.settingsGeneral'), path: '/settings', icon: Settings, roles: ['admin', 'super_admin'] },
    { name: t('nav.settingsAdvanced'), path: '/settings/advanced', icon: ShieldCheck, roles: ['admin', 'super_admin'] },
  ];

  if (isPlatformAdmin) {
    settingsItems.push({
      name: t('nav.saDashboard', { defaultValue: 'Console superadmin' }),
      path: '/superadmin',
      icon: ShieldCheck,
    });
  }

  const canSee = (item) =>
    !item.roles ||
    (effectiveRole && item.roles.includes(effectiveRole)) ||
    (isPlatformAdmin && item.roles?.includes('super_admin'));
  const visibleNav = navItems.filter(canSee);
  const visibleSettings = settingsItems.filter(canSee);

  const handleSwitchSchool = async (e) => {
    const schoolId = Number(e.target.value);
    if (!schoolId || schoolId === activeSchool?.id) return;
    setSwitching(true);
    try {
      await switchSchool(schoolId);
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

  const ROLE_LABELS = {
    admin: t('roles.admin'),
    accountant: t('roles.accountant'),
    teacher: t('roles.teacher'),
    readonly: t('roles.readonly'),
    super_admin: t('nav.saBadge'),
  };
  const roleLabel = ROLE_LABELS[effectiveRole] || ROLE_LABELS[activeRole] || effectiveRole || '—';

  const firstName = user?.first_name || user?.name?.split(' ')[0] || user?.username || t('nav.userFallback');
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
          <img src={logo} alt="EduCore" className="ml-logo-img" />
          <span className="ml-logo-badge">PRO</span>
        </div>

        <nav className="ml-nav" aria-label={t('nav.main')}>
          <div className="ml-nav-section">
            {visibleNav.map((item) => (
              <NavItem
                key={item.path}
                item={item}
                isActive={location.pathname.startsWith(item.path)}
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
                    isActive={location.pathname === item.path}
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
          <button onClick={logout} className="ml-logout-btn" aria-label={t('common.logout')}>
            <LogOut size={16} aria-hidden="true" />
            <span>{t('common.logout')}</span>
          </button>
        </div>
      </motion.aside>

      <div className="ml-content-area">
        <header className={`ml-header glass-header ${scrolled ? 'scrolled' : ''}`}>
          <div className="ml-header-left">
            <MorphMenu
              isOpen={isSidebarOpen}
              onClick={() => setIsSidebarOpen((v) => !v)}
              openLabel={t('nav.openMenu')}
              closeLabel={t('nav.closeMenu')}
            />
            <div className="ml-search-wrap">
              <Search size={15} className="ml-search-icon" aria-hidden="true" />
              <input
                type="search"
                className="ml-search-input"
                placeholder={t('common.search')}
                aria-label={t('common.searchAction')}
              />
            </div>
          </div>

          <div className="ml-header-right">
            <LanguageSelector
              compact
              className="ml-lang"
              value={languageCode}
              onChange={setLanguage}
              label={t('common.language')}
            />
            {affiliations?.length > 0 && (
              <label className="ml-school-switch" style={{ display: 'flex', alignItems: 'center', gap: 8, marginRight: 8 }}>
                <Building2 size={16} aria-hidden="true" />
                <select
                  aria-label={t('nav.switchSchool')}
                  value={activeSchool?.id || ''}
                  onChange={handleSwitchSchool}
                  disabled={switching || affiliations.length < 2}
                  style={{
                    maxWidth: 180,
                    borderRadius: 8,
                    padding: '4px 8px',
                    background: 'transparent',
                    border: '1px solid rgba(0,0,0,0.12)',
                  }}
                >
                  {affiliations.map((a) => (
                    <option key={a.school_id} value={a.school_id}>
                      {a.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <button className="ml-icon-btn" aria-label={t('common.notifications')}>
              <Bell size={18} aria-hidden="true" />
              <span className="ml-notif-dot" aria-hidden="true" />
            </button>
            <div className="ml-header-user">
              <div className="ml-header-avatar">{initials}</div>
              <div className="ml-header-user-info">
                <p className="ml-header-name">{firstName}</p>
                <p className="ml-header-role">{roleLabel}</p>
              </div>
            </div>
          </div>
        </header>

        <main id="ml-main-content" className="ml-main">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.25, ease: [0.23, 1, 0.32, 1] }}
              style={{ height: '100%' }}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
};

export default MainLayout;
