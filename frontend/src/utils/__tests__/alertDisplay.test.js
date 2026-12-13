import { describe, expect, it } from 'vitest';
import { translateAlert } from '../alertDisplay';

const mockT = (key, opts = {}) => {
  const params = Object.entries(opts)
    .filter(([k]) => k !== 'defaultValue')
    .map(([k, v]) => `${k}=${v}`)
    .join(',');
  return params ? `${key}(${params})` : key;
};

describe('translateAlert', () => {
  it('handles null/empty alert safely', () => {
    expect(translateAlert(null, mockT)).toEqual({ title: '', message: '' });
  });

  it('extracts count and debt amount for UNPAID_STUDENTS', () => {
    const res = translateAlert(
      { code: 'UNPAID_STUDENTS', title: '12 élèves impayés', message: 'Total estimé : 450 000 FCFA' },
      mockT,
    );
    expect(res.title).toContain('count=12');
    expect(res.message).toContain('amount=450 000 FCFA');
  });

  it('extracts days for SUBSCRIPTION_EXPIRING and SUBSCRIPTION_GRACE', () => {
    const exp = translateAlert({ code: 'SUBSCRIPTION_EXPIRING', title: 'Expire dans 5 jours', message: '' }, mockT);
    expect(exp.title).toContain('days=5');

    const grace = translateAlert({ code: 'SUBSCRIPTION_GRACE', title: '3 jours de grâce', message: '' }, mockT);
    expect(grace.title).toContain('days=3');
  });

  it('extracts teacher name and counts for ACTIVITY_NOTES and ACTIVITY_ATTENDANCE', () => {
    const notes = translateAlert(
      { code: 'ACTIVITY_NOTES', title: 'Notes saisies par Jean Mbarga', message: '24 note(s) — Trimestre 1' },
      mockT,
    );
    expect(notes.title).toContain('user=Jean Mbarga');
    expect(notes.message).toContain('count=24');
    expect(notes.message).toContain('period=Trimestre 1');

    const att = translateAlert(
      { code: 'ACTIVITY_ATTENDANCE', title: 'Pointage de présence par Claire', message: '3 appel(s) — 6ème A' },
      mockT,
    );
    expect(att.title).toContain('user=Claire');
    expect(att.message).toContain('count=3');
  });

  it('returns raw title and message for unknown alert codes', () => {
    expect(translateAlert({ code: 'CUSTOM', title: 'Hello', message: 'World' }, mockT)).toEqual({
      title: 'Hello',
      message: 'World',
    });
  });
});
