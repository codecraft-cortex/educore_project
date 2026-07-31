import { useCallback, useEffect, useState } from 'react';
import {
  DEFAULT_CURRENCY,
  currencyFromCountry,
  getCurrency,
  readStoredCurrency,
  writeStoredCurrency,
} from '../data/currencies';

/**
 * Persisted currency preference with optional IP-based default.
 * localStorage wins; otherwise detect once, else USD.
 */
export function useCurrencyPreference() {
  // First paint: stored choice, else Cameroon reference (XAF) until geo resolves
  const [code, setCode] = useState(() => readStoredCurrency() || 'XAF');
  const [ready, setReady] = useState(() => Boolean(readStoredCurrency()));

  useEffect(() => {
    if (readStoredCurrency()) {
      setReady(true);
      return undefined;
    }

    let cancelled = false;
    const ctrl = new AbortController();

    (async () => {
      try {
        const res = await fetch('https://ipapi.co/json/', {
          signal: ctrl.signal,
          headers: { Accept: 'application/json' },
        });
        if (!res.ok) throw new Error('geo failed');
        const data = await res.json();
        if (cancelled) return;
        // User / URL may have chosen a currency while geo was in flight
        const already = readStoredCurrency();
        if (already) {
          setCode(already);
          return;
        }
        const detected = currencyFromCountry(data?.country_code);
        setCode(detected);
        writeStoredCurrency(detected);
      } catch {
        if (!cancelled) {
          const already = readStoredCurrency();
          if (already) {
            setCode(already);
          } else {
            setCode(DEFAULT_CURRENCY);
            writeStoredCurrency(DEFAULT_CURRENCY);
          }
        }
      } finally {
        if (!cancelled) setReady(true);
      }
    })();

    return () => {
      cancelled = true;
      ctrl.abort();
    };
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
