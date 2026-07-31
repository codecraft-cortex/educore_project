import api from './api';

export const fetchExamSessions = async (params = {}) => {
  const { data } = await api.get('/exams/sessions/', { params });
  return data;
};

export const fetchEpreuves = async (params = {}) => {
  const { data } = await api.get('/exams/epreuves/', { params });
  return data;
};

export const fetchExamConflicts = async () => {
  const { data } = await api.get('/exams/conflicts/');
  return data;
};

export const fetchEmploiDuTemps = async (params = {}) => {
  const { data } = await api.get('/exams/emploi-du-temps/', { params });
  return data;
};
