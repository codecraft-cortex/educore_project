import { flushSyncQueue, getPendingActions, hydrateOfflineCache } from './db';
import { fetchSubscription } from './dashboardService';

export const SUBSCRIPTION_STATUS_EVENT = 'educore:subscription-status';
export const OFFLINE_SYNC_DONE_EVENT = 'educore:offline-sync-done';

/**
 * Push local queue, refresh subscription/license, dispatch UI events.
 */
export const runReconnectSync = async ({ hydrate = true } = {}) => {
  const pendingBefore = (await getPendingActions()).length;
  const flush = await flushSyncQueue();

  let subscriptionPayload = null;
  let subscriptionError = null;
  try {
    subscriptionPayload = await fetchSubscription();
  } catch (err) {
    subscriptionError =
      err.response?.data?.error
      || err.response?.data?.code
      || err.message
      || 'subscription_check_failed';
  }

  const sub = subscriptionPayload?.subscription || subscriptionPayload || null;
  const license = {
    ok: !subscriptionError,
    error: subscriptionError,
    is_active: Boolean(sub?.is_currently_active ?? sub?.is_active),
    is_in_grace: Boolean(sub?.is_in_grace_period ?? sub?.is_in_grace),
    is_expired: Boolean(sub?.is_expired),
    days_remaining: sub?.days_remaining,
    end_date: sub?.end_date,
    raw: sub,
  };

  window.dispatchEvent(
    new CustomEvent(SUBSCRIPTION_STATUS_EVENT, { detail: license }),
  );

  if (hydrate && navigator.onLine && license.ok && !license.is_expired) {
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
