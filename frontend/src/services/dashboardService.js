/**
 * dashboardService.js
 * Centralise tous les appels API pour le dashboard principal.
 * Connecté aux endpoints Django : /api/dashboard/
 */
import api from './api';

/**
 * Dashboard principal adaptatif selon rôle
 * GET /api/dashboard/
 */
export const fetchDashboard = async () => {
  const response = await api.get('/dashboard/');
  return response.data;
};

/**
 * Données graphiques financiers
 * GET /api/dashboard/charts/finances/?periode=month|week&annees=1|2|3
 */
export const fetchFinanceCharts = async (periode = 'month', annees = 1) => {
  const response = await api.get('/dashboard/charts/finances/', {
    params: { periode, annees },
  });
  return response.data;
};

/**
 * Statistiques de présence
 * GET /api/dashboard/stats/presences/?classe_id=&date_from=&date_to=
 */
export const fetchAttendanceStats = async ({ classeId, dateFrom, dateTo } = {}) => {
  const params = {};
  if (classeId) params.classe_id = classeId;
  if (dateFrom) params.date_from = dateFrom;
  if (dateTo) params.date_to = dateTo;
  const response = await api.get('/dashboard/stats/presences/', { params });
  return response.data;
};

/**
 * Alertes actives (abonnement, créances, présences)
 * GET /api/dashboard/alertes/
 */
export const fetchAlertes = async () => {
  const response = await api.get('/dashboard/alertes/');
  return response.data;
};

/**
 * Profil de l'école
 * GET /api/schools/profile/
 */
export const fetchSchoolProfile = async () => {
  const response = await api.get('/schools/profile/');
  return response.data;
};

/**
 * Statut abonnement
 * GET /api/schools/subscription/
 */
export const fetchSubscription = async () => {
  const response = await api.get('/schools/subscription/');
  return response.data;
};

/**
 * Paiements récents (depuis les transactions)
 * GET /api/finances/transactions/?page_size=5&ordering=-created_at
 */
export const fetchRecentPayments = async (limit = 5) => {
  const response = await api.get('/finances/transactions/', {
    params: { page_size: limit, ordering: '-created_at' },
  });
  return response.data;
};

/**
 * Prochains événements / examens
 * GET /api/exams/sessions/?ordering=date_debut
 */
export const fetchUpcomingExams = async () => {
  const response = await api.get('/exams/sessions/', {
    params: { ordering: 'date_debut', page_size: 5 },
  });
  return response.data;
};

/**
 * Liste des classes (pour la répartition)
 * GET /api/students/classes/
 */
export const fetchClasses = async () => {
  const response = await api.get('/students/classes/');
  return response.data;
};

/**
 * Statistiques élèves pour le dashboard (utilisé en fallback)
 * GET /api/students/?page_size=1 (juste pour count)
 */
export const fetchStudentsCount = async () => {
  const response = await api.get('/students/', { params: { page_size: 1 } });
  return response.data;
};

export default {
  fetchDashboard,
  fetchFinanceCharts,
  fetchAttendanceStats,
  fetchAlertes,
  fetchSchoolProfile,
  fetchSubscription,
  fetchRecentPayments,
  fetchUpcomingExams,
  fetchClasses,
  fetchStudentsCount,
};
