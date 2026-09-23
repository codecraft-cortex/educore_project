import { flushSyncQueue, getPendingActions, hydrateOfflineCache } from './db';
import { fetchSubscription } from './dashboardService';

export const SUBSCRIPTION_STATUS_EVENT = 'educore:subscription-status';
export const OFFLINE_SYNC_DONE_EVENT = 'educore:offline-sync-done';
export const AUTH_SCHOOL_CHANGED_EVENT = 'educore:auth-school-changed';

/** Codes middleware / API qui bloquent vraiment l'accès école */
export const SUBSCRIPTION_BLOCK_CODES = new Set([
  'SUBSCRIPTION_EXPIRED',
  'NO_SUBSCRIPTION',
  'SCHOOL_DEACTIVATED',
]);

function buildLicense(subscriptionPayload, subscriptionError, errorCode) {
  const sub = subscriptionPayload?.subscription || subscriptionPayload || null;
  const isActive = Boolean(sub?.is_currently_active ?? sub?.is_active);
  const isInGrace = Boolean(sub?.is_in_grace_period ?? sub?.is_in_grace);
  const isExpired = Boolean(sub?.is_expired);
  const code = errorCode
    || (isExpired && !isInGrace ? 'SUBSCRIPTION_EXPIRED' : null);

  return {
    ok: !subscriptionError,
    error: subscriptionError,
    code,
    is_active: isActive,
    is_in_grace: isInGrace,
    is_expired: isExpired,
    days_remaining: sub?.days_remaining,
    end_date: sub?.end_date,
    raw: sub,
  };
}

/**
 * True only when the school licence is definitively blocked.
 * Generic fetch failures (403 IsSameSchool, network, etc.) must not look like expiry.
 */
export function isLicenseBlocked(license) {
  if (!license) return false;
  if (license.is_active || license.is_in_grace) return false;
  if (license.is_expired) return true;
  return Boolean(license.code && SUBSCRIPTION_BLOCK_CODES.has(license.code));
}

/**
 * Push local queue, refresh subscription/license, dispatch UI events.
 */
export const runReconnectSync = async ({ hydrate = true } = {}) => {
  const pendingBefore = (await getPendingActions()).length;
  const flush = await flushSyncQueue();

  let subscriptionPayload = null;
  let subscriptionError = null;
  let errorCode = null;
  try {
    subscriptionPayload = await fetchSubscription();
  } catch (err) {
    errorCode = err.response?.data?.code || null;
    subscriptionError =
      err.response?.data?.error
      || err.response?.data?.detail
      || errorCode
      || err.message
      || 'subscription_check_failed';
  }

  const license = buildLicense(subscriptionPayload, subscriptionError, errorCode);

  window.dispatchEvent(
    new CustomEvent(SUBSCRIPTION_STATUS_EVENT, { detail: license }),
  );

  if (hydrate && navigator.onLine && license.ok && !isLicenseBlocked(license)) {
    void hydrateOfflineCache({ force: false });
  }

  const result = {
    ...flush,
    pendingBefore,
    license,
  };

  window.dispatchEvent(
    new CustomEvent(OFFLINE_SYNC_DONE_EVENT, { detail: result }),
  );

  return result;
};
