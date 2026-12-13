import React, { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Bell, AlertTriangle, Info, AlertCircle, CheckCheck,
  BookOpenCheck, ClipboardCheck, CreditCard, FileText,
  RotateCcw,
} from 'lucide-react';
import {
  subscribeAlertes, refreshAlertes, markNotificationReadLocally,
  markNotificationUnreadLocally, markAllNotificationsReadLocally,
} from '../services/alertesStore';
import { markNotificationRead, markAllNotificationsRead } from '../services/dashboardService';
import { Skeleton } from './Loading';
import { translateAlert } from '../utils/alertDisplay';
import './HeaderInbox.css';

const ALERT_ICON = {
  danger: AlertCircle,
  warning: AlertTriangle,
  info: Info,
};

const ACTIVITY_ICON = {
  ACTIVITY_NOTES: BookOpenCheck,
  ACTIVITY_ATTENDANCE: ClipboardCheck,
  ACTIVITY_PAYMENT: CreditCard,
  ACTIVITY_BULLETINS: FileText,
};

/** code → lien de l'action concernée (clic = aller à l'action). */
const ALERT_HREF = {
  SUBSCRIPTION_EXPIRED: '/settings?tab=subscription',
  SUBSCRIPTION_GRACE: '/settings?tab=subscription',
  SUBSCRIPTION_EXPIRING: '/settings?tab=subscription',
  RENEWAL_REMINDER: '/settings?tab=subscription',
  UNPAID_STUDENTS: '/finances',
  ACTIVITY_NOTES: '/academics/grades',
  ACTIVITY_ATTENDANCE: '/academics/attendance',
  ACTIVITY_PAYMENT: '/finances',
  ACTIVITY_BULLETINS: '/academics/reports',
  // Notification composée par l'école → espace de gestion des notifications
  SCHOOL_NOTICE: '/settings/advanced',
};

const PANEL_WIDTH = 360;
const PANEL_GAP = 8;
const VIEWPORT_PAD = 12;

function useClickOutside(btnRef, panelRef, open, onClose) {
  useEffect(() => {
    if (!open) return undefined;
    const onPointer = (e) => {
      const t = e.target;
      if (btnRef.current?.contains(t) || panelRef.current?.contains(t)) return;
      onClose();
    };
    const onKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('mousedown', onPointer);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onPointer);
      document.removeEventListener('keydown', onKey);
    };
  }, [open, onClose, btnRef, panelRef]);
}

export function NotificationBell({
  buttonClassName = 'ml-icon-btn',
  iconSize = 18,
}) {
  const { t } = useTranslation();
  const panelId = useId();
  const btnRef = useRef(null);
  const panelRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [snap, setSnap] = useState({ alertes: [], notifications: [], loaded: false });
  const [coords, setCoords] = useState({ top: 0, left: 0, width: PANEL_WIDTH });
  const close = useCallback(() => setOpen(false), []);

  // Un seul flux de données partagé (dashboard + cloche) — pas de doublon
  useEffect(() => subscribeAlertes(setSnap), []);

  useClickOutside(btnRef, panelRef, open, close);

  // Le panneau se FERME au scroll : pas de panneau flottant qui se
  // superpose à la barre pendant le défilement.
  useEffect(() => {
    if (!open) return undefined;
    const onScroll = (e) => {
      if (panelRef.current?.contains(e.target)) return;
      close();
    };
    window.addEventListener('scroll', onScroll, true);
    return () => window.removeEventListener('scroll', onScroll, true);
  }, [open, close]);

  const { alertes, notifications, loaded } = snap;

  // Alerts calculées (abonnement, créances, activité) : pas d'état lu/non-lu
  const systemAlerts = alertes;
  // Notifications persistées : lues + non lues (tri : non lues d'abord)
  const sortedNotifs = React.useMemo(() => {
    const list = [...notifications];
    list.sort((a, b) => {
      if (!!a.is_read !== !!b.is_read) return a.is_read ? 1 : -1;
      return (b.created_at || '').localeCompare(a.created_at || '');
    });
    return list.slice(0, 20);
  }, [notifications]);

  // Badge = non-lues sur TOUTE la liste (pas seulement les 20 affichées)
  const unread = notifications.filter((n) => !n.is_read).length;

  const updatePosition = useCallback(() => {
    const el = btnRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const width = Math.min(PANEL_WIDTH, window.innerWidth - VIEWPORT_PAD * 2);
    const left = Math.min(
      Math.max(VIEWPORT_PAD, rect.right - width),
      window.innerWidth - width - VIEWPORT_PAD,
    );
    setCoords({ top: rect.bottom + PANEL_GAP, left, width });
  }, []);

  useLayoutEffect(() => {
    if (!open) return undefined;
    updatePosition();
    const onResize = () => updatePosition();
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, [open, updatePosition]);

  // Premier chargement immédiat à l'ouverture si le store est vide
  useLayoutEffect(() => {
    if (open && !loaded) void refreshAlertes();
  }, [open, loaded]);

  const handleNavigate = async (n) => {
    markNotificationReadLocally(n.id);
    void markNotificationRead(n.id).catch(() => {
      markNotificationUnreadLocally(n.id);
    });
  };

  const handleMarkUnread = (n) => {
    markNotificationUnreadLocally(n.id);
    void markNotificationRead(n.id, { is_read: false }).catch(() => {
      markNotificationReadLocally(n.id);
    });
  };

  const handleMarkAll = () => {
    if (!unread) return;
    markAllNotificationsReadLocally();
    void markAllNotificationsRead().catch(() => void refreshAlertes());
  };

  const renderItem = (key, { icon, type, title, message, href, onClick, read, unreadAction }) => {
    const Icon = icon || ALERT_ICON[type] || Info;
    const body = (
      <>
        <span className={`hi-icon hi-icon--${type || 'info'}`}>
          <Icon size={14} aria-hidden="true" />
        </span>
        <span className="hi-item-body">
          <span className={`hi-item-title ${read ? 'is-read' : ''}`}>{title}</span>
          <span className={`hi-item-sub ${read ? 'is-read' : ''}`}>{message}</span>
        </span>
        {read ? null : <span className="hi-dot" aria-hidden="true" />}
      </>
    );
    const inner = href ? (
      <Link to={href} className={`hi-item-link ${read ? 'is-read' : ''}`} onClick={onClick}>
        {body}
      </Link>
    ) : onClick ? (
      <button
        type="button"
        className="hi-item-link hi-item-btn"
        onClick={onClick}
      >
        {body}
      </button>
    ) : (
      // Ni lien ni action : simple affichage (pas de faux bouton cliquable)
      <div className={`hi-item-link ${read ? 'is-read' : ''}`}>{body}</div>
    );
    return (
      <li key={key} className="hi-item">
        {inner}
        {unreadAction ? (
          <button
            type="button"
            className="hi-unread-btn"
            aria-label={t('common.markUnread', 'Marquer comme non lu')}
            title={t('common.markUnread', 'Marquer comme non lu')}
            onClick={unreadAction}
          >
            <RotateCcw size={13} aria-hidden="true" />
          </button>
        ) : null}
      </li>
    );
  };

  return (
    <div className="hi-root">
      <button
        ref={btnRef}
        type="button"
        className={buttonClassName}
        aria-label={t('common.notifications')}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((v) => !v)}
      >
        <Bell size={iconSize} aria-hidden="true" />
        {unread > 0 ? (
          <span className="hi-badge" aria-hidden="true">
            {unread > 9 ? '9+' : unread}
          </span>
        ) : null}
      </button>

      {open
        ? createPortal(
          <div
            className="hi-panel"
            id={panelId}
            role="dialog"
            aria-label={t('common.notifications')}
            style={{
              position: 'fixed',
              top: coords.top,
              left: coords.left,
              width: coords.width,
              right: 'auto',
            }}
            ref={panelRef}
          >
            <div className="hi-panel-head">
              <h2 className="hi-panel-title">{t('common.notifications')}</h2>
            </div>
            <div className="hi-panel-body">
              {!loaded ? (
                <div className="hi-list">
                  {[0, 1, 2].map((i) => (
                    <div key={i} className="hi-item" style={{ padding: '6px 10px' }}>
                      <Skeleton h={40} r={10} />
                    </div>
                  ))}
                </div>
              ) : systemAlerts.length === 0 && sortedNotifs.length === 0 ? (
                <p className="hi-empty">{t('common.noNotifications')}</p>
              ) : (
                <ul className="hi-list">
                  {systemAlerts.map((al, i) => {
                    const loc = translateAlert(al, t);
                    return renderItem(
                      `al-${al.id || al.code || i}`,
                      {
                        type: al.type,
                        icon: ACTIVITY_ICON[al.code],
                        title: loc.title,
                        message: loc.message,
                        href: ALERT_HREF[al.code],
                        onClick: close,
                      },
                    );
                  })}
                  {sortedNotifs.map((n) => renderItem(
                    `n-${n.id}`,
                    {
                      type: n.type,
                      title: n.title,
                      message: n.message,
                      href: ALERT_HREF[n.code],
                      // Clic = naviguer vers l'action + marquer lu + fermer
                      onClick: n.is_read
                        ? (ALERT_HREF[n.code] ? close : undefined)
                        : () => { handleNavigate(n); close(); },
                      read: Boolean(n.is_read),
                      unreadAction: n.is_read ? () => handleMarkUnread(n) : undefined,
                    },
                  ))}
                </ul>
              )}
            </div>
            {unread > 0 ? (
              <div className="hi-panel-foot">
                <button type="button" className="hi-mark-all" onClick={handleMarkAll}>
                  <CheckCheck size={14} aria-hidden="true" />
                  {t('common.markAllRead')}
                </button>
              </div>
            ) : null}
          </div>,
          document.body,
        )
        : null}
    </div>
  );
}

/** Export hérité (composant panel complet non utilisé actuellement). */
export default NotificationBell;
