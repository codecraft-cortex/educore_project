import { describe, expect, it } from 'vitest';
import {
  dateLocaleFromI18n,
  formatCompactMoney,
  formatDate,
  formatMoney,
  formatPlanAmountParts,
  formatPlanPrice,
  readApiError,
  toLocalDateString,
} from '../format';

describe('format utilities', () => {
  it('formats FCFA amounts cleanly and handles non-finite input', () => {
    expect(formatMoney(84000)).toMatch(/84[\s\u00a0\u202f]000 FCFA/);
    expect(formatMoney(0)).toBe('0 FCFA');
    expect(formatMoney('invalid')).toBe('— FCFA');
  });

  it('formats compact money for KPI tiles', () => {
    expect(formatCompactMoney(0)).toBe('0');
    expect(formatCompactMoney(84000)).toBe('84K');
    expect(formatCompactMoney(1_850_000)).toBe('1.9M');
    expect(formatCompactMoney(NaN)).toBe('—');
  });

  it('formats plan prices across currencies', () => {
    expect(formatPlanAmountParts(70000, 'XAF').unit).toBe('FCFA');
    expect(formatPlanPrice(100, 'USD')).toBe('$100');
    expect(formatPlanPrice('bad', 'XAF')).toBe('—');
  });

  it('maps i18n language codes to Intl date locales', () => {
    expect(dateLocaleFromI18n('en')).toBe('en-GB');
    expect(dateLocaleFromI18n('en-US')).toBe('en-GB');
    expect(dateLocaleFromI18n('fr')).toBe('fr-FR');
    expect(dateLocaleFromI18n(undefined)).toBe('fr-FR');
  });

  it('formats dates and local YYYY-MM-DD strings safely', () => {
    expect(formatDate(null)).toBe('—');
    expect(toLocalDateString(new Date(2026, 11, 7))).toBe('2026-12-07');
    expect(toLocalDateString('not-a-date')).toBe('');
  });

  it('extracts human-readable messages from axios errors', async () => {
    expect(await readApiError({ response: { data: { error: 'Quota dépassé' } } })).toBe('Quota dépassé');
    expect(await readApiError({ response: { data: { detail: 'Non autorisé' } } })).toBe('Non autorisé');
    expect(await readApiError({ message: 'Network Error' })).toBe('Network Error');
    expect(await readApiError(null, 'Fallback')).toBe('Fallback');
  });
});
