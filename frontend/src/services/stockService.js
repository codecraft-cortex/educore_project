import api from './api';

export const fetchArticles = async (params = {}) => {
  const { data } = await api.get('/stock/articles/', { params });
  return data;
};

export const fetchMouvements = async (params = {}) => {
  const { data } = await api.get('/stock/mouvements/', { params });
  return data;
};

export const createArticle = async (payload) => {
  const { data } = await api.post('/stock/articles/', payload);
  return data;
};

export const updateArticle = async (id, payload) => {
  const { data } = await api.patch(`/stock/articles/${id}/`, payload);
  return data;
};

export const createMouvement = async (payload) => {
  const { data } = await api.post('/stock/mouvements/', payload);
  return data;
};

export const updateMouvement = async (id, payload) => {
  const { data } = await api.patch(`/stock/mouvements/${id}/`, payload);
  return data;
};

export const deleteMouvement = async (id) => {
  await api.delete(`/stock/mouvements/${id}/`);
};

export const downloadStockArticlesTemplate = async () => {
  const { data } = await api.get('/stock/articles/import/', { responseType: 'blob' });
  return data;
};

export const importStockArticlesFile = async (file, majExistants = true) => {
  const formData = new FormData();
  formData.append('fichier', file);
  formData.append('maj_existants', majExistants ? 'true' : 'false');
  const { data } = await api.post('/stock/articles/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};
