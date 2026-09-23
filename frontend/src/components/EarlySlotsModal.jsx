import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { X, Sparkles } from 'lucide-react';
import './EarlySlotsModal.css';

const STORAGE_KEY = 'educore:early-slots-modal:dismissed';

/**
 * Modal flottant — places restantes early adopter (20 premières écoles).
 * Disparaît automatiquement quand le quota est atteint.
 */
export default function EarlySlotsModal({
  remaining,
  total = 20,
  promoPrice,
  pollMs = 30000,
  onRefresh,
}) {
  const { t } = useTranslation();
  const [dismissed, setDismissed] = useState(() => {
    try {
      return sessionStorage.getItem(STORAGE_KEY) === '1';
    } catch {
      return false;
    }
  });

  useEffect(() => {
    if (!onRefresh || typeof remaining !== 'number' || remaining <= 0) {
      return undefined;
    }
    const id = window.setInterval(() => {
      onRefresh();
    }, pollMs);
    return () => window.clearInterval(id);
  }, [onRefresh, pollMs, remaining]);

  if (typeof remaining !== 'number' || remaining <= 0 || dismissed) {
    return null;
  }

  const urgent = remaining <= 5;

  const dismiss = () => {
    setDismissed(true);
    try {
      sessionStorage.setItem(STORAGE_KEY, '1');
    } catch {
      /* ignore */
    }
  };

  return (
    <aside
      className={`early-slots-modal${urgent ? ' is-urgent' : ''}`}
      role="dialog"
      aria-live="polite"
      aria-label={t('landing.earlyModalTitle')}
    >
      <button
        type="button"
        className="early-slots-modal-close"
        onClick={dismiss}
        aria-label={t('common.close')}
      >
        <X size={16} />
      </button>
      <div className="early-slots-modal-icon" aria-hidden="true">
        <Sparkles size={18} />
      </div>
      <p className="early-slots-modal-kicker">{t('landing.earlyModalKicker')}</p>
      <p className="early-slots-modal-count">
        {t('landing.earlySlotsLeftShort', { count: remaining })}
      </p>
      <p className="early-slots-modal-note">
        {t('landing.earlyModalNote', {
          remaining,
          total,
          price: promoPrice
            ? new Intl.NumberFormat('fr-FR').format(promoPrice)
            : '100 000',
        })}
      </p>
      <Link
        to="/register?months=12&promo=1"
        className="early-slots-modal-cta"
        onClick={dismiss}
      >
        {t('landing.earlyModalCta')}
      </Link>
    </aside>
  );
}
