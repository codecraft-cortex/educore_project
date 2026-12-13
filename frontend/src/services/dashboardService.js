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
 * KPI enseignants (taux de réussite par matière × classe)
 * GET /api/dashboard/stats/enseignants/?periode_id=&classe_id=&annee_scolaire=
 */
export const fetchTeacherPerformance = async ({
  periodeId,
  classeId,
  anneeScolaire,
  limit,
  minNotes,
} = {}) => {
  const params = {};
  if (periodeId) params.periode_id = periodeId;
  if (classeId) params.classe_id = classeId;
  if (anneeScolaire) params.annee_scolaire = anneeScolaire;
  if (limit != null) params.limit = limit;
  if (minNotes != null) params.min_notes = minNotes;
  const response = await api.get('/dashboard/stats/enseignants/', { params });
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
 * Notifications in-app école
 * GET /api/schools/notifications/
 */
export const fetchNotifications = async (params = {}) => {
  const { data } = await api.get('/schools/notifications/', { params });
  return data;
};

/** PATCH /api/schools/notifications/<id>/ — { is_read } pour lu OU non-lu */
export const markNotificationRead = async (id, { is_read = true } = {}) => {
  const { data } = await api.patch(`/schools/notifications/${id}/`, { is_read });
  return data;
};

/** POST /api/schools/notifications/mark-all-read/ */
export const markAllNotificationsRead = async () => {
  const { data } = await api.post('/schools/notifications/mark-all-read/');
  return data;
};

/** POST /api/schools/notifications/ — composer (admin) */
export const createSchoolNotification = async (payload) => {
  const { data } = await api.post('/schools/notifications/', payload);
  return data;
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
 * Activer le bonus parrainage (≥ 3 écoles)
 * POST /api/schools/referral/claim/
 */
export const claimReferralBonus = async () => {
  const { data } = await api.post('/schools/referral/claim/');
  return data;
};

/** GET /api/schools/referral/ */
export const fetchReferralStatus = async () => {
  const { data } = await api.get('/schools/referral/');
  return data;
};

/** POST /api/schools/referral/apply/ */
export const applyReferralCode = async (referralCode) => {
  const { data } = await api.post('/schools/referral/apply/', {
    referral_code: referralCode,
  });
  return data;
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
  fetchTeacherPerformance,
  fetchAlertes,
  fetchSchoolProfile,
  fetchSubscription,
  fetchRecentPayments,
  fetchUpcomingExams,
  fetchClasses,
  fetchStudentsCount,
};
