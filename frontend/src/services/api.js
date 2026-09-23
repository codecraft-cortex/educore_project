import axios from 'axios';
import { DEFAULT_LANGUAGE, readStoredLanguage } from '../data/languages';
import {
  clearAuthTokens,
  getAccessToken,
  getRefreshToken,
  updateAuthTokens,
} from './authStorage';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use(
  (config) => {
    const token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // Laisser le navigateur poser le boundary multipart
    if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
      if (config.headers && typeof config.headers.delete === 'function') {
        config.headers.delete('Content-Type');
      } else if (config.headers) {
        delete config.headers['Content-Type'];
      }
    }
    // FR/EN — aligné sur la préférence stockée (forcée par l'école active)
    const lng = readStoredLanguage() || DEFAULT_LANGUAGE;
    config.headers['Accept-Language'] = lng;
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      try {
        const refreshToken = getRefreshToken();
        if (refreshToken) {
          const res = await axios.post(`${API_URL}/auth/refresh/`, { refresh: refreshToken });
          updateAuthTokens({
            access: res.data.access,
            refresh: res.data.refresh,
          });
          api.defaults.headers.common.Authorization = `Bearer ${res.data.access}`;
          return api(originalRequest);
        }
      } catch {
        clearAuthTokens();
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export default api;
