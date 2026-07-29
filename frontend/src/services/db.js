import Dexie from 'dexie';

export const db = new Dexie('EduCoreOfflineDB');

db.version(1).stores({
  students: 'id, matricule, name, class, status',
  payments: 'id, studentId, amount, date, status',
  syncQueue: '++id, action, payload, timestamp, status' // status: 'pending', 'failed'
});

export const addOfflineAction = async (action, payload) => {
  await db.syncQueue.add({
    action,
    payload,
    timestamp: new Date().toISOString(),
    status: 'pending'
  });
};

export const getPendingActions = async () => {
  return await db.syncQueue.where('status').equals('pending').toArray();
};

export const markActionSynced = async (id) => {
  await db.syncQueue.delete(id);
};
