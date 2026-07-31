import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  DEFAULT_LANGUAGE,
  getLanguage,
  languageFromCountry,
  readStoredLanguage,
  writeStoredLanguage,
} from '../data/languages';

/**
 * Persisted UI language (fr | en) with optional IP-based default.
 * Local languages are out of scope — only LANGUAGES codes apply.
 */
export function useLanguagePreference() {
  const { i18n } = useTranslation();
  const [code, setCode] = useState(
    () => readStoredLanguage() || i18n.language || DEFAULT_LANGUAGE,
  );
  const [ready, setReady] = useState(() => Boolean(readStoredLanguage()));

  useEffect(() => {
    if (readStoredLanguage()) {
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
        const already = readStoredLanguage();
        if (already) {
          setCode(already);
          void i18n.changeLanguage(already);
          return;
        }
        const detected = languageFromCountry(data?.country_code);
        setCode(detected);
        writeStoredLanguage(detected);
        void i18n.changeLanguage(detected);
      } catch {
        if (!cancelled) {
          const already = readStoredLanguage();
          if (already) {
            setCode(already);
            void i18n.changeLanguage(already);
          } else {
            setCode(DEFAULT_LANGUAGE);
            writeStoredLanguage(DEFAULT_LANGUAGE);
            void i18n.changeLanguage(DEFAULT_LANGUAGE);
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

  const setLanguage = useCallback(
    (next) => {
      const lang = getLanguage(next);
      if (!lang) return;
      setCode(lang.code);
      writeStoredLanguage(lang.code);
      void i18n.changeLanguage(lang.code);
    },
    [i18n],
  );

  return {
    languageCode: code,
    language: getLanguage(code),
    setLanguage,
    ready,
  };
}
