import api from './api';

export const fetchFinanceDashboard = async (params = {}) => {
  const { data } = await api.get('/finances/dashboard/', { params });
  return data;
};

export const fetchTransactions = async (params = {}) => {
  const { data } = await api.get('/finances/transactions/', { params });
  return data;
};

export const fetchFeeTypes = async (params = { active: true }) => {
  const { data } = await api.get('/finances/fees/', { params });
  return data;
};

export const createTransaction = async (payload) => {
  const { data } = await api.post('/finances/transactions/', payload);
  return data;
};

export const cancelTransaction = async (id, reason = '') => {
  const { data } = await api.post(`/finances/transactions/${id}/cancel/`, { reason });
  return data;
};

export const downloadReceiptPdf = async (id) => {
  const { data } = await api.get(`/finances/transactions/${id}/recu/`, {
    responseType: 'blob',
  });
  return data;
};

/** Public verification — no auth required */
export const verifyReceiptPublic = async (uuid) => {
  const { data } = await api.get(`/verify/${uuid}/`);
  return data;
};

export const downloadVerifiedReceiptPdf = async (uuid) => {
  const { data } = await api.get(`/verify/${uuid}/pdf/`, {
    responseType: 'blob',
  });
  return data;
};
