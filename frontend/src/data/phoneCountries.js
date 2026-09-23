/**
 * Dial codes + national display patterns for EduCore markets.
 * Groups define digit groups for local display (spaces). API uses E.164.
 *
 * - XAF : Cameroun uniquement → indicatif fixe +237 (pas de select)
 * - Autres devises (legacy) : un seul pays → indicatif fixe
 */

/** @typedef {{
 *   iso: string,
 *   dial: string,
 *   label: string,
 *   groups: number[],
 *   currencies: string[],
 * }} PhoneCountry */

/** @type {PhoneCountry[]} */
export const PHONE_COUNTRIES = [
  // Marché actuel — Cameroun (XAF)
  { iso: 'CM', dial: '237', label: 'Cameroun', groups: [3, 2, 2, 2], currencies: ['XAF'] },

  // Devises legacy (indicatif fixe si réactivées)
  { iso: 'NG', dial: '234', label: 'Nigeria', groups: [3, 3, 4], currencies: ['NGN'] },
  { iso: 'GH', dial: '233', label: 'Ghana', groups: [2, 3, 4], currencies: ['GHS'] },
  { iso: 'SN', dial: '221', label: 'Sénégal', groups: [2, 3, 2, 2], currencies: ['XOF'] },

  // USD — marchés sans devise locale dans l’app (pas USA)
  { iso: 'KE', dial: '254', label: 'Kenya', groups: [3, 3, 3], currencies: ['USD'] },
  { iso: 'RW', dial: '250', label: 'Rwanda', groups: [3, 3, 3], currencies: ['USD'] },
  { iso: 'UG', dial: '256', label: 'Ouganda', groups: [3, 3, 3], currencies: ['USD'] },
  { iso: 'TZ', dial: '255', label: 'Tanzanie', groups: [3, 3, 3], currencies: ['USD'] },
  { iso: 'ET', dial: '251', label: 'Éthiopie', groups: [2, 3, 4], currencies: ['USD'] },
  { iso: 'ZA', dial: '27', label: 'Afrique du Sud', groups: [2, 3, 4], currencies: ['USD'] },
  { iso: 'CD', dial: '243', label: 'RDC', groups: [3, 3, 3], currencies: ['USD'] },
  { iso: 'AO', dial: '244', label: 'Angola', groups: [3, 3, 3], currencies: ['USD'] },
  { iso: 'MZ', dial: '258', label: 'Mozambique', groups: [2, 3, 4], currencies: ['USD'] },
  { iso: 'ZM', dial: '260', label: 'Zambie', groups: [2, 3, 4], currencies: ['USD'] },
  { iso: 'ZW', dial: '263', label: 'Zimbabwe', groups: [2, 3, 4], currencies: ['USD'] },
  { iso: 'BW', dial: '267', label: 'Botswana', groups: [2, 3, 3], currencies: ['USD'] },
  { iso: 'NA', dial: '264', label: 'Namibie', groups: [2, 3, 4], currencies: ['USD'] },
  { iso: 'MW', dial: '265', label: 'Malawi', groups: [3, 3, 3], currencies: ['USD'] },
  { iso: 'MU', dial: '230', label: 'Maurice', groups: [4, 4], currencies: ['USD'] },
  { iso: 'MG', dial: '261', label: 'Madagascar', groups: [2, 2, 3, 2], currencies: ['USD'] },
  { iso: 'MA', dial: '212', label: 'Maroc', groups: [1, 2, 2, 2, 2], currencies: ['USD'] },
  { iso: 'TN', dial: '216', label: 'Tunisie', groups: [2, 3, 3], currencies: ['USD'] },
  { iso: 'DZ', dial: '213', label: 'Algérie', groups: [3, 2, 2, 2], currencies: ['USD'] },
  { iso: 'EG', dial: '20', label: 'Égypte', groups: [2, 4, 4], currencies: ['USD'] },
  { iso: 'GN', dial: '224', label: 'Guinée', groups: [3, 2, 2, 2], currencies: ['USD'] },
  { iso: 'LR', dial: '231', label: 'Libéria', groups: [2, 3, 4], currencies: ['USD'] },
  { iso: 'SL', dial: '232', label: 'Sierra Leone', groups: [2, 3, 3], currencies: ['USD'] },
  { iso: 'GM', dial: '220', label: 'Gambie', groups: [3, 4], currencies: ['USD'] },
];

export function countriesForCurrency(currencyCode) {
  const code = String(currencyCode || '').toUpperCase();
  const matched = PHONE_COUNTRIES.filter((c) => c.currencies.includes(code));
  return matched.length ? matched : countriesForCurrency('USD');
}

export function defaultCountryForCurrency(currencyCode) {
  return countriesForCurrency(currencyCode)[0] || PHONE_COUNTRIES[0];
}

export function getPhoneCountry(iso) {
  return PHONE_COUNTRIES.find((c) => c.iso === iso) || PHONE_COUNTRIES[0];
}

/** Digits only (national part). */
export function digitsOnly(value) {
  return String(value || '').replace(/\D/g, '');
}

/** National digits from an E.164 value for a given country dial. */
export function nationalFromE164(e164, country) {
  const digits = digitsOnly(e164);
  const dial = digitsOnly(country?.dial);
  if (!digits) return '';
  if (dial && digits.startsWith(dial)) {
    return formatNationalNumber(digits.slice(dial.length), country);
  }
  return formatNationalNumber(digits, country);
}

/** Format national digits with spaces per country groups. */
export function formatNationalNumber(digits, country) {
  const max = (country?.groups || []).reduce((a, b) => a + b, 0) || 15;
  let rest = digitsOnly(digits).slice(0, max);
  if (!country?.groups?.length) return rest;
  const parts = [];
  for (const size of country.groups) {
    if (!rest) break;
    parts.push(rest.slice(0, size));
    rest = rest.slice(size);
  }
  if (rest) parts.push(rest);
  return parts.join(' ');
}

/** E.164 without spaces: +237670111222 */
export function toE164(dialCode, nationalDigits) {
  const dial = digitsOnly(dialCode);
  let national = digitsOnly(nationalDigits);
  // Drop leading trunk 0 common in local typing (0670… → 670…)
  if (national.startsWith('0')) {
    national = national.replace(/^0+/, '');
  }
  if (!dial || !national) return '';
  return `+${dial}${national}`;
}
