import { useCallback, useEffect, useState } from 'react';
import {
  DEFAULT_CURRENCY,
  currencyFromCountry,
  getCurrency,
  readStoredCurrency,
  writeStoredCurrency,
} from '../data/currencies';

/**
 * Persisted currency preference (local storage only — no external IP tracking).
 */
export function useCurrencyPreference() {
  const [code, setCode] = useState(() => readStoredCurrency() || DEFAULT_CURRENCY || 'XAF');
  const [ready, setReady] = useState(true);

  useEffect(() => {
    const stored = readStoredCurrency();
    if (stored) {
      setCode(stored);
    } else {
      const fallback = DEFAULT_CURRENCY || 'XAF';
      setCode(fallback);
      writeStoredCurrency(fallback);
    }
    setReady(true);
  }, []);

  const setCurrency = useCallback((next) => {
    const cur = getCurrency(next);
    if (!cur) return;
    setCode(cur.code);
    writeStoredCurrency(cur.code);
  }, []);

  return {
    currencyCode: code,
    currency: getCurrency(code),
    setCurrency,
    ready,
  };
}
