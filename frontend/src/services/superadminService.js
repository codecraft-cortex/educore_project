import api from './api';

export const fetchSuperAdminStats = async () => {
  const { data } = await api.get('/superadmin/stats/');
  return data;
};

export const fetchSuperAdminSchools = async (params = {}) => {
  const { data } = await api.get('/superadmin/schools/', { params });
  return data;
};

export const fetchSuperAdminSchool = async (id) => {
  const { data } = await api.get(`/superadmin/schools/${id}/`);
  return data;
};

export const activateSchoolSubscription = async (id, payload) => {
  const { data } = await api.post(`/superadmin/schools/${id}/activate/`, payload);
  return data;
};

export const previewSchoolActivation = async (id) => {
  const { data } = await api.get(`/superadmin/schools/${id}/activate/`);
  return data;
};

export const updateSuperAdminSchool = async (id, payload) => {
  const { data } = await api.patch(`/superadmin/schools/${id}/`, payload);
  return data;
};

export const remindSchoolRenewal = async (id, { force = true } = {}) => {
  const { data } = await api.post(`/superadmin/schools/${id}/remind-renewal/`, { force });
  return data;
};

export const sendDueRenewalReminders = async () => {
  const { data } = await api.post('/superadmin/reminders/renewal/');
  return data;
};

export const fetchPlatformPayments = async (params = {}) => {
  const { data } = await api.get('/superadmin/payments/', { params });
  return data;
};

export const fetchSchoolPayments = async (schoolId, params = {}) => {
  const { data } = await api.get(`/superadmin/schools/${schoolId}/payments/`, { params });
  return data;
};

export const fetchSuperAdminUsers = async (params = {}) => {
  const { data } = await api.get('/superadmin/users/', { params });
  return data;
};

export const fetchEarlyAdopters = async () => {
  const { data } = await api.get('/superadmin/early-adopters/');
  return data;
};

export const setEarlyAdopter = async (schoolId, action = 'grant') => {
  const { data } = await api.post(`/superadmin/early-adopters/${schoolId}/`, { action });
  return data;
};

export const createBackup = async (backup_type = 'full') => {
  const { data } = await api.post('/superadmin/backups/', { backup_type });
  return data;
};

export const listBackups = async () => {
  const { data } = await api.get('/superadmin/backups/');
  return data;
};

export const fetchAcademicYearCatalog = async () => {
  const { data } = await api.get('/superadmin/academic-years/');
  return data;
};

export const saveAcademicYearCatalog = async (payload) => {
  const { data } = await api.post('/superadmin/academic-years/', payload);
  return data;
};

export const fetchSuperAdminTickets = async (params = {}) => {
  const { data } = await api.get('/superadmin/tickets/', { params });
  return data;
};

export const createSuperAdminTicket = async (payload) => {
  const { data } = await api.post('/superadmin/tickets/', payload);
  return data;
};

export const updateSuperAdminTicket = async (id, payload) => {
  const { data } = await api.patch(`/superadmin/tickets/${id}/`, payload);
  return data;
};

export const fetchPasswordResetTickets = async (params = {}) => {
  const { data } = await api.get('/superadmin/password-resets/', { params });
  if (Array.isArray(data)) return data;
  return data?.results || [];
};

export const fetchPasswordResetPendingCount = async () => {
  const { data } = await api.get('/superadmin/password-resets/', { params: { summary: 1 } });
  return data?.pending_count ?? 0;
};

export const updatePasswordResetTicket = async (id, payload) => {
  const { data } = await api.patch(`/superadmin/password-resets/${id}/`, payload);
  return data;
};
