import api from './api';

/**
 * Rubrique « Archives » — années scolaires terminées.
 * - fetchArchiveYears       : GET  /api/students/archives/
 * - fetchArchiveYear        : GET  /api/students/archives/<year>/ (arbre classes → élèves)
 * - fetchArchiveStudents    : GET  /api/students/archives/<year>/students/?search&classe
 * - fetchArchiveDossier     : GET  /api/students/archives/<year>/students/<id>/
 * - archiveSchoolYear       : POST /api/schools/academic-years/<id>/archive/ (admin)
 */

export async function fetchArchiveYears() {
  const response = await api.get('/students/archives/');
  return response.data;
}

export async function fetchArchiveYear(year) {
  const response = await api.get(`/students/archives/${encodeURIComponent(year)}/`);
  return response.data;
}

export async function fetchArchiveStudents(year, { search = '', classe } = {}) {
  const response = await api.get(
    `/students/archives/${encodeURIComponent(year)}/students/`,
    { params: { search: search || undefined, classe: classe || undefined } },
  );
  return response.data;
}

export async function fetchArchiveDossier(year, studentId) {
  const response = await api.get(
    `/students/archives/${encodeURIComponent(year)}/students/${studentId}/`,
  );
  return response.data;
}

/**
 * Archive une année terminée (admin). Retourne la carte mise à jour + summary.
 */
export async function archiveSchoolYear(yearId) {
  const response = await api.post(`/schools/academic-years/${yearId}/archive/`);
  return response.data;
}

/* ─── Impressions (endpoints PDF existants, par PK) ─── */

export const archiveBulletinDownloadUrl = (bulletinId) => `/students/bulletins/${bulletinId}/download/`;
export const archiveHonorRollDownloadUrl = (awardId) => `/students/honor-roll/${awardId}/download/`;
export const archiveReceiptDownloadUrl = (transactionId) => `/finances/transactions/${transactionId}/recu/`;
