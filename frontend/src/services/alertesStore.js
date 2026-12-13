/**
 * Store partagé des alertes + notifications (HeaderInbox, Dashboard).
 *
 * UNE seule boucle de rafraîchissement pour toute l'app : évite les
 * double-fetch concurrents (dashboard + cloche) et réduit la charge
 * réseau/CPU. Les abonnés reçoivent un snapshot { alertes, notifications }.
 * Polling 45 s uniquement quand l'onglet est visible.
 */
import { fetchAlertes, fetchNotifications } from './dashboardService';

const POLL_MS = 45000;

let alertes = [];
let notifications = [];
let loaded = false;
let pending = null;
let timer = null;
const listeners = new Set();

function snapshot() {
  return { alertes, notifications, loaded };
}

function emit() {
  const snap = snapshot();
  listeners.forEach((cb) => {
    try { cb(snap); } catch { /* listener isolé */ }
  });
}

function isPageVisible() {
  return typeof document === 'undefined' || document.visibilityState === 'visible';
}

/** Un fetch partagé (les appels concurrents réutilisent la même promesse). */
export function refreshAlertes() {
  if (pending || !isPageVisible()) return pending || Promise.resolve();
  pending = Promise.allSettled([fetchAlertes(), fetchNotifications()])
    .then(([al, ns]) => {
      if (al.status === 'fulfilled') alertes = al.value?.alertes || [];
      if (ns.status === 'fulfilled') {
        notifications = Array.isArray(ns.value) ? ns.value : [];
      }
      loaded = true;
      emit();
    })
    .catch(() => { /* réseau indisponible : on garde l'état courant */ })
    .finally(() => { pending = null; });
  return pending;
}

function onVisible() {
  if (isPageVisible()) refreshAlertes();
}

function ensureLoop() {
  if (timer || typeof window === 'undefined') return;
  refreshAlertes();
  timer = setInterval(() => {
    if (isPageVisible()) refreshAlertes();
  }, POLL_MS);
  document.addEventListener('visibilitychange', onVisible);
  window.addEventListener('focus', onVisible);
}

/** Plus aucun abonné → on coupe la boucle (zéro CPU réseau inutile). */
function stopLoopIfIdle() {
  if (listeners.size > 0 || !timer) return;
  clearInterval(timer);
  timer = null;
  if (typeof document !== 'undefined') {
    document.removeEventListener('visibilitychange', onVisible);
    window.removeEventListener('focus', onVisible);
  }
}

/**
 * S'abonne au store. Le callback reçoit immédiatement un snapshot, puis
 * chaque mise à jour. Retourne la fonction de désabonnement.
 */
export function subscribeAlertes(cb) {
  listeners.add(cb);
  ensureLoop();
  cb(snapshot());
  return () => {
    listeners.delete(cb);
    stopLoopIfIdle();
  };
}

/* ── Mutations optimistes (l'API est appelée en parallèle) ────────────── */

function setNotificationRead(id, isRead) {
  notifications = notifications.map((n) => (
    n.id === id ? { ...n, is_read: isRead } : n
  ));
  emit();
}

export function markNotificationReadLocally(id) {
  setNotificationRead(id, true);
}

export function markNotificationUnreadLocally(id) {
  setNotificationRead(id, false);
}

export function markAllNotificationsReadLocally() {
  notifications = notifications.map((n) => ({ ...n, is_read: true }));
  emit();
}

/** Nombre de notifications non lues (badge de la cloche). */
export function unreadCount() {
  return notifications.filter((n) => !n.is_read).length;
}
