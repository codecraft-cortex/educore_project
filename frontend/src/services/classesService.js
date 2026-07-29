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

export default {
  fetchClassesList,
  fetchClasseDetail,
  createClasse,
  fetchStudentsList,
  fetchStudentDetail,
  fetchNiveaux,
};
