import React, { createContext, useState, useEffect, useContext, useCallback } from 'react';
import api, { clearApiCache } from '../services/api';
import {
  clearAuthTokens,
  getAccessToken,
  getRefreshToken,
  isRememberMeEnabled,
  setAuthTokens,
  updateAuthTokens,
} from '../services/authStorage';
import { clearOfflineCache } from '../services/db';
import { AUTH_SCHOOL_CHANGED_EVENT } from '../services/offlineSync';

const AuthContext = createContext(null);

function applyAuthPayload(data, setters) {
  const { setUser, setAffiliations, setActiveSchool, setActiveRole } = setters;
  if (data.user) setUser(data.user);
  if (data.affiliations) setAffiliations(data.affiliations);
  if ('active_school' in data || 'school' in data) {
    setActiveSchool(data.active_school ?? data.school ?? null);
  }
  if ('active_role' in data) {
    setActiveRole(data.active_role ?? null);
  }
}

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [affiliations, setAffiliations] = useState([]);
  const [activeSchool, setActiveSchool] = useState(null);
  const [activeRole, setActiveRole] = useState(null);
  const [loading, setLoading] = useState(true);

  const setters = { setUser, setAffiliations, setActiveSchool, setActiveRole };

  useEffect(() => {
    const token = getAccessToken();
    if (token) {
      fetchUserProfile();
    } else {
      setLoading(false);
    }
  }, []);

  const fetchUserProfile = async () => {
    try {
      const response = await api.get('/auth/me/');
      applyAuthPayload(response.data, setters);
      if (!response.data.user && response.data) {
        setUser(response.data.user ?? response.data);
      }
    } catch (error) {
      console.error('Erreur lors de la récupération du profil', error);
      clearAuthTokens();
      setUser(null);
      setAffiliations([]);
      setActiveSchool(null);
      setActiveRole(null);
    } finally {
      setLoading(false);
    }
  };

  const login = async (username, password, rememberMe = false) => {
    try {
      const response = await api.post('/auth/login/', {
        username,
        password,
        remember_me: Boolean(rememberMe),
      });
      const data = response.data;
      const tokens = data.tokens;
      if (!tokens?.access) {
        return { success: false, message: 'Réponse de connexion invalide.' };
      }

      clearApiCache();
      void clearOfflineCache();
      setAuthTokens(tokens.access, tokens.refresh, Boolean(rememberMe));
      applyAuthPayload(data, setters);

      const needsSchoolSelection = !data.active_school || !data.active_role;

      return {
        success: true,
        user: data.user,
        affiliations: data.affiliations ?? [],
        activeSchool: data.active_school ?? data.school ?? null,
        activeRole: data.active_role ?? null,
        needsSchoolSelection,
      };
    } catch (error) {
      console.error('Erreur de connexion', error);
      const message =
        error.response?.data?.error ||
        error.response?.data?.non_field_errors?.[0] ||
        error.response?.data?.detail ||
        'Identifiants incorrects.';
      return {
        success: false,
        message,
        platformLogin: Boolean(error.response?.data?.platform_login),
      };
    }
  };

  const platformLogin = async (username, password, rememberMe = false) => {
    try {
      const response = await api.post('/auth/platform-login/', {
        username,
        password,
        remember_me: Boolean(rememberMe),
      });
      const data = response.data;
      if (!data.tokens?.access) {
        return { success: false, message: 'Réponse de connexion invalide.' };
      }
      clearApiCache();
      void clearOfflineCache();
      setAuthTokens(data.tokens.access, data.tokens.refresh, Boolean(rememberMe));
      applyAuthPayload(data, setters);
      return { success: true, user: data.user };
    } catch (error) {
      const message =
        error.response?.data?.error ||
        error.response?.data?.non_field_errors?.[0] ||
        'Identifiants incorrects.';
      return { success: false, message };
    }
  };

  const selectSchool = async (schoolId, role) => {
    const response = await api.post('/auth/select-school/', {
      school_id: schoolId,
      role,
      remember_me: isRememberMeEnabled(),
    });
    const data = response.data;
    clearApiCache();
    void clearOfflineCache();
    if (data.tokens?.access) {
      updateAuthTokens({
        access: data.tokens.access,
        refresh: data.tokens.refresh,
      });
    }
    applyAuthPayload(data, setters);
    window.dispatchEvent(
      new CustomEvent(AUTH_SCHOOL_CHANGED_EVENT, {
        detail: {
          schoolId: data.active_school?.id ?? data.school?.id ?? schoolId,
          role: data.active_role ?? role,
        },
      }),
    );
    return data;
  };

  const switchSchool = async (schoolId, role) => {
    const aff = affiliations.find((a) => a.school_id === schoolId);
    const nextRole = role || aff?.roles?.[0]?.role || aff?.role;
    if (!nextRole) {
      throw new Error('Rôle requis pour changer d\'école');
    }
    return selectSchool(schoolId, nextRole);
  };

  const switchRole = async (role) => {
    if (!activeSchool?.id) throw new Error('Aucune école active');
    return selectSchool(activeSchool.id, role);
  };

  const logout = async () => {
    try {
      const refresh = getRefreshToken();
      if (refresh) {
        await api.post('/auth/logout/', { refresh });
      }
    } catch {
      // ignore
    } finally {
      clearApiCache();
      void clearOfflineCache();
      clearAuthTokens();
      setUser(null);
      setAffiliations([]);
      setActiveSchool(null);
      setActiveRole(null);
    }
  };

  const updateUser = useCallback((updatedData) => {
    setUser((prev) => ({ ...prev, ...updatedData }));
  }, []);

  /** Met à jour le snapshot école active (ex. année scolaire / thème). */
  const patchActiveSchool = useCallback((patch) => {
    if (!patch || typeof patch !== 'object') return;
    setActiveSchool((prev) => {
      if (!prev) return prev;
      const next = { ...prev, ...patch };
      const unchanged = Object.keys(patch).every((k) => prev[k] === next[k]);
      return unchanged ? prev : next;
    });
  }, []);

  /** Rôle école JWT uniquement (least privilege). SA console : user.role. */
  const effectiveRole =
    activeRole ||
    (user?.role === 'super_admin' && !activeSchool ? 'super_admin' : null);

  return (
    <AuthContext.Provider
      value={{
        user,
        affiliations,
        activeSchool,
        activeRole,
        effectiveRole,
        login,
        platformLogin,
        logout,
        selectSchool,
        switchSchool,
        switchRole,
        loading,
        updateUser,
        patchActiveSchool,
        fetchUserProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
