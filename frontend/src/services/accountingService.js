import api from './api';

export const fetchAccountingSummary = async (params = {}) => {
  const { data } = await api.get('/accounting/summary/', { params });
  return data;
};

export const fetchAccountingEntries = async (params = {}) => {
  const { data } = await api.get('/accounting/entries/', { params });
  return data;
};

export const createAccountingEntry = async (payload) => {
  const { data } = await api.post('/accounting/entries/', payload);
  return data;
};

export const deleteAccountingEntry = async (id) => {
  await api.delete(`/accounting/entries/${id}/`);
};

export const downloadAccountingExport = async (format = 'excel', params = {}) => {
  const response = await api.get('/accounting/export/', {
    params: { ...params, format },
    responseType: 'blob',
  });
  const blob = response.data;
  if (blob?.type && blob.type.includes('application/json')) {
    const text = await blob.text();
    let message = 'Échec de l’export.';
    try {
      const json = JSON.parse(text);
      message = json.error || json.detail || message;
    } catch {
      /* keep default */
    }
    throw new Error(message);
  }
  return blob;
};

export const fetchSaAccountingSummary = async (params = {}) => {
  const { data } = await api.get('/superadmin/accounting/summary/', { params });
  return data;
};

export const fetchSaAccountingEntries = async (params = {}) => {
  const { data } = await api.get('/superadmin/accounting/entries/', { params });
  return data;
};

export const createSaAccountingEntry = async (payload) => {
  const { data } = await api.post('/superadmin/accounting/entries/', payload);
  return data;
};

export const deleteSaAccountingEntry = async (id) => {
  await api.delete(`/superadmin/accounting/entries/${id}/`);
};

export const downloadSaAccountingExport = async (format = 'excel', params = {}) => {
  const response = await api.get('/superadmin/accounting/export/', {
    params: { ...params, format },
    responseType: 'blob',
  });
  const blob = response.data;
  if (blob?.type && blob.type.includes('application/json')) {
    const text = await blob.text();
    let message = 'Échec de l’export.';
    try {
      const json = JSON.parse(text);
      message = json.error || json.detail || message;
    } catch {
      /* keep default */
    }
    throw new Error(message);
  }
  return blob;
};
