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
