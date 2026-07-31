/**
 * Pick FR/EN label from API catalog objects ({ label, label_en }).
 */
export function localizedLabel(item, language = 'fr') {
  if (!item) return '';
  const lang = String(language || 'fr').toLowerCase();
  if (lang.startsWith('en')) {
    return item.label_en || item.label || item.nom || item.name || '';
  }
  return item.label || item.nom || item.name || item.label_en || '';
}

export function localizedMatiereName(matiere, language = 'fr') {
  if (!matiere) return '';
  const lang = String(language || 'fr').toLowerCase();
  if (lang.startsWith('en') && matiere.label_en) {
    return matiere.label_en;
  }
  return matiere.nom || matiere.label || '';
}
