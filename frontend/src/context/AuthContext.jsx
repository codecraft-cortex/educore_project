import React, { createContext, useState, useEffect, useContext } from 'react';
import api from '../services/api';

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
    const token = localStorage.getItem('access_token');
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
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
      setAffiliations([]);
      setActiveSchool(null);
      setActiveRole(null);
    } finally {
      setLoading(false);
    }
  };

  const login = async (username, password) => {
    try {
      const response = await api.post('/auth/login/', { username, password });
      const data = response.data;
      const tokens = data.tokens;
      if (!tokens?.access) {
        return { success: false, message: 'Réponse de connexion invalide.' };
      }

      localStorage.setItem('access_token', tokens.access);
      localStorage.setItem('refresh_token', tokens.refresh);
      applyAuthPayload(data, setters);

      const isPlatform =
        data.user?.is_platform_admin ||
        data.user?.is_superuser ||
        data.user?.role === 'super_admin';

      const needsSchoolSelection =
        !data.active_school &&
        (isPlatform || (data.affiliations?.length ?? 0) > 1);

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
      return { success: false, message };
    }
  };

  const selectSchool = async (schoolId) => {
    const response = await api.post('/auth/select-school/', { school_id: schoolId });
    const data = response.data;
    if (data.tokens?.access) {
      localStorage.setItem('access_token', data.tokens.access);
      localStorage.setItem('refresh_token', data.tokens.refresh);
    }
    applyAuthPayload(data, setters);
    return data;
  };

  const switchSchool = async (schoolId) => {
    const response = await api.post('/auth/switch-school/', { school_id: schoolId });
    const data = response.data;
    if (data.tokens?.access) {
      localStorage.setItem('access_token', data.tokens.access);
      localStorage.setItem('refresh_token', data.tokens.refresh);
    }
    applyAuthPayload(data, setters);
    return data;
  };

  const logout = async () => {
    try {
      const refresh = localStorage.getItem('refresh_token');
      if (refresh) {
        await api.post('/auth/logout/', { refresh });
      }
    } catch {
      // ignore
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
      setAffiliations([]);
      setActiveSchool(null);
      setActiveRole(null);
    }
  };

  const updateUser = (updatedData) => {
    setUser((prev) => ({ ...prev, ...updatedData }));
  };

  /**
   * Rôle pour les gardes UI : claim école JWT uniquement.
   * Ne pas retomber sur CustomUser.role (souvent encore "admin" en legacy).
   */
  const effectiveRole =
    activeRole ||
    (user?.role === 'super_admin' || user?.is_platform_admin || user?.is_superuser
      ? 'super_admin'
      : null);

  return (
    <AuthContext.Provider
      value={{
        user,
        affiliations,
        activeSchool,
        activeRole,
        effectiveRole,
        login,
        logout,
        selectSchool,
        switchSchool,
        loading,
        updateUser,
        fetchUserProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
