import api from './api';

export const fetchClassCatalog = async () => {
  const { data } = await api.get('/students/catalog/');
  return data;
};

export const fetchClassOffers = async (year) => {
  const { data } = await api.get('/students/class-offers/', {
    params: year ? { year } : undefined,
  });
  return data;
};

export const syncClassOffers = async (offers, annee_scolaire) => {
  const { data } = await api.put('/students/class-offers/', {
    offers,
    annee_scolaire,
  });
  return data;
};

export const offerKey = (levelId, variantId, groupCode) =>
  `${levelId}:${variantId || ''}:${groupCode || ''}`;

export default {
  fetchClassCatalog,
  fetchClassOffers,
  syncClassOffers,
  offerKey,
};
