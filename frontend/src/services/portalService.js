import api from './api';

export async function fetchPortalMe() {
  const { data } = await api.get('/portal/me/');
  return data;
}

export async function fetchPortalGrades(params = {}) {
  const { data } = await api.get('/portal/grades/', { params });
  return data.results ?? [];
}

export async function fetchPortalAttendance(params = {}) {
  const { data } = await api.get('/portal/attendance/', { params });
  return data.results ?? [];
}

export async function fetchPortalPayments(params = {}) {
  const { data } = await api.get('/portal/payments/', { params });
  return data.results ?? [];
}

export async function fetchPortalBulletins(params = {}) {
  const { data } = await api.get('/portal/bulletins/', { params });
  return data.results ?? [];
}

export function portalBulletinDownloadUrl(id) {
  const base = api.defaults.baseURL || '/api';
  return `${base.replace(/\/$/, '')}/portal/bulletins/${id}/download/`;
}

export async function fetchPortalLinkStatus(studentId) {
  const { data } = await api.get('/portal/link/', { params: { student_id: studentId } });
  return data;
}

export async function linkPortalAccount(payload) {
  const { data } = await api.post('/portal/link/', payload);
  return data;
}

export async function unlinkPortalAccount(payload) {
  const { data } = await api.delete('/portal/link/', { data: payload });
  return data;
}

export async function invitePortalParent(payload) {
  const { data } = await api.post('/portal/invite/', payload);
  return data;
}

/* ─── Rubrique « Archives » (années terminées, consultation parent/élève) ─── */

export async function fetchPortalArchiveYears() {
  const { data } = await api.get('/portal/archives/');
  return data.years ?? [];
}

export async function fetchPortalArchiveStudents(year) {
  const { data } = await api.get(`/portal/archives/${encodeURIComponent(year)}/students/`);
  return data.results ?? [];
}

export async function fetchPortalArchiveDossier(year) {
  const { data } = await api.get(`/portal/archives/${encodeURIComponent(year)}/`);
  return data.results ?? [];
}

export function portalArchiveHonorRollDownloadUrl(id) {
  const base = api.defaults.baseURL || '/api';
  return `${base.replace(/\/$/, '')}/portal/archives/honor-roll/${id}/download/`;
}
