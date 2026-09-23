/**
 * Nettoie les service workers / caches obsolètes (non bloquant).
 * Un SW PWA en CacheFirst peut servir un shell sombre vide en local.
 */
const RELOAD_FLAG = 'educore:sw-reloaded';

export async function clearStaleServiceWorkers({ force = false } = {}) {
  if (typeof window === 'undefined' || !('serviceWorker' in navigator)) {
    return { unregistered: 0, cachesCleared: 0, reloaded: false };
  }

  const isLocal =
    window.location.hostname === 'localhost'
    || window.location.hostname === '127.0.0.1'
    || window.location.hostname === '[::1]';

  if (!force && !isLocal && !import.meta.env.DEV) {
    return { unregistered: 0, cachesCleared: 0, reloaded: false };
  }

  const hadController = Boolean(navigator.serviceWorker.controller);

  let unregistered = 0;
  try {
    const regs = await navigator.serviceWorker.getRegistrations();
    await Promise.all(
      regs.map(async (reg) => {
        const ok = await reg.unregister();
        if (ok) unregistered += 1;
      }),
    );
  } catch {
    /* ignore */
  }

  let cachesCleared = 0;
  if ('caches' in window) {
    try {
      const keys = await caches.keys();
      await Promise.all(
        keys.map(async (key) => {
          const ok = await caches.delete(key);
          if (ok) cachesCleared += 1;
        }),
      );
    } catch {
      /* ignore */
    }
  }

  // Un seul reload si un SW contrôlait encore la page (évite boucle)
  let reloaded = false;
  if (hadController && (isLocal || import.meta.env.DEV)) {
    try {
      if (!sessionStorage.getItem(RELOAD_FLAG)) {
        sessionStorage.setItem(RELOAD_FLAG, '1');
        reloaded = true;
        window.location.reload();
      }
    } catch {
      /* ignore */
    }
  }

  return { unregistered, cachesCleared, reloaded };
}
