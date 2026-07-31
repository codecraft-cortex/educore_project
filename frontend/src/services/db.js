import Dexie from 'dexie';
import { createTransaction } from './financeService';

export const db = new Dexie('EduCoreOfflineDB');

db.version(1).stores({
  students: 'id, matricule, name, class, status',
  payments: 'id, studentId, amount, date, status',
  syncQueue: '++id, action, payload, timestamp, status',
});

export const addOfflineAction = async (action, payload) => {
  return db.syncQueue.add({
    action,
    payload,
    timestamp: new Date().toISOString(),
    status: 'pending',
    attempts: 0,
    lastError: null,
  });
};

export const getPendingActions = async () => {
  return db.syncQueue.where('status').equals('pending').toArray();
};

export const markActionSynced = async (id) => {
  await db.syncQueue.delete(id);
};

export const markActionFailed = async (id, errorMessage) => {
  const item = await db.syncQueue.get(id);
  await db.syncQueue.update(id, {
    status: 'pending',
    attempts: (item?.attempts || 0) + 1,
    lastError: errorMessage,
  });
};

/**
 * Flush pending offline actions to the API.
 * Returns { synced, failed }.
 */
export const flushSyncQueue = async () => {
  const pending = await getPendingActions();
  let synced = 0;
  let failed = 0;

  for (const item of pending) {
    try {
      if (item.action === 'CREATE_PAYMENT') {
        await createTransaction(item.payload);
        await markActionSynced(item.id);
        synced += 1;
      } else {
        // Unknown action types are dropped so the UI cannot claim success forever.
        await markActionSynced(item.id);
        synced += 1;
      }
    } catch (err) {
      const status = err.response?.status;
      // Already created offline (dedup) — treat as synced
      if (status === 409) {
        await markActionSynced(item.id);
        synced += 1;
        continue;
      }
      const message =
        err.response?.data?.detail ||
        err.response?.data?.error ||
        err.message ||
        'Erreur de synchronisation';
      await markActionFailed(item.id, String(message));
      failed += 1;
    }
  }

  return { synced, failed, remaining: (await getPendingActions()).length };
};
