import api from './api';

export const fetchExamSessions = async (params = {}) => {
  const { data } = await api.get('/exams/sessions/', { params });
  return data;
};

export const createExamSession = async (payload) => {
  const { data } = await api.post('/exams/sessions/', payload);
  return data;
};

export const updateExamSession = async (id, payload) => {
  const { data } = await api.patch(`/exams/sessions/${id}/`, payload);
  return data;
};

export const deleteExamSession = async (id) => {
  await api.delete(`/exams/sessions/${id}/`);
};

export const fetchEpreuves = async (params = {}) => {
  const { data } = await api.get('/exams/epreuves/', { params });
  return data;
};

export const createEpreuve = async (payload) => {
  const { data } = await api.post('/exams/epreuves/', payload);
  return data;
};

export const updateEpreuve = async (id, payload) => {
  const { data } = await api.patch(`/exams/epreuves/${id}/`, payload);
  return data;
};

export const deleteEpreuve = async (id) => {
  await api.delete(`/exams/epreuves/${id}/`);
};

export const fetchExamConflicts = async () => {
  const { data } = await api.get('/exams/conflicts/');
  return data;
};

export const fetchEmploiDuTemps = async (params = {}) => {
  const { data } = await api.get('/exams/emploi-du-temps/', { params });
  return data;
};

export const createEmploiDuTemps = async (payload) => {
  const { data } = await api.post('/exams/emploi-du-temps/', payload);
  return data;
};

export const updateEmploiDuTemps = async (id, payload) => {
  const { data } = await api.patch(`/exams/emploi-du-temps/${id}/`, payload);
  return data;
};

export const deleteEmploiDuTemps = async (id) => {
  await api.delete(`/exams/emploi-du-temps/${id}/`);
};

export const fetchSalles = async (params = {}) => {
  const { data } = await api.get('/exams/salles/', { params });
  return data;
};

export const createSalle = async (payload) => {
  const { data } = await api.post('/exams/salles/', payload);
  return data;
};

export const updateSalle = async (id, payload) => {
  const { data } = await api.patch(`/exams/salles/${id}/`, payload);
  return data;
};

export const deleteSalle = async (id) => {
  await api.delete(`/exams/salles/${id}/`);
};

export const downloadConvocationPdf = async (epreuveId, studentId) => {
  const { data } = await api.get(
    `/exams/epreuves/${epreuveId}/convocation/${studentId}/`,
    { responseType: 'blob' },
  );
  return data;
};

export const exportEmploiDuTemps = async (params = {}) => {
  const { format = 'excel', ...rest } = params;
  const { data } = await api.get('/exams/emploi-du-temps/export/', {
    params: { ...rest, format },
    responseType: 'blob',
  });
  return data;
};

const postImport = async (url, file, majExistants = true) => {
  const formData = new FormData();
  formData.append('fichier', file);
  formData.append('maj_existants', majExistants ? 'true' : 'false');
  const { data } = await api.post(url, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const downloadSallesTemplate = async () => {
  const { data } = await api.get('/exams/salles/import/', { responseType: 'blob' });
  return data;
};
export const importSallesFile = (file) => postImport('/exams/salles/import/', file);

export const downloadSessionsTemplate = async () => {
  const { data } = await api.get('/exams/sessions/import/', { responseType: 'blob' });
  return data;
};
export const importSessionsFile = (file) => postImport('/exams/sessions/import/', file);

export const downloadEpreuvesTemplate = async () => {
  const { data } = await api.get('/exams/epreuves/import/', { responseType: 'blob' });
  return data;
};
export const importEpreuvesFile = (file) => postImport('/exams/epreuves/import/', file);

export const downloadEdtTemplate = async () => {
  const { data } = await api.get('/exams/emploi-du-temps/import/', { responseType: 'blob' });
  return data;
};
export const importEdtFile = (file) => postImport('/exams/emploi-du-temps/import/', file);
