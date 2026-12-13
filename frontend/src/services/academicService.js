import api from './api';

export const fetchSchoolAcademicYears = async (params = {}) => {
  const { data } = await api.get('/schools/academic-years/', { params });
  return data;
};

export const setCurrentSchoolAcademicYear = async (yearId) => {
  const { data } = await api.patch(`/schools/academic-years/${yearId}/`, {
    is_current: true,
  });
  return data;
};

export const updateSchoolAcademicYear = async (yearId, payload) => {
  const { data } = await api.patch(`/schools/academic-years/${yearId}/`, payload);
  return data;
};

export const createSchoolAcademicYear = async (payload) => {
  const { data } = await api.post('/schools/academic-years/', payload);
  return data;
};

export const fetchPeriodes = async (params = {}) => {
  const { data } = await api.get('/students/periodes/', { params });
  return data;
};

export const updatePeriode = async (id, payload) => {
  const { data } = await api.patch(`/students/periodes/${id}/`, payload);
  return data;
};

export const fetchMatieres = async (params = {}) => {
  const { data } = await api.get('/students/matieres/', { params });
  return data;
};

export const fetchNotes = async (params = {}) => {
  const { data } = await api.get('/students/notes/', { params });
  return data;
};

export const fetchAcademicsStats = async (params = {}) => {
  const { data } = await api.get('/students/academics/stats/', { params });
  return data;
};

export const bulkSaveNotes = async (payload) => {
  const { data } = await api.post('/students/notes/bulk/', payload);
  return data;
};

export const downloadNotesTemplate = async () => {
  const { data } = await api.get('/students/notes/import/', { responseType: 'blob' });
  return data;
};

export const importNotesFile = async (file) => {
  const formData = new FormData();
  formData.append('fichier', file);
  const { data } = await api.post('/students/notes/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const downloadStructureTemplate = async () => {
  const { data } = await api.get('/students/structure/import/', { responseType: 'blob' });
  return data;
};

export const importStructureFile = async (file, majExistants = true) => {
  const formData = new FormData();
  formData.append('fichier', file);
  formData.append('maj_existants', majExistants ? 'true' : 'false');
  const { data } = await api.post('/students/structure/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const downloadMatieresTemplate = async () => {
  const { data } = await api.get('/students/matieres/import/', { responseType: 'blob' });
  return data;
};

export const importMatieresFile = async (file, majExistants = true) => {
  const formData = new FormData();
  formData.append('fichier', file);
  formData.append('maj_existants', majExistants ? 'true' : 'false');
  const { data } = await api.post('/students/matieres/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const downloadPeriodesTemplate = async () => {
  const { data } = await api.get('/students/periodes/import/', { responseType: 'blob' });
  return data;
};

export const importPeriodesFile = async (file, majExistants = true) => {
  const formData = new FormData();
  formData.append('fichier', file);
  formData.append('maj_existants', majExistants ? 'true' : 'false');
  const { data } = await api.post('/students/periodes/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const downloadAttendanceTemplate = async () => {
  const { data } = await api.get('/attendance/import/', { responseType: 'blob' });
  return data;
};

export const importAttendanceFile = async (file) => {
  const formData = new FormData();
  formData.append('fichier', file);
  const { data } = await api.post('/attendance/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const updateNote = async (id, payload) => {
  const { data } = await api.patch(`/students/notes/${id}/`, payload);
  return data;
};

export const deleteNote = async (id) => {
  await api.delete(`/students/notes/${id}/`);
};

export const fetchAttendanceDetail = async (params) => {
  const { data } = await api.get('/attendance/detail/', { params });
  return data;
};

export const saveBulkAttendance = async (payload) => {
  const { data } = await api.post('/attendance/', payload);
  return data;
};

export const fetchAttendanceSessions = async (params = {}) => {
  const { data } = await api.get('/attendance/sessions/', { params });
  return data;
};

export const downloadAttendanceExport = async (params = {}) => {
  const { data } = await api.get('/attendance/export/', {
    params,
    responseType: 'blob',
  });
  return data;
};

export const fetchBulletins = async (params = {}) => {
  const { data } = await api.get('/students/bulletins/', { params });
  return data;
};

export const generateBulletins = async (payload) => {
  const { data } = await api.post('/students/bulletins/generate/', payload);
  return data;
};

export const signBulletin = async (id) => {
  const { data } = await api.post(`/students/bulletins/${id}/signer/`);
  return data;
};

export const downloadBulletinPdf = async (id, lang = null) => {
  const params = lang ? { lang } : {};
  const { data } = await api.get(`/students/bulletins/${id}/download/`, {
    params,
    responseType: 'blob',
  });
  return data;
};

export const downloadBulletinsBulkPdf = async ({ classeId, periodeId, lang = null }) => {
  const params = { classe_id: classeId, periode_id: periodeId };
  if (lang) params.lang = lang;
  const { data } = await api.get('/students/bulletins/bulk-download/', {
    params,
    responseType: 'blob',
  });
  return data;
};

export const fetchHonorRollEligible = async (params = {}) => {
  const { data } = await api.get('/students/honor-roll/eligible/', { params });
  return data;
};

export const issueHonorRoll = async (payload) => {
  const { data } = await api.post('/students/honor-roll/issue/', payload);
  return data;
};

export const fetchHonorRollAwards = async (params = {}) => {
  const { data } = await api.get('/students/honor-roll/', { params });
  return data;
};

export const revokeHonorRoll = async (id) => {
  await api.delete(`/students/honor-roll/${id}/`);
};

export const downloadHonorRollPdf = async (id) => {
  const { data } = await api.get(`/students/honor-roll/${id}/download/`, {
    responseType: 'blob',
  });
  return data;
};

export const downloadHonorRollBulkPdf = async ({ classeId, periodeId }) => {
  const { data } = await api.get('/students/honor-roll/bulk-download/', {
    params: { classe_id: classeId, periode_id: periodeId },
    responseType: 'blob',
  });
  return data;
};
