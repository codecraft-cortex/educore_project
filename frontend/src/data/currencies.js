/**
 * EduCore multi-currency display pricing (Africa).
 * Billing remains XAF/FCFA on the backend; other amounts are display-only.
 */

export const CURRENCY_STORAGE_KEY = 'educore:currency:v1';

/** @typedef {'XAF' | 'XOF' | 'NGN' | 'GHS' | 'USD'} CurrencyCode */

/** @type {Array<{
 *   code: CurrencyCode,
 *   label: string,
 *   tip: string,
 *   unit: string,
 *   locale: string,
 *   prices: Record<string, number>,
 * }>} */
export const CURRENCIES = [
  {
    code: 'XAF',
    label: 'CFA Afrique centrale',
    tip: 'Cameroun, Gabon, Congo, CEMAC',
    unit: 'FCFA',
    locale: 'fr-FR',
    prices: {
      monthly_classic: 20_000,
      monthly_loyalty: 15_000,
      annual_standard: 120_000,
      annual_promo: 100_000,
    },
  },
  {
    code: 'XOF',
    label: 'CFA Afrique de l’Ouest',
    tip: 'Sénégal, Côte d’Ivoire, Burkina, UEMOA',
    unit: 'FCFA',
    locale: 'fr-FR',
    prices: {
      monthly_classic: 20_000,
      monthly_loyalty: 15_000,
      annual_standard: 120_000,
      annual_promo: 100_000,
    },
  },
  {
    code: 'NGN',
    label: 'Naira (Nigeria)',
    tip: 'Nigeria',
    unit: '₦',
    locale: 'en-NG',
    prices: {
      monthly_classic: 48_000,
      monthly_loyalty: 36_000,
      annual_standard: 290_000,
      annual_promo: 242_000,
    },
  },
  {
    code: 'GHS',
    label: 'Cedi (Ghana)',
    tip: 'Ghana',
    unit: 'GH₵',
    locale: 'en-GH',
    prices: {
      monthly_classic: 410,
      monthly_loyalty: 305,
      annual_standard: 2_450,
      annual_promo: 2_040,
    },
  },
  {
    code: 'USD',
    label: 'US Dollar',
    tip: 'International',
    unit: '$',
    locale: 'en-US',
    prices: {
      monthly_classic: 30,
      monthly_loyalty: 25,
      annual_standard: 200,
      annual_promo: 165,
    },
  },
];

/** ISO country → currency (IP geolocation) */
export const COUNTRY_TO_CURRENCY = {
  CM: 'XAF',
  CF: 'XAF',
  TD: 'XAF',
  CG: 'XAF',
  GQ: 'XAF',
  GA: 'XAF',
  SN: 'XOF',
  CI: 'XOF',
  BF: 'XOF',
  BJ: 'XOF',
  GW: 'XOF',
  ML: 'XOF',
  NE: 'XOF',
  TG: 'XOF',
  NG: 'NGN',
  GH: 'GHS',
};

export const DEFAULT_CURRENCY = 'USD';

export function getCurrency(code) {
  return CURRENCIES.find((c) => c.code === code) || CURRENCIES.find((c) => c.code === DEFAULT_CURRENCY);
}

export function getPlanPrice(planId, currencyCode) {
  const cur = getCurrency(currencyCode);
  return cur?.prices?.[planId] ?? null;
}

export function currencyFromCountry(countryCode) {
  if (!countryCode) return DEFAULT_CURRENCY;
  return COUNTRY_TO_CURRENCY[String(countryCode).toUpperCase()] || DEFAULT_CURRENCY;
}

export function readStoredCurrency() {
  try {
    const raw = localStorage.getItem(CURRENCY_STORAGE_KEY);
    if (raw && CURRENCIES.some((c) => c.code === raw)) return raw;
  } catch {
    /* private mode / disabled */
  }
  return null;
}

export function writeStoredCurrency(code) {
  try {
    if (CURRENCIES.some((c) => c.code === code)) {
      localStorage.setItem(CURRENCY_STORAGE_KEY, code);
    }
  } catch {
    /* ignore */
  }
}
