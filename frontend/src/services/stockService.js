import api from './api';

export const fetchArticles = async (params = {}) => {
  const { data } = await api.get('/stock/articles/', { params });
  return data;
};

export const fetchMouvements = async (params = {}) => {
  const { data } = await api.get('/stock/mouvements/', { params });
  return data;
};

export const createMouvement = async (payload) => {
  const { data } = await api.post('/stock/mouvements/', payload);
  return data;
};
