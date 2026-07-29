import React, { useState, useEffect, useRef } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard,
  Users,
  GraduationCap,
  CreditCard,
  Settings,
  LogOut,
  Menu,
  Bell,
  Search,
  Calendar as CalendarIcon,
  Briefcase,
  Package,
  Building2,
  ShieldCheck,
  BookOpen,
  MessageSquare as MessageSquareIcon,
  X,
  ChevronRight,
} from 'lucide-react';
import logo from '../assets/logo.png';
import './MainLayout.css';

// ── Morphing menu icon ──────────────────────────────────────────────────────
const MorphMenu = ({ isOpen, onClick }) => (
  <button
    onClick={onClick}
    className="ml-menu-btn"
    aria-label={isOpen ? 'Fermer le menu' : 'Ouvrir le menu'}
  >
    <svg width="18" height="18" viewBox="0 0 14 14" fill="none" aria-hidden="true">
      {/* Line 1 */}
      <motion.line
        x1="2" y1="3.5" x2="12" y2="3.5"
        stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"
        animate={isOpen
          ? { x1: 2, y1: 7, x2: 12, y2: 7, rotate: 45, originX: '50%', originY: '50%' }
          : { x1: 2, y1: 3.5, x2: 12, y2: 3.5 }
        }
        transition={{ duration: 0.25, ease: [0.23, 1, 0.32, 1] }}
      />
      {/* Line 2 */}
      <motion.line
        x1="2" y1="7" x2="12" y2="7"
        stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"
        animate={{ opacity: isOpen ? 0 : 1, scaleX: isOpen ? 0 : 1 }}
        transition={{ duration: 0.2 }}
      />
      {/* Line 3 */}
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

// ── NavItem ─────────────────────────────────────────────────────────────────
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

// ── Main Layout ──────────────────────────────────────────────────────────────
const MainLayout = () => {
  const { user, logout } = useAuth();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();

  const navItems = [
    { name: 'Dashboard',  path: '/dashboard',  icon: LayoutDashboard },
    { name: 'Élèves',     path: '/students',   icon: Users },
    { name: 'Classes',    path: '/classes',    icon: Building2 },
    { name: 'Pédagogie',  path: '/academics',  icon: GraduationCap },
    { name: 'Examens',    path: '/exams',      icon: CalendarIcon },
    { name: 'Finances',   path: '/finances',   icon: CreditCard },
    { name: 'RH',         path: '/hr',         icon: Briefcase },
    { name: 'Stocks',     path: '/stock',      icon: Package },
    { name: 'Messages',   path: '/messages',   icon: MessageSquareIcon },
  ];

  const settingsItems = [
    { name: 'Paramètres généraux', path: '/settings',          icon: Settings },
    { name: 'Utilisateurs & Rôles', path: '/settings/users',   icon: Users },
    { name: 'Paramètres école',     path: '/settings/school',  icon: Building2 },
    { name: 'Paramètres avancés',   path: '/settings/advanced',icon: ShieldCheck },
  ];

  // Scroll detection for header glass effect
  useEffect(() => {
    const main = document.getElementById('ml-main-content');
    if (!main) return;
    const onScroll = () => setScrolled(main.scrollTop > 10);
    main.addEventListener('scroll', onScroll, { passive: true });
    return () => main.removeEventListener('scroll', onScroll);
  }, []);

  // Close sidebar on route change
  useEffect(() => {
    setIsSidebarOpen(false);
  }, [location.pathname]);

  const firstName = user?.first_name || user?.name?.split(' ')[0] || 'Admin';
  const initials  = (user?.name || 'U').split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);

  return (
    <div className="ml-root">
      {/* ── Background orbs ── */}
      <div className="ml-bg-orb ml-bg-orb-1" aria-hidden="true" />
      <div className="ml-bg-orb ml-bg-orb-2" aria-hidden="true" />

      {/* ── Mobile Overlay ── */}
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

      {/* ── Sidebar ── */}
      <motion.aside
        className="ml-sidebar glass-sidebar"
        initial={false}
        animate={{ x: isSidebarOpen || window.innerWidth >= 1024 ? 0 : -280 }}
        transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
      >
        {/* Logo */}
        <div className="ml-sidebar-logo">
          <img src={logo} alt="EduCore" className="ml-logo-img" />
          <span className="ml-logo-badge">PRO</span>
        </div>

        {/* Nav */}
        <nav className="ml-nav" aria-label="Navigation principale">
          <div className="ml-nav-section">
            {navItems.map((item) => (
              <NavItem
                key={item.path}
                item={item}
                isActive={location.pathname.startsWith(item.path)}
                onClick={() => setIsSidebarOpen(false)}
              />
            ))}
          </div>

          <div className="ml-nav-divider" />

          <div className="ml-nav-section">
            <p className="label-caps ml-section-label">Paramètres</p>
            {settingsItems.map((item) => (
              <NavItem
                key={item.path}
                item={item}
                isActive={location.pathname === item.path}
                onClick={() => setIsSidebarOpen(false)}
              />
            ))}
          </div>
        </nav>

        {/* User footer */}
        <div className="ml-sidebar-footer">
          <div className="ml-user-card">
            <div className="ml-user-avatar">
              {initials}
              <span className="ml-user-status" aria-label="En ligne" />
            </div>
            <div className="ml-user-info">
              <p className="ml-user-name">{firstName}</p>
              <p className="ml-user-role">{user?.role || 'Administrateur'}</p>
            </div>
          </div>
          <button onClick={logout} className="ml-logout-btn" aria-label="Se déconnecter">
            <LogOut size={16} aria-hidden="true" />
            <span>Déconnexion</span>
          </button>
        </div>
      </motion.aside>

      {/* ── Main area ── */}
      <div className="ml-content-area">
        {/* Header */}
        <header className={`ml-header glass-header ${scrolled ? 'scrolled' : ''}`}>
          <div className="ml-header-left">
            <MorphMenu isOpen={isSidebarOpen} onClick={() => setIsSidebarOpen(v => !v)} />
            <div className="ml-search-wrap">
              <Search size={15} className="ml-search-icon" aria-hidden="true" />
              <input
                type="search"
                className="ml-search-input"
                placeholder="Rechercher..."
                aria-label="Rechercher"
              />
            </div>
          </div>

          <div className="ml-header-right">
            <button className="ml-icon-btn" aria-label="Notifications">
              <Bell size={18} aria-hidden="true" />
              <span className="ml-notif-dot" aria-hidden="true" />
            </button>
            <div className="ml-header-user">
              <div className="ml-header-avatar">{initials}</div>
              <div className="ml-header-user-info">
                <p className="ml-header-name">{firstName}</p>
                <p className="ml-header-role capitalize">{user?.role || 'Admin'}</p>
              </div>
            </div>
          </div>
        </header>

        {/* Page content */}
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
