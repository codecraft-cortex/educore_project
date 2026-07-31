import api from './api';

export const fetchPeriodes = async (params = {}) => {
  const { data } = await api.get('/students/periodes/', { params });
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

export const bulkSaveNotes = async (payload) => {
  const { data } = await api.post('/students/notes/bulk/', payload);
  return data;
};

export const fetchAttendanceDetail = async (params) => {
  const { data } = await api.get('/attendance/detail/', { params });
  return data;
};

export const saveBulkAttendance = async (payload) => {
  const { data } = await api.post('/attendance/', payload);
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

export const downloadBulletinPdf = async (id) => {
  const { data } = await api.get(`/students/bulletins/${id}/download/`, {
    responseType: 'blob',
  });
  return data;
};
