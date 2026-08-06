/** Détection PWA installée (standalone / iOS home screen). */
export function isPwaInstalled() {
  if (typeof window === 'undefined') return false;
  const standaloneMq = window.matchMedia?.('(display-mode: standalone)')?.matches;
  const fullscreenMq = window.matchMedia?.('(display-mode: fullscreen)')?.matches;
  const iosStandalone = window.navigator.standalone === true;
  return Boolean(standaloneMq || fullscreenMq || iosStandalone);
}

export function isOffline() {
  if (typeof navigator === 'undefined') return false;
  return navigator.onLine === false;
}
