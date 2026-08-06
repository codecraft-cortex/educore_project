/**
 * EduCore — grille tarifaire Cameroun (XAF) uniquement.
 */

export const CURRENCY_STORAGE_KEY = 'educore:currency:v1';

/** @typedef {'XAF'} CurrencyCode */

/** Grille Classique (1 mois inclus pour renouvellement). */
export const CLASSIC_PRICING = [
  { months: 1, price: 20_000, saving: 0, savingPct: 0 },
  { months: 3, price: 54_000, saving: 6_000, savingPct: 10 },
  { months: 6, price: 96_000, saving: 24_000, savingPct: 20 },
  { months: 9, price: 135_000, saving: 45_000, savingPct: 25 },
  { months: 12, price: 120_000, saving: 120_000, savingPct: 50 },
];

/** Durées proposées à l'inscription / landing. */
export const SIGNUP_CLASSIC_PRICING = CLASSIC_PRICING;
export const SIGNUP_DURATIONS = SIGNUP_CLASSIC_PRICING.map((p) => p.months);

export const CLASSIC_MONTHLY_REF = 20_000;
/** Plan test NotchPay (DEBUG) — 100 FCFA */
export const SANDBOX_PRICE = 100;
export const PLAN_SANDBOX = 'sandbox';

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
    label: 'FCFA (Cameroun)',
    tip: 'Cameroun',
    unit: 'FCFA',
    locale: 'fr-FR',
    prices: {
      classic_1: 20_000,
      classic_3: 54_000,
      classic_6: 96_000,
      classic_9: 135_000,
      classic_12: 120_000,
      sandbox: SANDBOX_PRICE,
      // legacy aliases (loyalty → classic 1 mois)
      monthly_classic: 20_000,
      monthly_loyalty: 20_000,
      annual_standard: 120_000,
    },
  },
];

export const COUNTRY_TO_CURRENCY = {
  CM: 'XAF',
  CF: 'XAF',
  TD: 'XAF',
  CG: 'XAF',
  GQ: 'XAF',
  GA: 'XAF',
};

export const DEFAULT_CURRENCY = 'XAF';

export function getCurrency(code) {
  return CURRENCIES.find((c) => c.code === code) || CURRENCIES[0];
}

export function getClassicRow(months) {
  return (
    CLASSIC_PRICING.find((p) => p.months === months)
    || CLASSIC_PRICING.find((p) => p.months === 3)
    || CLASSIC_PRICING[0]
  );
}

export function getPlanPrice(planId, currencyCode = 'XAF') {
  const cur = getCurrency(currencyCode);
  if (planId?.startsWith?.('classic_')) {
    const months = Number(planId.split('_')[1]);
    return getClassicRow(months).price;
  }
  if (planId === 'loyalty' || planId === 'monthly_loyalty') return CLASSIC_MONTHLY_REF;
  if (planId === 'sandbox') return SANDBOX_PRICE;
  if (planId === 'classic' || planId === 'monthly_classic') return CLASSIC_MONTHLY_REF;
  if (planId === 'annual_standard') return 120_000;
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
