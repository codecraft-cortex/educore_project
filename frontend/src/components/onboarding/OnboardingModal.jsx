import React, { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  X,
  CheckCircle2,
  Circle,
  ArrowRight,
  Sparkles,
  HelpCircle,
  RotateCcw,
  BookOpen,
  Building,
  GraduationCap,
  Users,
  CreditCard,
  ShieldCheck,
  Briefcase,
  History,
  Archive,
} from 'lucide-react';
import { ONBOARDING_STEPS, useOnboardingStore } from '../../stores/useOnboardingStore';
import './OnboardingModal.css';

const ICONS = {
  settings: Building,
  classes: Building,
  subjects: BookOpen,
  students: Users,
  hr: Briefcase,
  timetable: GraduationCap,
  attendance: CheckCircle2,
  academics: GraduationCap,
  finances: CreditCard,
  verification: ShieldCheck,
  accounting: CreditCard,
  stock: Archive,
  exams: GraduationCap,
  archives: Archive,
  settings_audit: History,
};

export default function OnboardingModal({ effectiveRole = 'admin' }) {
  const { i18n } = useTranslation();
  const navigate = useNavigate();
  const isEn = i18n.language?.startsWith('en');

  const {
    isOpen,
    setIsOpen,
    completedSteps,
    toggleStep,
    resetTour,
  } = useOnboardingStore();

  const allowedSteps = useMemo(() => {
    return ONBOARDING_STEPS.filter((step) => {
      if (!step.roles) return true;
      return step.roles.includes(effectiveRole);
    });
  }, [effectiveRole]);

  const completedCount = useMemo(() => {
    return allowedSteps.filter((s) => completedSteps.includes(s.id)).length;
  }, [allowedSteps, completedSteps]);

  const percent = Math.round((completedCount / Math.max(allowedSteps.length, 1)) * 100);

  if (!isOpen) return null;

  return (
    <div className="onb-overlay" onClick={() => setIsOpen(false)}>
      <div
        className="onb-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="onb-title"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="onb-header">
          <div className="onb-header-title">
            <div className="onb-icon-badge">
              <Sparkles size={20} className="onb-sparkle" />
            </div>
            <div>
              <h2 id="onb-title" className="onb-title">
                {isEn ? 'EduCore School Setup & Guide' : 'Guide de Prise en Main EduCore'}
              </h2>
              <p className="onb-subtitle">
                {isEn
                  ? 'Step-by-step checklist to configure and master your school management'
                  : 'Les étapes clés pour configurer et exploiter sereinement votre établissement'}
              </p>
            </div>
          </div>
          <button
            type="button"
            className="onb-close-btn"
            onClick={() => setIsOpen(false)}
            aria-label={isEn ? 'Close' : 'Fermer'}
          >
            <X size={20} />
          </button>
        </header>

        <div className="onb-progress-wrap">
          <div className="onb-progress-meta">
            <span className="onb-progress-label">
              {isEn ? 'Setup Progress' : 'Progression de configuration'}
            </span>
            <span className="onb-progress-pct">
              {completedCount} / {allowedSteps.length} ({percent}%)
            </span>
          </div>
          <div className="onb-progress-track">
            <div
              className="onb-progress-bar"
              style={{ width: `${percent}%` }}
            />
          </div>
        </div>

        <div className="onb-body">
          <ul className="onb-steps-list">
            {allowedSteps.map((step, index) => {
              const isCompleted = completedSteps.includes(step.id);
              const StepIcon = ICONS[step.rubrique] || BookOpen;

              return (
                <li
                  key={step.id}
                  className={`onb-step-item ${isCompleted ? 'is-completed' : ''}`}
                >
                  <button
                    type="button"
                    className="onb-step-check"
                    onClick={() => toggleStep(step.id)}
                    title={isCompleted ? (isEn ? 'Mark as incomplete' : 'Marquer comme non fait') : (isEn ? 'Mark as completed' : 'Marquer comme fait')}
                  >
                    {isCompleted ? (
                      <CheckCircle2 size={22} className="onb-check-done" />
                    ) : (
                      <Circle size={22} className="onb-check-pending" />
                    )}
                  </button>

                  <div className="onb-step-content">
                    <div className="onb-step-head">
                      <span className="onb-step-num">#{index + 1}</span>
                      <StepIcon size={16} className="onb-rubrique-icon" />
                      <h3 className="onb-step-title">
                        {isEn ? step.titleEn : step.titleFr}
                      </h3>
                    </div>
                    <p className="onb-step-desc">
                      {isEn ? step.descEn : step.descFr}
                    </p>
                  </div>

                  <button
                    type="button"
                    className="onb-step-action-btn"
                    onClick={() => {
                      setIsOpen(false);
                      navigate(step.path);
                    }}
                  >
                    <span>{isEn ? 'Open' : 'Accéder'}</span>
                    <ArrowRight size={15} />
                  </button>
                </li>
              );
            })}
          </ul>
        </div>

        <footer className="onb-footer">
          <button
            type="button"
            className="onb-reset-btn"
            onClick={resetTour}
          >
            <RotateCcw size={15} />
            <span>{isEn ? 'Reset Guide' : 'Réinitialiser le guide'}</span>
          </button>
          <button
            type="button"
            className="onb-done-btn"
            onClick={() => setIsOpen(false)}
          >
            {isEn ? 'Continue' : 'Poursuivre mon travail'}
          </button>
        </footer>
      </div>
    </div>
  );
}
