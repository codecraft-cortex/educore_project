import api from './api';

export const fetchFinanceDashboard = async (params = {}) => {
  const { data } = await api.get('/finances/dashboard/', { params });
  return data;
};

export const fetchTransactions = async (params = {}) => {
  const { data } = await api.get('/finances/transactions/', { params });
  return data;
};

export const fetchTransaction = async (id) => {
  const { data } = await api.get(`/finances/transactions/${id}/`);
  return data;
};

export const fetchFeeTypes = async (params = { active: true }) => {
  const { data } = await api.get('/finances/fees/', { params });
  return data;
};

export const fetchStudentFeeBalances = async (studentId) => {
  const { data } = await api.get(`/finances/fees/balances/${studentId}/`);
  return data;
};

export const createFeeType = async (payload) => {
  const { data } = await api.post('/finances/fees/', payload);
  return data;
};

export const updateFeeType = async (id, payload) => {
  const { data } = await api.patch(`/finances/fees/${id}/`, payload);
  return data;
};

export const deactivateFeeType = async (id) => {
  const { data } = await api.delete(`/finances/fees/${id}/`);
  return data;
};

export const createTransaction = async (payload) => {
  const { data } = await api.post('/finances/transactions/', payload);
  return data;
};

export const cancelTransaction = async (id, reason = '', adminPassword = '') => {
  const { data } = await api.post(`/finances/transactions/${id}/cancel/`, {
    reason,
    admin_password: adminPassword,
    password: adminPassword,
  });
  return data;
};

export const downloadReceiptPdf = async (id) => {
  const { data } = await api.get(`/finances/transactions/${id}/recu/`, {
    responseType: 'blob',
  });
  return data;
};

/** Public verification — UUID (QR) */
export const verifyReceiptPublic = async (uuid) => {
  const { data } = await api.get(`/verify/${uuid}/`);
  return data;
};

/** Public verification — n° reçu, UUID ou URL */
export const verifyReceiptLookup = async (query) => {
  const { data } = await api.get('/verify/lookup/', {
    params: { q: query },
  });
  return data;
};

export const downloadVerifiedReceiptPdf = async (uuid) => {
  const { data } = await api.get(`/verify/${uuid}/pdf/`, {
    responseType: 'blob',
  });
  return data;
};

/** Clé publique PEM — audit hors-ligne */
export const downloadPublicKeyPem = async () => {
  const { data } = await api.get('/verify/public-key/', {
    responseType: 'blob',
  });
  return data;
};

export const verifyFinanceChain = async () => {
  const { data } = await api.get('/finances/chain/verify/');
  return data;
};

export const downloadFeeTypesTemplate = async () => {
  const { data } = await api.get('/finances/fees/import/', { responseType: 'blob' });
  return data;
};

export const fetchRecurringFeesChecklist = async ({ year, month } = {}) => {
  const { data } = await api.get('/finances/fees/recurring-checklist/', {
    params: { year, month },
  });
  return data;
};

export const importFeeTypesFile = async (file, majExistants = true) => {
  const formData = new FormData();
  formData.append('fichier', file);
  formData.append('maj_existants', majExistants ? 'true' : 'false');
  const { data } = await api.post('/finances/fees/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};
