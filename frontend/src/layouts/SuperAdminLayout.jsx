import React, { useState } from 'react';
import { Link, useLocation, Outlet } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, Building2, Users, CreditCard, BarChart3,
  Settings, Bell, Search, LogOut, ChevronRight,
  Ticket, Database, Activity, Menu, Zap,
} from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from '../components/LanguageSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { useAuth } from '../context/AuthContext';
import './SuperAdminLayout.css';

const SuperAdminLayout = () => {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const { user } = useAuth();
  const location = useLocation();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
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
        { name: t('nav.saDashboard'), path: '/superadmin', icon: LayoutDashboard, exact: true },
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
      ],
    },
    {
      label: t('nav.saGroupSystem'),
      items: [
        { name: t('nav.saReports'), path: '/superadmin/reports', icon: Activity },
        { name: t('nav.saBackups'), path: '/superadmin/backups', icon: Database },
        { name: t('nav.saTickets'), path: '/superadmin/tickets', icon: Ticket },
        { name: t('nav.saSettings'), path: '/superadmin/settings', icon: Settings },
      ],
    },
  ];

  const isActive = (path, exact = false) =>
    exact ? location.pathname === path : location.pathname.startsWith(path);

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
        className="sa-sidebar glass-sidebar"
        initial={false}
        animate={{ x: isSidebarOpen || window.innerWidth >= 1024 ? 0 : -280 }}
        transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
      >
        <div className="sa-logo-bar">
          <div className="sa-logo-wrap">
            <img src={logo} alt="EduCore" className="sa-logo" />
          </div>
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
          <Link
            to="/dashboard"
            className="sa-back-btn"
            title={t('nav.saBackSchool')}
          >
            <LogOut size={15} aria-hidden="true" />
            <span>{t('nav.saQuit')}</span>
          </Link>
        </div>
      </motion.aside>

      <div className="sa-content-area">
        <header className="sa-header glass-header">
          <div className="sa-header-left">
            <button
              className="sa-menu-btn"
              onClick={() => setIsSidebarOpen((v) => !v)}
              aria-label={t('nav.openMenu')}
            >
              <Menu size={18} aria-hidden="true" />
            </button>
            <div className="sa-search-wrap">
              <Search size={14} className="sa-search-icon" aria-hidden="true" />
              <input
                type="search"
                className="sa-search-input"
                placeholder={t('nav.saSearchPlaceholder')}
                aria-label={t('common.searchAction')}
              />
              <kbd className="sa-kbd">Ctrl+K</kbd>
            </div>
          </div>

          <div className="sa-header-right">
            <LanguageSelector
              compact
              value={languageCode}
              onChange={setLanguage}
              label={t('common.language')}
            />
            <button className="sa-icon-btn" aria-label={t('common.notifications')}>
              <Bell size={17} aria-hidden="true" />
              <span className="sa-notif-dot" aria-hidden="true" />
            </button>
            <div className="sa-header-user">
              <div className="sa-header-avatar">{initials}</div>
              <div className="sa-header-user-info">
                <p className="sa-header-name">{displayName}</p>
                <p className="sa-header-role">{t('nav.saBadge')}</p>
              </div>
            </div>
          </div>
        </header>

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
