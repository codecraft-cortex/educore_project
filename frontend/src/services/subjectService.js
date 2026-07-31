import api from './api';

export const fetchSubjectCatalog = async () => {
  const { data } = await api.get('/students/subject-catalog/');
  return data;
};

export const syncSubjectOffers = async (subjectIds) => {
  const { data } = await api.put('/students/subject-offers/', {
    subject_ids: subjectIds,
  });
  return data;
};

export const fetchClasseSubjects = async (classeId) => {
  const { data } = await api.get(`/students/classes/${classeId}/subjects/`);
  return data;
};

export const syncClasseSubjects = async (classeId, payload = { apply_suggested: true }) => {
  const { data } = await api.post(`/students/classes/${classeId}/subjects/`, payload);
  return data;
};

export const updateMatiere = async (id, payload) => {
  const { data } = await api.patch(`/students/matieres/${id}/`, payload);
  return data;
};

export const assignTeacherBulk = async (payload) => {
  const { data } = await api.post('/students/matieres/assign-teacher/', payload);
  return data;
};

export default {
  fetchSubjectCatalog,
  syncSubjectOffers,
  fetchClasseSubjects,
  syncClasseSubjects,
  updateMatiere,
  assignTeacherBulk,
};
