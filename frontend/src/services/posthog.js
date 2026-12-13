import posthog from 'posthog-js';

const POSTHOG_KEY = import.meta.env.VITE_POSTHOG_KEY;
const POSTHOG_HOST = import.meta.env.VITE_POSTHOG_HOST || 'https://eu.i.posthog.com';

export function initPostHog() {
  if (typeof window === 'undefined') return;

  // Si aucune clé d'environnement n'est fournie, PostHog reste inerte en mode dev
  if (!POSTHOG_KEY) {
    if (import.meta.env.DEV) {
      console.info('[PostHog] Prêt pour la production (définir VITE_POSTHOG_KEY dans .env pour activer le tracking). Project ID: 772512');
    }
    return;
  }

  posthog.init(POSTHOG_KEY, {
    api_host: POSTHOG_HOST,
    autocapture: true,
    capture_pageview: true,
    capture_pageleave: true,
    // Respect strict de la vie privée des élèves et enseignants (RGPD)
    mask_all_element_attributes: true,
    mask_all_text: false,
    session_recording: {
      maskAllInputs: true,
      maskInputOptions: {
        password: true,
        color: false,
        date: false,
        'datetime-local': false,
        email: true,
        month: false,
        number: false,
        range: false,
        search: false,
        tel: true,
        text: false,
        time: false,
        url: false,
        week: false,
      },
    },
    loaded: (ph) => {
      if (import.meta.env.DEV) ph.debug();
    },
  });
}

export { posthog };
