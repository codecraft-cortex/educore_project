/**
 * Persistance session : localStorage (1 mois) vs sessionStorage (onglet).
 */
const REMEMBER_FLAG = 'educore_remember';

function activeStore() {
  if (localStorage.getItem('access_token') || localStorage.getItem('refresh_token')) {
    return localStorage;
  }
  if (sessionStorage.getItem('access_token') || sessionStorage.getItem('refresh_token')) {
    return sessionStorage;
  }
  return localStorage.getItem(REMEMBER_FLAG) === '1' ? localStorage : sessionStorage;
}

export function isRememberMeEnabled() {
  return localStorage.getItem(REMEMBER_FLAG) === '1';
}

export function setAuthTokens(access, refresh, rememberMe = false) {
  clearAuthTokens();
  const store = rememberMe ? localStorage : sessionStorage;
  if (access) store.setItem('access_token', access);
  if (refresh) store.setItem('refresh_token', refresh);
  localStorage.setItem(REMEMBER_FLAG, rememberMe ? '1' : '0');
}

export function updateAuthTokens({ access, refresh } = {}) {
  const store = activeStore();
  const rememberMe = isRememberMeEnabled() || store === localStorage;
  if (access) store.setItem('access_token', access);
  if (refresh) store.setItem('refresh_token', refresh);
  localStorage.setItem(REMEMBER_FLAG, rememberMe ? '1' : '0');
}

export function getAccessToken() {
  return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
}

export function getRefreshToken() {
  return localStorage.getItem('refresh_token') || sessionStorage.getItem('refresh_token');
}

export function clearAuthTokens() {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  sessionStorage.removeItem('access_token');
  sessionStorage.removeItem('refresh_token');
  localStorage.removeItem(REMEMBER_FLAG);
}
