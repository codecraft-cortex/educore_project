/**
 * authService.js — gestion utilisateurs école (rôles)
 */
import api from './api';

export const fetchSchoolUsers = async () => {
  const { data } = await api.get('/auth/users/');
  return data;
};

export const createSchoolUser = async (payload) => {
  const { data } = await api.post('/auth/users/', payload);
  return data;
};

export const updateSchoolUser = async (id, payload) => {
  const { data } = await api.patch(`/auth/users/${id}/`, payload);
  return data;
};

export const removeSchoolUser = async (id) => {
  const { data } = await api.delete(`/auth/users/${id}/`);
  return data;
};

export const setSchoolUserPassword = async (id, payload) => {
  const { data } = await api.post(`/auth/users/${id}/set-password/`, payload);
  return data;
};

export const downloadUsersTemplate = async () => {
  const { data } = await api.get('/auth/users/import/', { responseType: 'blob' });
  return data;
};

export const importUsersFile = async (file) => {
  const formData = new FormData();
  formData.append('fichier', file);
  const { data } = await api.post('/auth/users/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const updateMyProfile = async (payload) => {
  const { data } = await api.patch('/auth/me/', payload);
  return data;
};

export const changeMyPassword = async (payload) => {
  const { data } = await api.post('/auth/me/password/', payload);
  return data;
};

export const requestPasswordReset = async (payload) => {
  const { data } = await api.post('/auth/password-reset/', payload);
  return data;
};

/** @deprecated use requestPasswordReset */
export const resetPassword = requestPasswordReset;

export const registerSchool = async (payload) => {
  const { data } = await api.post('/schools/register/', payload);
  return data;
};

export const checkoutSubscription = async ({ plan, currency, duration_months, idempotency_key }) => {
  const { data } = await api.post('/schools/subscription/checkout/', {
    plan,
    currency,
    ...(duration_months != null ? { duration_months } : {}),
    // Idempotence : la même clé sur un retry réseau reprend la MÊME
    // intention de paiement au lieu d'en créer une nouvelle.
    ...(idempotency_key ? { idempotency_key } : {}),
  });
  return data;
};

export const verifyNotchPayPayment = async (reference) => {
  const { data } = await api.get('/payments/notchpay/verify/', {
    params: { reference },
  });
  return data;
};

/** Direct Charge — déclenche le prompt Mobile Money (MTN / Orange). */
export const processNotchPayPayment = async ({ reference, channel, phone }) => {
  const { data } = await api.post('/payments/notchpay/process/', {
    reference,
    channel,
    phone,
  });
  return data;
};

export default {
  fetchSchoolUsers,
  createSchoolUser,
  updateSchoolUser,
  removeSchoolUser,
  setSchoolUserPassword,
  updateMyProfile,
  changeMyPassword,
  resetPassword,
  registerSchool,
  checkoutSubscription,
  verifyNotchPayPayment,
  processNotchPayPayment,
};
