import api from './api';

const list = async (path, params = {}) => {
  const { data } = await api.get(path, { params });
  return data;
};

export const fetchPersonnel = (params = {}) => list('/hr/personnel/', params);
export const fetchContrats = (params = {}) => list('/hr/contrats/', params);
export const fetchAbsences = (params = {}) => list('/hr/absences/', params);
export const fetchFichesPaie = (params = {}) => list('/hr/paie/', params);

export const fetchHeures = (params = {}) => list('/hr/heures/', params);

export const generateHeuresFromEdt = async (payload) => {
  const { data } = await api.post('/hr/heures/generer-edt/', payload);
  return data;
};

export const confirmHeures = async (ids) => {
  const { data } = await api.post('/hr/heures/confirmer/', { ids });
  return data;
};

export const adjustHeure = async (id, payload) => {
  const { data } = await api.patch(`/hr/heures/${id}/`, payload);
  return data;
};

export const createHeure = async (payload) => {
  const { data } = await api.post('/hr/heures/', payload);
  return data;
};

export const generatePaie = async (payload) => {
  const { data } = await api.post('/hr/paie/generer/', payload);
  return data;
};

export const createPersonnel = async (payload) => {
  const { data } = await api.post('/hr/personnel/', payload);
  return data;
};

export const updatePersonnel = async (id, payload) => {
  const { data } = await api.patch(`/hr/personnel/${id}/`, payload);
  return data;
};

export const createContrat = async (payload) => {
  const { data } = await api.post('/hr/contrats/', payload);
  return data;
};

export const updateContrat = async (id, payload) => {
  const { data } = await api.patch(`/hr/contrats/${id}/`, payload);
  return data;
};

export const createAbsence = async (payload) => {
  const { data } = await api.post('/hr/absences/', payload);
  return data;
};

export const approveAbsence = async (id) => {
  const { data } = await api.post(`/hr/absences/${id}/approuver/`);
  return data;
};

export const refuseAbsence = async (id) => {
  const { data } = await api.post(`/hr/absences/${id}/refuser/`);
  return data;
};

export const createFichePaie = async (payload) => {
  const { data } = await api.post('/hr/paie/', payload);
  return data;
};

export const markPayslipPaid = async (id, payload = {}) => {
  const { data } = await api.post(`/hr/paie/${id}/marquer_payee/`, payload);
  return data;
};

export const downloadPayslipReceipt = async (id) => {
  const { data } = await api.get(`/hr/paie/${id}/receipt/`, {
    responseType: 'blob',
  });
  return data;
};
