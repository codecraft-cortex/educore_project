import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  DEFAULT_LANGUAGE,
  LANGUAGES,
  getLanguage,
  languageFromSchool,
  isLanguageExplicit,
  markLanguageExplicit,
  readStoredLanguage,
  writeStoredLanguage,
} from '../data/languages';
import { useAuth } from '../context/AuthContext';

function normalizeLang(code) {
  const base = String(code || '').split('-')[0].toLowerCase();
  return LANGUAGES.some((l) => l.code === base) ? base : null;
}

function setDjangoLanguageCookie(code) {
  try {
    document.cookie = `django_language=${code};path=/;max-age=31536000;SameSite=Lax`;
  } catch {
    /* ignore */
  }
}

function applyLanguage(i18n, code, setCode) {
  writeStoredLanguage(code);
  setCode(code);
  setDjangoLanguageCookie(code);
  if (normalizeLang(i18n.language) !== code) {
    void i18n.changeLanguage(code);
  }
}

/**
 * Langue UI (fr | en).
 * Avec une école active : langue = système éducatif (en → EN, sinon FR),
 * sauf bascule manuelle explicite pour cette école.
 */
export function useLanguagePreference() {
  const { i18n } = useTranslation();
  const { activeSchool } = useAuth() || {};
  const [code, setCode] = useState(
    () => readStoredLanguage() || normalizeLang(i18n.language) || DEFAULT_LANGUAGE,
  );
  const [ready, setReady] = useState(false);
  const lastSchoolIdRef = useRef(null);

  useEffect(() => {
    const sync = (lng) => {
      const next = normalizeLang(lng) || readStoredLanguage() || DEFAULT_LANGUAGE;
      setCode((prev) => (prev === next ? prev : next));
    };
    sync(i18n.language);
    i18n.on('languageChanged', sync);
    return () => {
      i18n.off('languageChanged', sync);
    };
  }, [i18n]);

  // Forcer la langue de l'école (anglophone=EN, francophone/technique=FR)
  useEffect(() => {
    if (!activeSchool?.id) {
      setReady(true);
      return;
    }

    const schoolId = activeSchool.id;
    const schoolChanged = lastSchoolIdRef.current !== schoolId;
    if (schoolChanged) {
      lastSchoolIdRef.current = schoolId;
      // Changement d'école → repartir de la langue obligatoire de l'école
      markLanguageExplicit(false);
    }

    const schoolLang = languageFromSchool(activeSchool);
    const allowOverride = isLanguageExplicit() && !schoolChanged;
    if (allowOverride) {
      const stored = readStoredLanguage() || schoolLang;
      applyLanguage(i18n, stored, setCode);
      setReady(true);
      return;
    }

    applyLanguage(i18n, schoolLang, setCode);
    setReady(true);
  }, [activeSchool?.id, activeSchool?.education_system, i18n, activeSchool]);

  const setLanguage = useCallback(
    (next) => {
      const lang = getLanguage(next);
      if (!lang) return;
      markLanguageExplicit(true);
      applyLanguage(i18n, lang.code, setCode);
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
