/**
 * studentService.js
 * Service d'intégration API pour la gestion des élèves et des classes.
 * Connecté aux endpoints Django REST : /api/students/
 */
import api from './api';

/**
 * Récupérer la liste des élèves avec pagination, recherche et filtres.
 * GET /api/students/?search=&classe=&status=&page=&page_size=
 */
export const fetchStudents = async ({ search = '', classeId = '', status = '', page = 1, pageSize = 20 } = {}) => {
  const params = {};
  if (search) params.search = search;
  if (classeId) params.classe = classeId;
  if (status) params.status = status;
  if (page) params.page = page;
  if (pageSize) params.page_size = pageSize;

  const response = await api.get('/students/', { params });
  return response.data;
};

/**
 * Récupérer le détail d'un élève par son ID.
 * GET /api/students/:id/
 */
export const fetchStudentDetail = async (id) => {
  const response = await api.get(`/students/${id}/`);
  return response.data;
};

/**
 * Créer un nouvel élève.
 * POST /api/students/
 */
export const createStudent = async (studentData) => {
  const response = await api.post('/students/', studentData);
  return response.data;
};

/**
 * Mettre à jour les informations d'un élève.
 * PATCH /api/students/:id/
 */
export const updateStudent = async (id, studentData) => {
  const response = await api.patch(`/students/${id}/`, studentData);
  return response.data;
};

/**
 * Supprimer / desactiver un élève.
 * DELETE /api/students/:id/
 */
export const deleteStudent = async (id) => {
  const response = await api.delete(`/students/${id}/`);
  return response.data;
};

/**
 * Importer un fichier d'élèves (Excel).
 * POST /api/students/import/
 */
export const importStudentsFile = async (formData) => {
  const response = await api.post('/students/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

/**
 * Exporter la liste des élèves (excel | pdf | word).
 * GET /api/students/export/?format=
 */
export const exportStudentsFile = async (classeId = '', format = 'excel') => {
  const params = { format };
  if (classeId) params.classe = classeId;
  const response = await api.get('/students/export/', {
    params,
    responseType: 'blob',
  });
  return response.data;
};

export default {
  fetchStudents,
  fetchStudentDetail,
  createStudent,
  updateStudent,
  deleteStudent,
  importStudentsFile,
  exportStudentsFile,
};
