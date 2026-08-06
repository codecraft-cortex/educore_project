import React, { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Bell, AlertTriangle, Info, AlertCircle, CheckCheck } from 'lucide-react';
import { fetchAlertes, markAllNotificationsRead, markNotificationRead } from '../services/dashboardService';
import './HeaderInbox.css';

const ALERT_ICON = {
  danger: AlertCircle,
  warning: AlertTriangle,
  info: Info,
};

const ALERT_HREF = {
  SUBSCRIPTION_EXPIRED: '/settings?tab=subscription',
  SUBSCRIPTION_GRACE: '/settings?tab=subscription',
  SUBSCRIPTION_EXPIRING: '/settings?tab=subscription',
  RENEWAL_REMINDER: '/settings?tab=subscription',
  UNPAID_STUDENTS: '/finances',
};

function useClickOutside(ref, open, onClose) {
  useEffect(() => {
    if (!open) return undefined;
    const onPointer = (e) => {
      if (ref.current && !ref.current.contains(e.target)) onClose();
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
  }, [open, onClose, ref]);
}

function InboxPanel({ id, title, children, footer }) {
  return (
    <div className="hi-panel" id={id} role="dialog" aria-label={title}>
      <div className="hi-panel-head">
        <h2 className="hi-panel-title">{title}</h2>
      </div>
      <div className="hi-panel-body">{children}</div>
      {footer ? <div className="hi-panel-foot">{footer}</div> : null}
    </div>
  );
}

export function NotificationBell({
  buttonClassName = 'ml-icon-btn',
  items: itemsProp,
  autoFetch = true,
  iconSize = 18,
  onItemsChange,
}) {
  const { t } = useTranslation();
  const panelId = useId();
  const rootRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [fetched, setFetched] = useState([]);
  const close = useCallback(() => setOpen(false), []);
  useClickOutside(rootRef, open, close);

  const controlled = itemsProp !== undefined;
  const items = controlled ? (itemsProp || []) : fetched;

  const updateItems = useCallback((next) => {
    if (controlled) {
      onItemsChange?.(next);
    } else {
      setFetched(next);
    }
  }, [controlled, onItemsChange]);

  useEffect(() => {
    if (!autoFetch || controlled) return undefined;
    let cancelled = false;
    const load = () => {
      setLoading(true);
      fetchAlertes()
        .then((data) => {
          if (!cancelled) setFetched(data?.alertes || []);
        })
        .catch(() => {
          if (!cancelled) setFetched([]);
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    };
    load();
    return () => { cancelled = true; };
  }, [autoFetch, controlled]);

  const handleMarkOne = async (al) => {
    if (al.source !== 'notification' || !al.id) return;
    try {
      await markNotificationRead(al.id);
      updateItems(items.filter((x) => x.id !== al.id));
    } catch {
      /* ignore */
    }
  };

  const handleMarkAll = async () => {
    const notifItems = items.filter((al) => al.source === 'notification' && al.id);
    if (!notifItems.length) return;
    try {
      await markAllNotificationsRead();
      const notifIds = new Set(notifItems.map((al) => al.id));
      updateItems(items.filter((al) => !notifIds.has(al.id)));
    } catch {
      /* ignore */
    }
  };

  const hasNotifItems = items.some((al) => al.source === 'notification' && al.id);
  const count = items.length;

  return (
    <div className="hi-root" ref={rootRef}>
      <button
        type="button"
        className={buttonClassName}
        aria-label={t('common.notifications')}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((v) => !v)}
      >
        <Bell size={iconSize} aria-hidden="true" />
        {count > 0 ? (
          <span className="hi-badge" aria-hidden="true">
            {count > 9 ? '9+' : count}
          </span>
        ) : null}
      </button>

      {open ? (
        <InboxPanel
          id={panelId}
          title={t('common.notifications')}
          footer={hasNotifItems ? (
            <button
              type="button"
              className="hi-mark-all"
              onClick={handleMarkAll}
            >
              <CheckCheck size={14} aria-hidden="true" />
              {t('common.markAllRead')}
            </button>
          ) : null}
        >
          {loading ? (
            <p className="hi-empty">{t('common.loading')}</p>
          ) : items.length === 0 ? (
            <p className="hi-empty">{t('common.noNotifications')}</p>
          ) : (
            <ul className="hi-list">
              {items.map((al, i) => {
                const Icon = ALERT_ICON[al.type] || Info;
                const href = ALERT_HREF[al.code];
                const isNotif = al.source === 'notification' && al.id;
                const content = (
                  <>
                    <span className={`hi-icon hi-icon--${al.type || 'info'}`}>
                      <Icon size={14} aria-hidden="true" />
                    </span>
                    <span className="hi-item-body">
                      <span className="hi-item-title">{al.title}</span>
                      <span className="hi-item-sub">{al.message}</span>
                    </span>
                  </>
                );
                return (
                  <li key={al.id || al.code || i} className="hi-item">
                    {href ? (
                      <Link
                        to={href}
                        className="hi-item-link"
                        onClick={() => {
                          if (isNotif) void handleMarkOne(al);
                          close();
                        }}
                      >
                        {content}
                      </Link>
                    ) : (
                      <button
                        type="button"
                        className="hi-item-link hi-item-btn"
                        onClick={() => {
                          if (isNotif) void handleMarkOne(al);
                        }}
                      >
                        {content}
                      </button>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </InboxPanel>
      ) : null}
    </div>
  );
}
