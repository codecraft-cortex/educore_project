import axios from 'axios';
import { DEFAULT_LANGUAGE, readStoredLanguage } from '../data/languages';
import {
  clearAuthTokens,
  getAccessToken,
  getRefreshToken,
  updateAuthTokens,
} from './authStorage';

const API_URL = import.meta.env.VITE_API_URL || '/api';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest',
    'X-EduCore-Client': 'web-spa',
  },
});

/* ─── Cache mémoire haute performance & déduplication de requêtes en vol (isolé par session/tenant) ─── */
const memoryCache = new Map();
const inFlightRequests = new Map();
const DEFAULT_GET_CACHE_TTL = 15000; // 15 secondes par défaut pour les GET

function currentSessionScope() {
  const token = getAccessToken() || '';
  return token ? token.slice(-24) : 'anon';
}

/** Invalide l'ensemble du cache mémoire API */
export const clearApiCache = () => {
  memoryCache.clear();
  inFlightRequests.clear();
};

/** Invalide les entrées du cache correspondant à un fragment d'URL */
export const invalidateApiCache = (urlPattern) => {
  if (!urlPattern) {
    clearApiCache();
    return;
  }
  for (const key of memoryCache.keys()) {
    if (key.includes(urlPattern)) {
      memoryCache.delete(key);
    }
  }
};

/* Wrapper intelligent de api.get : déduplication + cache mémoire instantané isolé par session */
const originalGet = api.get.bind(api);

api.get = function (url, config = {}) {
  // Ignorer le cache si demandé explicitement ou pour les téléchargements de blob/fichiers
  const isBlob = config.responseType === 'blob' || config.responseType === 'arraybuffer';
  const shouldSkipCache =
    config.skipCache ||
    isBlob ||
    config.headers?.['Cache-Control'] === 'no-cache' ||
    config.headers?.['cache-control'] === 'no-cache';

  if (shouldSkipCache) {
    return originalGet(url, config);
  }

  // Clé de cache normalisée par session JWT + URL + query params (anti-fuite cross-tenant)
  const scope = currentSessionScope();
  const paramsKey = config.params ? JSON.stringify(config.params) : '';
  const cacheKey = `GET:${scope}:${url}:${paramsKey}`;

  // 1. Retour immédiat depuis la mémoire vive si encore valide (0ms)
  const cached = memoryCache.get(cacheKey);
  const now = Date.now();
  if (cached && now < cached.expiresAt) {
    return Promise.resolve({
      ...cached.response,
      data: cached.response.data,
      fromCache: true,
    });
  }

  // 2. Déduplication : si la même requête est déjà en vol, réutiliser sa promesse
  if (inFlightRequests.has(cacheKey)) {
    return inFlightRequests.get(cacheKey);
  }

  // 3. Exécuter la requête réseau
  const requestPromise = originalGet(url, config)
    .then((response) => {
      inFlightRequests.delete(cacheKey);
      // Ne mettre en cache que les réponses 200 OK avec des données
      if (response && response.status === 200 && response.data !== undefined) {
        const ttl = typeof config.cacheTtl === 'number' ? config.cacheTtl : DEFAULT_GET_CACHE_TTL;
        memoryCache.set(cacheKey, {
          response: {
            data: response.data,
            status: response.status,
            statusText: response.statusText,
            headers: response.headers,
          },
          expiresAt: Date.now() + ttl,
        });
      }
      return response;
    })
    .catch((error) => {
      inFlightRequests.delete(cacheKey);
      throw error;
    });

  inFlightRequests.set(cacheKey, requestPromise);
  return requestPromise;
};

/* Invalidation automatique du cache dès qu'une mutation réussit */
const wrapMutation = (method) => {
  const original = api[method].bind(api);
  api[method] = async function (...args) {
    const res = await original(...args);
    // Vider le cache pour garantir la fraîcheur immédiate des requêtes suivantes
    clearApiCache();
    return res;
  };
};

['post', 'put', 'patch', 'delete'].forEach(wrapMutation);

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
