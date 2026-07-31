import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import {
  DEFAULT_LANGUAGE,
  getLanguage,
  readStoredLanguage,
} from '../data/languages';
import fr from './locales/fr.json';
import en from './locales/en.json';

const initial = readStoredLanguage() || DEFAULT_LANGUAGE;

void i18n.use(initReactI18next).init({
  resources: {
    fr: { translation: fr },
    en: { translation: en },
  },
  lng: initial,
  fallbackLng: DEFAULT_LANGUAGE,
  supportedLngs: ['fr', 'en'],
  // Local languages paused — non-fr/en codes must not load
  nonExplicitSupportedLngs: false,
  interpolation: { escapeValue: false },
  returnNull: false,
});

function applyDocumentLang(code) {
  const lang = getLanguage(code);
  if (typeof document !== 'undefined') {
    document.documentElement.lang = lang?.code || DEFAULT_LANGUAGE;
  }
}

applyDocumentLang(initial);

i18n.on('languageChanged', (code) => {
  applyDocumentLang(code);
});

export default i18n;
