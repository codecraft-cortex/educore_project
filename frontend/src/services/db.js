import Dexie from 'dexie';
import { createTransaction } from './financeService';
import { saveBulkAttendance } from './academicService';
import { fetchClassesList, fetchStudentsList } from './classesService';
import { fetchFeeTypes } from './financeService';

export const db = new Dexie('EduCoreOfflineDB');

const CACHE_TTL_MS = 30 * 24 * 60 * 60 * 1000; // 30 days
const HYDRATE_THROTTLE_MS = 6 * 60 * 60 * 1000; // 6 hours

db.version(1).stores({
  students: 'id, matricule, name, class, status',
  payments: 'id, studentId, amount, date, status',
  syncQueue: '++id, action, payload, timestamp, status',
});

db.version(2).stores({
  students: 'id, matricule, name, class, status, cachedAt',
  payments: 'id, studentId, amount, date, status',
  feeTypes: 'id, name, active, cachedAt',
  classes: 'id, nom, cachedAt',
  classRosters: 'classeId, cachedAt',
  localReceipts: 'offlineUuid, receiptNumber, createdAt',
  meta: 'key',
  syncQueue: '++id, action, payload, timestamp, status',
});

const nowIso = () => new Date().toISOString();
const isFresh = (cachedAt) => {
  if (!cachedAt) return false;
  return Date.now() - new Date(cachedAt).getTime() < CACHE_TTL_MS;
};

export const addOfflineAction = async (action, payload) => {
  return db.syncQueue.add({
    action,
    payload,
    timestamp: nowIso(),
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

/** Permanently drop an unrecoverable queue item (unknown action, etc.). */
export const rejectAction = async (id, errorMessage) => {
  await db.syncQueue.update(id, {
    status: 'failed',
    lastError: errorMessage,
  });
};

export const saveLocalReceipt = async (receipt) => {
  const createdAt = receipt.createdAt || nowIso();
  const row = { ...receipt, createdAt };
  await db.localReceipts.put(row);
  if (receipt.offlineUuid) {
    await db.payments.put({
      id: receipt.offlineUuid,
      studentId: receipt.studentId ?? null,
      amount: receipt.amount,
      date: createdAt,
      status: 'queued',
      receiptNumber: receipt.receiptNumber,
      studentName: receipt.studentName,
      matricule: receipt.matricule,
      feeType: receipt.feeType,
      paymentMethod: receipt.paymentMethod,
    });
  }
};

export const getLocalReceipt = async (offlineUuid) => {
  if (!offlineUuid) return null;
  return db.localReceipts.get(offlineUuid);
};

/**
 * Un paiement local a été créé côté serveur → on retire le reçu de la
 * file d'attente visuelle (la vraie transaction apparaît dans l'historique).
 */
export const markLocalReceiptSynced = async (offlineUuid) => {
  if (!offlineUuid) return;
  await db.localReceipts.delete(offlineUuid);
  const row = await db.payments.get(offlineUuid);
  if (row) {
    await db.payments.update(offlineUuid, { status: 'synced' });
  }
};

export const listLocalReceipts = async ({ limit = 20 } = {}) => {
  const rows = await db.localReceipts.orderBy('createdAt').reverse().limit(limit).toArray();
  // N'affiche que les paiements encore en attente de synchronisation
  const pending = await getPendingActions();
  const pendingUuids = new Set(
    pending
      .filter((a) => a.action === 'CREATE_PAYMENT')
      .map((a) => a.payload?.offline_uuid)
      .filter(Boolean),
  );
  return rows.filter((r) => pendingUuids.has(r.offlineUuid));
};

function mapStudentRow(s) {
  const nomComplet =
    s.nom_complet
    || `${s.prenom || ''} ${s.nom || ''}`.trim()
    || s.name
    || '';
  return {
    id: s.id,
    matricule: s.matricule || '',
    name: nomComplet,
    nom_complet: nomComplet,
    prenom: s.prenom || '',
    nom: s.nom || '',
    class: s.classe_nom || s.classe?.nom || s.class || '',
    classe_id: s.classe_id || s.classe?.id || s.classe || null,
    classe_nom: s.classe_nom || s.classe?.nom || '',
    status: s.status || (s.is_active === false ? 'inactive' : 'active'),
    cachedAt: nowIso(),
  };
}

export const upsertStudentsCache = async (list) => {
  if (!Array.isArray(list) || list.length === 0) return;
  await db.students.bulkPut(list.map(mapStudentRow));
};

export const searchStudentsOffline = async (query) => {
  const q = String(query || '').trim().toLowerCase();
  if (!q) return [];
  const all = await db.students.toArray();
  return all
    .filter((s) => isFresh(s.cachedAt))
    .filter((s) => {
      const hay = `${s.name || ''} ${s.matricule || ''} ${s.nom || ''} ${s.prenom || ''}`.toLowerCase();
      return hay.includes(q);
    })
    .slice(0, 20)
    .map((s) => ({
      id: s.id,
      nom_complet: s.nom_complet || s.name,
      matricule: s.matricule,
      classe_nom: s.classe_nom || s.class,
      prenom: s.prenom,
      nom: s.nom,
    }));
};

export const getFeeTypesOffline = async () => {
  const rows = await db.feeTypes.toArray();
  return rows.filter((f) => isFresh(f.cachedAt) && f.active !== false);
};

export const getClassesOffline = async () => {
  const rows = await db.classes.toArray();
  return rows
    .filter((c) => isFresh(c.cachedAt))
    .map((c) => ({ id: c.id, nom: c.nom, ...c }));
};

export const getClassRosterOffline = async (classeId) => {
  const id = Number(classeId);
  const roster = await db.classRosters.get(id);
  if (!roster || !isFresh(roster.cachedAt)) return [];
  return (roster.students || []).map((s) => ({
    id: s.id,
    name: s.nom_complet || s.name,
    matricule: s.matricule,
    status: 'present',
  }));
};

/**
 * Purge immédiate du cache IndexedDB lors d'une déconnexion ou d'un changement d'école
 * (isolation stricte des données client-side entre comptes et établissements).
 */
export const clearOfflineCache = async () => {
  try {
    await db.transaction(
      'rw',
      db.students,
      db.feeTypes,
      db.classes,
      db.classRosters,
      db.meta,
      async () => {
        await db.students.clear();
        await db.feeTypes.clear();
        await db.classes.clear();
        await db.classRosters.clear();
        await db.meta.clear();
      },
    );
  } catch {
    /* ignore if IndexedDB is unavailable */
  }
};

async function purgeStaleCache() {
  const cutoff = Date.now() - CACHE_TTL_MS;
  const tooOld = (cachedAt) => {
    if (!cachedAt) return true;
    return new Date(cachedAt).getTime() < cutoff;
  };
  await db.transaction(
    'rw',
    db.students,
    db.feeTypes,
    db.classes,
    db.classRosters,
    db.localReceipts,
    async () => {
      await db.students.filter((s) => tooOld(s.cachedAt)).delete();
      await db.feeTypes.filter((f) => tooOld(f.cachedAt)).delete();
      await db.classes.filter((c) => tooOld(c.cachedAt)).delete();
      await db.classRosters.filter((r) => tooOld(r.cachedAt)).delete();
      await db.localReceipts
        .filter((r) => tooOld(r.createdAt))
        .delete();
    },
  );
}

/**
 * Prefetch reference data for offline use (students, fees, classes, rosters).
 * Throttled to once per 6h unless force=true.
 */
export const hydrateOfflineCache = async ({ force = false, includeRosters = false } = {}) => {
  if (!navigator.onLine) return { ok: false, reason: 'offline' };

  const meta = await db.meta.get('lastHydrateAt');
  if (!force && meta?.value) {
    const age = Date.now() - new Date(meta.value).getTime();
    if (age < HYDRATE_THROTTLE_MS) {
      return { ok: true, skipped: true };
    }
  }

  try {
    // Keep first paint fast: students + fees + classes only (no N class roster round-trips).
    const [studentsPage, fees, classesRaw] = await Promise.all([
      fetchStudentsList({ page_size: 500, active: true }),
      fetchFeeTypes({ active: true }),
      fetchClassesList({ active: true }),
    ]);

    const students = studentsPage?.results || (Array.isArray(studentsPage) ? studentsPage : []);
    const feeList = Array.isArray(fees) ? fees : fees?.results || [];
    const classes = Array.isArray(classesRaw) ? classesRaw : classesRaw?.results || [];

    await upsertStudentsCache(students);

    await db.feeTypes.bulkPut(
      feeList.map((f) => ({
        id: f.id,
        name: f.name || f.nom,
        amount: f.amount,
        active: f.is_active !== false && f.active !== false,
        cachedAt: nowIso(),
        raw: f,
      })),
    );

    await db.classes.bulkPut(
      classes.map((c) => ({
        id: c.id,
        nom: c.nom || c.name,
        cachedAt: nowIso(),
        raw: c,
      })),
    );

    // Rosters are optional — only when explicitly requested (e.g. PaymentForm offline).
    if (includeRosters) {
      const batch = classes.slice(0, 40);
      for (let i = 0; i < batch.length; i += 4) {
        const slice = batch.slice(i, i + 4);
        await Promise.all(
          slice.map(async (c) => {
            try {
              const page = await fetchStudentsList({
                classe: c.id,
                page_size: 200,
                active: true,
              });
              const roster = page?.results || [];
              await db.classRosters.put({
                classeId: c.id,
                cachedAt: nowIso(),
                students: roster.map((s) => ({
                  id: s.id,
                  nom_complet: s.nom_complet || `${s.prenom || ''} ${s.nom || ''}`.trim(),
                  matricule: s.matricule,
                })),
              });
              await upsertStudentsCache(roster);
            } catch {
              /* skip class */
            }
          }),
        );
      }
    }

    await purgeStaleCache();
    await db.meta.put({ key: 'lastHydrateAt', value: nowIso() });
    return { ok: true, students: students.length, fees: feeList.length, classes: classes.length };
  } catch (err) {
    return { ok: false, error: err.message || String(err) };
  }
};

/**
 * Flush pending offline actions to the API.
 * Returns { synced, failed, remaining }.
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
        await markLocalReceiptSynced(item.payload?.offline_uuid);
        synced += 1;
      } else if (item.action === 'BULK_ATTENDANCE') {
        await saveBulkAttendance(item.payload);
        await markActionSynced(item.id);
        synced += 1;
      } else {
        await rejectAction(item.id, `Action inconnue: ${item.action}`);
        failed += 1;
      }
    } catch (err) {
      const status = err.response?.status;
      // Already created offline (dedup) — treat as synced
      if (status === 409) {
        await markActionSynced(item.id);
        await markLocalReceiptSynced(item.payload?.offline_uuid);
        synced += 1;
        continue;
      }
      const message =
        err.response?.data?.detail
        || err.response?.data?.error
        || err.message
        || 'Erreur de synchronisation';
      await markActionFailed(item.id, String(message));
      failed += 1;
    }
  }

  return { synced, failed, remaining: (await getPendingActions()).length };
};
