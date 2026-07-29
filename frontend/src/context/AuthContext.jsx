import React, { createContext, useState, useEffect, useContext } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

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
      // MeView renvoie { user: {...}, warning: ... }
      setUser(response.data.user ?? response.data);
    } catch (error) {
      console.error('Erreur lors de la récupération du profil', error);
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
    } finally {
      setLoading(false);
    }
  };

  const login = async (username, password) => {
    try {
      const response = await api.post('/auth/login/', { username, password });
      // LoginView renvoie { tokens: { access, refresh }, user: {...} }
      const tokens = response.data.tokens ?? response.data;
      const access = tokens.access;
      const refresh = tokens.refresh;
      const userData = response.data.user;

      localStorage.setItem('access_token', access);
      localStorage.setItem('refresh_token', refresh);

      // Si les données utilisateur sont incluses dans la réponse login
      if (userData) {
        setUser(userData);
      } else {
        // Sinon, récupérer le profil séparément
        const profileRes = await api.get('/auth/me/');
        setUser(profileRes.data.user ?? profileRes.data);
      }
      return { success: true };
    } catch (error) {
      console.error('Erreur de connexion', error);
      const message = error.response?.data?.detail || 'Identifiants incorrects.';
      return { success: false, message };
    }
  };

  const logout = async () => {
    try {
      const refresh = localStorage.getItem('refresh_token');
      if (refresh) {
        await api.post('/auth/logout/', { refresh });
      }
    } catch (error) {
      // La session locale est purgée quoi qu'il arrive, mais l'échec serveur reste tracé.
      console.error('Erreur lors de la déconnexion côté serveur', error);
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
    }
  };

  const updateUser = (updatedData) => {
    setUser((prev) => ({ ...prev, ...updatedData }));
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, loading, updateUser, fetchUserProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
