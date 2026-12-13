import { describe, expect, it } from 'vitest';
import fr from '../locales/fr.json';
import en from '../locales/en.json';

describe('FR / EN i18n parity', () => {
  it('contains all top-level namespaces in both FR and EN', () => {
    const frKeys = Object.keys(fr).sort();
    const enKeys = Object.keys(en).sort();
    expect(enKeys).toEqual(frKeys);
  });

  it('keeps critical rollover interpolation placeholders aligned', () => {
    expect(fr.rollover.dispatchStudents).toContain('{{count}}');
    expect(en.rollover.dispatchStudents).toContain('{{count}}');
    expect(fr.rollover.dispatchedStudents).toContain('{{count}}');
    expect(en.rollover.dispatchedStudents).toContain('{{count}}');
    expect(fr.rollover.dispatchedStudents).toContain('{{total}}');
    expect(en.rollover.dispatchedStudents).toContain('{{total}}');
  });
});
