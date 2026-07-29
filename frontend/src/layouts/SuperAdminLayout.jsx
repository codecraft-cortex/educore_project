import React, { useState } from 'react';
import { Link, useLocation, Outlet } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, Building2, Users, CreditCard, BarChart3,
  Settings, Bell, Search, LogOut, ChevronRight,
  Ticket, Database, Activity, Menu, Zap
} from 'lucide-react';
import logo from '../assets/EduCore_Logo.png';
import './SuperAdminLayout.css';

const navGroups = [
  {
    label: 'Gestion globale',
    items: [
      { name: 'Tableau de bord', path: '/superadmin',              icon: LayoutDashboard, exact: true },
      { name: 'Établissements',  path: '/superadmin/schools',      icon: Building2 },
      { name: 'Abonnements',     path: '/superadmin/subscriptions',icon: CreditCard },
      { name: 'Utilisateurs',    path: '/superadmin/users',        icon: Users },
    ]
  },
  {
    label: 'Finances & Paiements',
    items: [
      { name: 'Transactions', path: '/superadmin/transactions', icon: CreditCard },
      { name: 'Revenus',      path: '/superadmin/revenues',    icon: BarChart3 },
    ]
  },
  {
    label: 'Système',
    items: [
      { name: 'Rapports globaux', path: '/superadmin/reports',   icon: Activity },
      { name: 'Sauvegardes',      path: '/superadmin/backups',   icon: Database },
      { name: 'Tickets support',  path: '/superadmin/tickets',   icon: Ticket },
      { name: 'Paramètres',       path: '/superadmin/settings',  icon: Settings },
    ]
  }
];

const SuperAdminLayout = () => {
  const location = useLocation();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  const isActive = (path, exact = false) =>
    exact ? location.pathname === path : location.pathname.startsWith(path);

  return (
    <div className="sa-root">
      {/* ── Background ── */}
      <div className="sa-bg-orb sa-bg-orb-1" aria-hidden="true" />
      <div className="sa-bg-orb sa-bg-orb-2" aria-hidden="true" />

      {/* ── Mobile overlay ── */}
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

      {/* ── Sidebar ── */}
      <motion.aside
        className="sa-sidebar glass-sidebar"
        initial={false}
        animate={{ x: isSidebarOpen || window.innerWidth >= 1024 ? 0 : -280 }}
        transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
      >
        {/* Logo + badge */}
        <div className="sa-logo-bar">
          <div className="sa-logo-wrap">
            <img src={logo} alt="EduCore" className="sa-logo" />
          </div>
          <div className="sa-admin-badge">
            <Zap size={10} aria-hidden="true" />
            Super Admin
          </div>
        </div>

        {/* Nav groups */}
        <nav className="sa-nav" aria-label="Navigation super admin">
          {navGroups.map((group) => (
            <div key={group.label} className="sa-nav-group">
              <p className="label-caps sa-group-label">{group.label}</p>
              {group.items.map((item) => {
                const Icon = item.icon;
                const active = isActive(item.path, item.exact);
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    onClick={() => setIsSidebarOpen(false)}
                    className={`sa-nav-item ${active ? 'active' : ''}`}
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
                    {active && <ChevronRight className="sa-nav-chevron" size={13} aria-hidden="true" />}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        {/* Footer */}
        <div className="sa-sidebar-footer">
          <div className="sa-user-row">
            <div className="sa-avatar">SA</div>
            <div className="sa-user-info">
              <p className="sa-user-name">Super Admin</p>
              <p className="sa-user-status">
                <span className="sa-online-dot" aria-hidden="true" />
                En ligne
              </p>
            </div>
          </div>
          <Link to="/dashboard" className="sa-back-btn" title="Retour au dashboard école">
            <LogOut size={15} aria-hidden="true" />
            <span>Quitter</span>
          </Link>
        </div>
      </motion.aside>

      {/* ── Content ── */}
      <div className="sa-content-area">
        {/* Header */}
        <header className="sa-header glass-header">
          <div className="sa-header-left">
            <button
              className="sa-menu-btn"
              onClick={() => setIsSidebarOpen(v => !v)}
              aria-label="Toggle menu"
            >
              <Menu size={18} aria-hidden="true" />
            </button>
            <div className="sa-search-wrap">
              <Search size={14} className="sa-search-icon" aria-hidden="true" />
              <input
                type="search"
                className="sa-search-input"
                placeholder="Rechercher un établissement, utilisateur..."
                aria-label="Rechercher"
              />
              <kbd className="sa-kbd">Ctrl+K</kbd>
            </div>
          </div>

          <div className="sa-header-right">
            <button className="sa-icon-btn" aria-label="Notifications">
              <Bell size={17} aria-hidden="true" />
              <span className="sa-notif-dot" aria-hidden="true" />
            </button>
            <div className="sa-header-user">
              <div className="sa-header-avatar">SA</div>
              <div className="sa-header-user-info">
                <p className="sa-header-name">Super Admin</p>
                <p className="sa-header-role">Administrateur</p>
              </div>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="sa-main">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.22, ease: [0.23, 1, 0.32, 1] }}
              className="sa-main-motion"
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
};

export default SuperAdminLayout;
