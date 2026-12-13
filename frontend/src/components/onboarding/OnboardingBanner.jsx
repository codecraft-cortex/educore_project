import React, { useMemo, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Sparkles, CheckCircle2, ChevronRight, X, HelpCircle } from 'lucide-react';
import { ONBOARDING_STEPS, useOnboardingStore } from '../../stores/useOnboardingStore';
import './OnboardingBanner.css';

export default function OnboardingBanner({ effectiveRole = 'admin' }) {
  const { i18n } = useTranslation();
  const location = useLocation();
  const isEn = i18n.language?.startsWith('en');

  const {
    completedSteps,
    markCompleted,
    setIsOpen,
  } = useOnboardingStore();

  const [dismissedLocally, setDismissedLocally] = useState(false);

  // Trouver l'étape correspondant au chemin actuel
  const currentStep = useMemo(() => {
    const path = location.pathname;
    return ONBOARDING_STEPS.find((s) => {
      if (s.path.startsWith(path) || path.startsWith(s.path.split('?')[0])) {
        if (!s.roles || s.roles.includes(effectiveRole)) {
          return true;
        }
      }
      return false;
    });
  }, [location.pathname, effectiveRole]);

  if (!currentStep || completedSteps.includes(currentStep.id) || dismissedLocally) {
    return null;
  }

  return (
    <aside className="onb-banner" aria-label={isEn ? 'Guided Tour' : 'Guide d’utilisation'}>
      <div className="onb-banner-inner">
        <div className="onb-banner-icon">
          <Sparkles size={16} />
        </div>
        <div className="onb-banner-text">
          <span className="onb-banner-badge">
            {isEn ? 'Quick Guide' : 'Guide Étape'}
          </span>
          <strong className="onb-banner-title">
            {isEn ? currentStep.titleEn : currentStep.titleFr}
          </strong>
          <span className="onb-banner-sep">—</span>
          <span className="onb-banner-desc">
            {isEn ? currentStep.descEn : currentStep.descFr}
          </span>
        </div>
        <div className="onb-banner-actions">
          <button
            type="button"
            className="onb-banner-btn onb-banner-btn-done"
            onClick={() => markCompleted(currentStep.id)}
            title={isEn ? 'Mark this step as completed' : 'Marquer cette étape comme terminée'}
          >
            <CheckCircle2 size={15} />
            <span>{isEn ? 'Done' : 'Marquer comme fait'}</span>
          </button>
          <button
            type="button"
            className="onb-banner-btn onb-banner-btn-guide"
            onClick={() => setIsOpen(true)}
          >
            <span>{isEn ? 'All steps' : 'Toutes les étapes'}</span>
            <ChevronRight size={14} />
          </button>
          <button
            type="button"
            className="onb-banner-dismiss"
            onClick={() => setDismissedLocally(true)}
            aria-label={isEn ? 'Dismiss' : 'Masquer'}
          >
            <X size={15} />
          </button>
        </div>
      </div>
    </aside>
  );
}
