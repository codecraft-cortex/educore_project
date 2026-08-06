/**
 * classesService.js
 * Endpoints Django REST pour la gestion des Classes et Élèves
 */
import api from './api';

/**
 * Récupérer la liste des classes avec filtres optionnels
 * GET /api/students/classes/?niveau=&active=
 */
export const fetchClassesList = async (params = {}) => {
  try {
    const response = await api.get('/students/classes/', { params });
    return response.data;
  } catch (error) {
    console.error('Error fetching classes:', error);
    throw error;
  }
};

/**
 * Récupérer les détails d'une classe par ID
 * GET /api/students/classes/:id/
 */
export const fetchClasseDetail = async (id) => {
  const response = await api.get(`/students/classes/${id}/`);
  return response.data;
};

/**
 * Créer une classe
 * POST /api/students/classes/
 */
export const createClasse = async (data) => {
  const response = await api.post('/students/classes/', data);
  return response.data;
};

/**
 * Mettre à jour une classe (titulaire, capacité, etc.)
 * PATCH /api/students/classes/:id/
 */
export const updateClasse = async (id, data) => {
  const response = await api.patch(`/students/classes/${id}/`, data);
  return response.data;
};

/**
 * Supprimer une classe (400 si élèves actifs).
 * DELETE /api/students/classes/:id/
 */
export const deleteClasse = async (id) => {
  await api.delete(`/students/classes/${id}/`);
};

/**
 * Liste des séries (filtrer par niveau optionnel).
 * GET /api/students/series/?niveau=
 */
export const fetchSeries = async (params = {}) => {
  const response = await api.get('/students/series/', { params });
  return response.data;
};

/**
 * Créer une série.
 * POST /api/students/series/
 */
export const createSerie = async (data) => {
  const response = await api.post('/students/series/', data);
  return response.data;
};

/**
 * Mettre à jour une série.
 * PATCH /api/students/series/:id/
 */
export const updateSerie = async (id, data) => {
  const response = await api.patch(`/students/series/${id}/`, data);
  return response.data;
};

/**
 * Supprimer une série (400 si classes actives).
 * DELETE /api/students/series/:id/
 */
export const deleteSerie = async (id) => {
  await api.delete(`/students/series/${id}/`);
};

/**
 * Récupérer la liste des élèves paginée et filtrée
 * GET /api/students/?classe=&niveau=&status=&search=&page=&page_size=
 */
export const fetchStudentsList = async (params = {}) => {
  try {
    const response = await api.get('/students/', { params });
    return response.data;
  } catch (error) {
    console.error('Error fetching students list:', error);
    throw error;
  }
};

/**
 * Récupérer les détails d'un élève par ID
 * GET /api/students/:id/
 */
export const fetchStudentDetail = async (id) => {
  const response = await api.get(`/students/${id}/`);
  return response.data;
};

/**
 * Récupérer les niveaux scolaires
 * GET /api/students/niveaux/
 */
export const fetchNiveaux = async () => {
  const response = await api.get('/students/niveaux/');
  return response.data;
};

/**
 * Créer un niveau
 * POST /api/students/niveaux/
 */
export const createNiveau = async (data) => {
  const response = await api.post('/students/niveaux/', data);
  return response.data;
};

export default {
  fetchClassesList,
  fetchClasseDetail,
  createClasse,
  updateClasse,
  fetchStudentsList,
  fetchStudentDetail,
  fetchNiveaux,
  createNiveau,
};
