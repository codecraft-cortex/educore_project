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

export const updateMyProfile = async (payload) => {
  const { data } = await api.patch('/auth/me/', payload);
  return data;
};

export const changeMyPassword = async (payload) => {
  const { data } = await api.post('/auth/me/password/', payload);
  return data;
};

export const registerSchool = async (payload) => {
  const { data } = await api.post('/schools/register/', payload);
  return data;
};

export default {
  fetchSchoolUsers,
  createSchoolUser,
  updateSchoolUser,
  removeSchoolUser,
  updateMyProfile,
  changeMyPassword,
  registerSchool,
};
