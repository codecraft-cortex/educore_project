import React, { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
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

const PANEL_WIDTH = 340;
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

function InboxPanel({ id, title, children, footer, style, panelRef }) {
  return (
    <div
      className="hi-panel"
      id={id}
      role="dialog"
      aria-label={title}
      style={style}
      ref={panelRef}
    >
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
  pollInterval = 35000,
  iconSize = 18,
  onItemsChange,
}) {
  const { t } = useTranslation();
  const panelId = useId();
  const btnRef = useRef(null);
  const panelRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [fetched, setFetched] = useState([]);
  const [coords, setCoords] = useState({ top: 0, left: 0, width: PANEL_WIDTH });
  const close = useCallback(() => setOpen(false), []);
  useClickOutside(btnRef, panelRef, open, close);

  const controlled = itemsProp !== undefined;
  const items = controlled ? (itemsProp || []) : fetched;

  const updateItems = useCallback((next) => {
    if (controlled) {
      onItemsChange?.(next);
    } else {
      setFetched(next);
    }
  }, [controlled, onItemsChange]);

  const updatePosition = useCallback(() => {
    const el = btnRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const width = Math.min(PANEL_WIDTH, window.innerWidth - VIEWPORT_PAD * 2);
    const left = Math.min(
      Math.max(VIEWPORT_PAD, rect.right - width),
      window.innerWidth - width - VIEWPORT_PAD,
    );
    setCoords({
      top: rect.bottom + PANEL_GAP,
      left,
      width,
    });
  }, []);

  useLayoutEffect(() => {
    if (!open) return undefined;
    updatePosition();
    const onScrollOrResize = () => updatePosition();
    window.addEventListener('resize', onScrollOrResize);
    window.addEventListener('scroll', onScrollOrResize, true);
    return () => {
      window.removeEventListener('resize', onScrollOrResize);
      window.removeEventListener('scroll', onScrollOrResize, true);
    };
  }, [open, updatePosition]);

  useEffect(() => {
    if (!autoFetch && !(pollInterval > 0 && onItemsChange)) return undefined;
    let cancelled = false;
    let first = true;
    const load = () => {
      if (first && !controlled) setLoading(true);
      fetchAlertes()
        .then((data) => {
          if (cancelled) return;
          const next = data?.alertes || [];
          if (controlled) {
            onItemsChange?.(next);
          } else {
            setFetched(next);
          }
        })
        .catch(() => {
          if (!cancelled && !controlled) setFetched([]);
        })
        .finally(() => {
          first = false;
          if (!cancelled) setLoading(false);
        });
    };
    load();
    const intervalMs = pollInterval > 0 ? pollInterval : 0;
    let timer = null;
    if (intervalMs > 0) {
      timer = setInterval(() => {
        if (document.visibilityState === 'visible') load();
      }, intervalMs);
    }
    const onVis = () => {
      if (document.visibilityState === 'visible') load();
    };
    document.addEventListener('visibilitychange', onVis);
    window.addEventListener('focus', onVis);
    return () => {
      cancelled = true;
      if (timer) clearInterval(timer);
      document.removeEventListener('visibilitychange', onVis);
      window.removeEventListener('focus', onVis);
    };
  }, [autoFetch, controlled, onItemsChange, pollInterval]);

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
        {count > 0 ? (
          <span className="hi-badge" aria-hidden="true">
            {count > 9 ? '9+' : count}
          </span>
        ) : null}
      </button>

      {open
        ? createPortal(
          <InboxPanel
            id={panelId}
            panelRef={panelRef}
            title={t('common.notifications')}
            style={{
              position: 'fixed',
              top: coords.top,
              left: coords.left,
              width: coords.width,
              right: 'auto',
            }}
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
          </InboxPanel>,
          document.body,
        )
        : null}
    </div>
  );
}
