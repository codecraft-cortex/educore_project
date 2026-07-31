import api from './api';

const list = async (path, params = {}) => {
  const { data } = await api.get(path, { params });
  return data;
};

export const fetchPersonnel = (params = {}) => list('/hr/personnel/', params);
export const fetchContrats = (params = {}) => list('/hr/contrats/', params);
export const fetchAbsences = (params = {}) => list('/hr/absences/', params);
export const fetchFichesPaie = (params = {}) => list('/hr/paie/', params);

export const approveAbsence = async (id) => {
  const { data } = await api.post(`/hr/absences/${id}/approuver/`);
  return data;
};
