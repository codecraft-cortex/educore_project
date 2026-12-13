import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { X, Sparkles, ChevronDown, ChevronUp } from 'lucide-react';
import './EarlySlotsModal.css';

/**
 * Bannière / Pastille flottante ergonomique pour l'offre Early Adopter (20 premières écoles).
 * Conçue pour être toujours visible et accessible même après fermeture/réduction,
 * et réapparaissant toujours au rechargement de la page.
 */
export default function EarlySlotsModal({
  remaining,
  total = 20,
  promoPrice,
  pollMs = 30000,
  onRefresh,
}) {
  const { t } = useTranslation();
  // Ne persiste PAS de fermeture permanente dans sessionStorage afin que l'offre
  // soit toujours présente et visible au chargement/rafraîchissement de la page
  const [minimized, setMinimized] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    if (!onRefresh || typeof remaining !== 'number' || remaining <= 0) {
      return undefined;
    }
    const id = window.setInterval(() => {
      onRefresh();
    }, pollMs);
    return () => window.clearInterval(id);
  }, [onRefresh, pollMs, remaining]);

  if (typeof remaining !== 'number' || remaining <= 0) {
    return null;
  }

  const urgent = remaining <= 5;

  const handleClose = (e) => {
    e?.stopPropagation();
    if (!minimized) {
      // Premier clic sur X : réduit en pastille discrète
      setMinimized(true);
    } else {
      // Deuxième clic : replie en bulle flottante dorée (toujours accessible)
      setCollapsed(true);
    }
  };

  const handleExpand = (e) => {
    e?.stopPropagation();
    setCollapsed(false);
    setMinimized(false);
  };

  const formattedPrice = promoPrice
    ? new Intl.NumberFormat('fr-FR').format(promoPrice)
    : '70 000';

  // 1. État Replié (Bulle flottante compacte) : ne masque rien mais reste toujours cliquable
  if (collapsed) {
    return (
      <aside
        className={`early-slots-bubble${urgent ? ' is-urgent' : ''}`}
        role="button"
        tabIndex={0}
        onClick={handleExpand}
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') handleExpand(e); }}
        aria-label="Afficher l'offre de lancement"
        title="Offre 20 premières écoles : 70 000 FCFA"
      >
        <Sparkles size={17} className="early-slots-bubble-spark" />
        <span className="early-slots-bubble-badge">{remaining}</span>
      </aside>
    );
  }

  // 2. État Réduit (Pastille pilule élégante)
  if (minimized) {
    return (
      <aside
        className={`early-slots-pill${urgent ? ' is-urgent' : ''}`}
        role="region"
        aria-label={t('landing.earlyModalTitle')}
        onClick={handleExpand}
      >
        <span className="early-slots-pill-icon" aria-hidden="true">
          <Sparkles size={14} />
        </span>
        <span className="early-slots-pill-text">
          <strong>{remaining} places</strong> promo restantes ({formattedPrice} FCFA)
        </span>
        <button
          type="button"
          className="early-slots-pill-expand"
          onClick={handleExpand}
          aria-label="Agrandir l'alerte"
          title="Agrandir"
        >
          <ChevronUp size={14} />
        </button>
        <button
          type="button"
          className="early-slots-pill-close"
          onClick={handleClose}
          aria-label={t('common.close')}
          title="Réduire en icône"
        >
          <X size={13} />
        </button>
      </aside>
    );
  }

  // 3. État Déplié (Bannière complète non-intrusive en bas à gauche)
  return (
    <aside
      className={`early-slots-modal${urgent ? ' is-urgent' : ''}`}
      role="dialog"
      aria-live="polite"
      aria-label={t('landing.earlyModalTitle')}
    >
      <div className="early-slots-modal-bar">
        <div className="early-slots-modal-icon" aria-hidden="true">
          <Sparkles size={16} />
        </div>
        <div className="early-slots-modal-content">
          <div className="early-slots-modal-line1">
            <span className="early-slots-badge">{t('landing.earlyModalKicker')}</span>
            <span className="early-slots-count">
              <strong>{remaining}</strong> / {total} {t('slots.remainingUnit', { count: remaining })}
            </span>
          </div>
          <p className="early-slots-modal-sub">
            {t('landing.earlyModalNote', {
              remaining,
              total,
              price: formattedPrice,
            })}
          </p>
        </div>
        <div className="early-slots-actions">
          <Link
            to="/register?months=12&promo=1"
            className="early-slots-cta"
          >
            {t('landing.earlyModalCta')}
          </Link>
          <button
            type="button"
            className="early-slots-btn-icon"
            onClick={() => setMinimized(true)}
            aria-label="Réduire"
            title="Réduire en pastille"
          >
            <ChevronDown size={14} />
          </button>
          <button
            type="button"
            className="early-slots-btn-icon"
            onClick={handleClose}
            aria-label={t('common.close')}
            title="Réduire"
          >
            <X size={14} />
          </button>
        </div>
      </div>
    </aside>
  );
}
