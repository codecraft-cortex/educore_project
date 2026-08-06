/**
 * EduCore UI languages — FR + EN only.
 * Local languages (wolof, haoussa, …) are deferred; do not add codes here.
 */

export const LANGUAGE_STORAGE_KEY = 'educore:language:v1';

/** @typedef {'fr' | 'en'} LanguageCode */

/** @type {Array<{
 *   code: LanguageCode,
 *   label: string,
 *   nativeLabel: string,
 *   tip: string,
 *   intlLocale: string,
 * }>} */
export const LANGUAGES = [
  {
    code: 'fr',
    label: 'Français',
    nativeLabel: 'Français',
    tip: 'Afrique francophone',
    intlLocale: 'fr-FR',
  },
  {
    code: 'en',
    label: 'English',
    nativeLabel: 'English',
    tip: 'Nigeria, Ghana, East Africa',
    intlLocale: 'en-GB',
  },
];

/** ISO country → UI language (IP geolocation) */
export const COUNTRY_TO_LANGUAGE = {
  // Francophone Africa
  CM: 'fr',
  CF: 'fr',
  TD: 'fr',
  CG: 'fr',
  GQ: 'fr',
  GA: 'fr',
  SN: 'fr',
  CI: 'fr',
  BF: 'fr',
  BJ: 'fr',
  GW: 'fr',
  ML: 'fr',
  NE: 'fr',
  TG: 'fr',
  CD: 'fr',
  DJ: 'fr',
  MG: 'fr',
  // Anglophone focus markets
  NG: 'en',
  GH: 'en',
  KE: 'en',
  UG: 'en',
  TZ: 'en',
  RW: 'en',
  ZA: 'en',
};

export const DEFAULT_LANGUAGE = 'fr';

export function getLanguage(code) {
  return (
    LANGUAGES.find((l) => l.code === code) ||
    LANGUAGES.find((l) => l.code === DEFAULT_LANGUAGE)
  );
}

export function languageFromCountry(countryCode) {
  if (!countryCode) return DEFAULT_LANGUAGE;
  return COUNTRY_TO_LANGUAGE[String(countryCode).toUpperCase()] || DEFAULT_LANGUAGE;
}

export function readStoredLanguage() {
  try {
    const raw = localStorage.getItem(LANGUAGE_STORAGE_KEY);
    if (raw && LANGUAGES.some((l) => l.code === raw)) return raw;
  } catch {
    /* private mode / disabled */
  }
  return null;
}

export function writeStoredLanguage(code) {
  try {
    if (LANGUAGES.some((l) => l.code === code)) {
      localStorage.setItem(LANGUAGE_STORAGE_KEY, code);
    }
  } catch {
    /* ignore */
  }
}
