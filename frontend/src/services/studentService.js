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
export const fetchStudents = async ({
  search = '',
  classeId = '',
  status = '',
  paymentFilter = '',
  pendingOrientation = false,
  page = 1,
  pageSize = 20,
  lang = '',
} = {}) => {
  const params = {};
  if (search) params.search = search;
  if (pendingOrientation) params.pending_orientation = 'true';
  else if (classeId) params.classe = classeId;
  if (status) params.status = status;
  if (paymentFilter) params.payment_filter = paymentFilter;
  if (page) params.page = page;
  if (pageSize) params.page_size = pageSize;
  if (lang) params.lang = String(lang).slice(0, 2);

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
 * POST /api/students/ (JSON ou FormData si photo).
 */
export const createStudent = async (studentData) => {
  const isForm = typeof FormData !== 'undefined' && studentData instanceof FormData;
  const response = await api.post('/students/', studentData, isForm
    ? { headers: { 'Content-Type': 'multipart/form-data' } }
    : undefined);
  return response.data;
};

/**
 * Mettre à jour les informations d'un élève.
 * PATCH /api/students/:id/ (JSON ou FormData si photo).
 */
export const updateStudent = async (id, studentData) => {
  const isForm = typeof FormData !== 'undefined' && studentData instanceof FormData;
  const response = await api.patch(`/students/${id}/`, studentData, isForm
    ? { headers: { 'Content-Type': 'multipart/form-data' } }
    : undefined);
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
 * Télécharger le modèle Excel d'import élèves.
 * GET /api/students/import/
 */
export const downloadStudentsImportTemplate = async () => {
  const response = await api.get('/students/import/', { responseType: 'blob' });
  return response.data;
};

/**
 * Exporter la liste des élèves (excel | pdf | word).
 * GET /api/students/export/?format=&classe=&search=&status=
 * Sans filtres → tous les élèves actifs (export par défaut).
 */
export const exportStudentsFile = async (filters = {}, format = 'excel') => {
  const params = { format };
  if (typeof filters === 'string' || typeof filters === 'number') {
    // Compat : ancien appel exportStudentsFile(classeId, format)
    if (filters) params.classe = filters;
  } else if (filters && typeof filters === 'object') {
    if (filters.classe) params.classe = filters.classe;
    if (filters.search) params.search = filters.search;
    if (filters.status) params.status = filters.status;
    if (filters.payment_filter) params.payment_filter = filters.payment_filter;
    if (filters.lang) params.lang = String(filters.lang).slice(0, 2);
  }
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
  downloadStudentsImportTemplate,
  exportStudentsFile,
};

/**
 * Passage d'année scolaire (promotion).
 * GET /api/students/promotion/preview/ et POST /api/students/promotion/apply/
 */
export const fetchPromotionPreview = async (fromYear = '') => {
  const response = await api.get('/students/promotion/preview/', {
    params: fromYear ? { from_year: fromYear } : {},
  });
  return response.data;
};

/**
 * Applique la promotion : { from_year?, exclude_student_ids?[] }
 */
export const applyPromotion = async ({
  fromYear = '',
  excludeStudentIds = [],
  classMappings = {},
  studentMappings = {},
} = {}) => {
  const response = await api.post('/students/promotion/apply/', {
    from_year: fromYear || undefined,
    exclude_student_ids: excludeStudentIds,
    class_mappings: classMappings,
    student_mappings: studentMappings,
  });
  return response.data;
};
