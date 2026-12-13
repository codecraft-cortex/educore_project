import { describe, expect, it } from 'vitest';
import {
  ANNUAL_PROMO_PRICE,
  CLASSIC_MONTHLY_REF,
  CLASSIC_PRICING,
  SIGNUP_DURATIONS,
  currencyFromCountry,
  getClassicRow,
  getPlanPrice,
} from '../currencies';

describe('EduCore official pricing grid', () => {
  it('exposes the 4 official durations (1, 3, 6, 12 months) without 9-month plan', () => {
    expect(SIGNUP_DURATIONS).toEqual([1, 3, 6, 12]);
    expect(CLASSIC_PRICING.map((r) => r.price)).toEqual([10_000, 27_000, 48_000, 84_000]);
    expect(CLASSIC_MONTHLY_REF).toBe(10_000);
    expect(ANNUAL_PROMO_PRICE).toBe(70_000);
  });

  it('resolves plan prices and legacy aliases consistently', () => {
    expect(getPlanPrice('classic_1')).toBe(10_000);
    expect(getPlanPrice('classic_3')).toBe(27_000);
    expect(getPlanPrice('classic_6')).toBe(48_000);
    expect(getPlanPrice('classic_12')).toBe(84_000);
    expect(getPlanPrice('annual_standard')).toBe(84_000);
    expect(getPlanPrice('monthly_classic')).toBe(10_000);
    expect(getPlanPrice('monthly_loyalty')).toBe(10_000);
    expect(getPlanPrice('sandbox')).toBe(100);
  });

  it('falls back to 3-month row for unknown durations and defaults CEMAC countries to XAF', () => {
    expect(getClassicRow(9).months).toBe(3);
    expect(currencyFromCountry('CM')).toBe('XAF');
    expect(currencyFromCountry('GA')).toBe('XAF');
    expect(currencyFromCountry('')).toBe('XAF');
  });
});
