import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { clearStaleServiceWorkers } from './utils/clearStaleServiceWorkers'
import { initPostHog } from './services/posthog'
import './i18n'
import './index.css'
import App from './App.jsx'

// Initialisation analytics PostHog
initPostHog()

// Annule d’éventuelles overrides de charte école (personnalisation retirée)
;(() => {
  const root = document.documentElement
  ;[
    '--c-primary', '--c-primary-dark', '--c-primary-light',
    '--c-brand', '--c-brand-dark', '--c-brand-light', '--c-brand-glow',
    '--c-secondary', '--c-secondary-dark', '--c-secondary-light',
    '--c-accent-dashboard', '--text-accent',
    '--primary', '--primary-hover', '--secondary',
  ].forEach((prop) => root.style.removeProperty(prop))
})()

// Ne jamais bloquer le premier rendu sur le nettoyage SW
void clearStaleServiceWorkers({ force: import.meta.env.DEV })

const rootEl = document.getElementById('root')
createRoot(rootEl).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
