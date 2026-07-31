import React from 'react';
import { useTranslation } from 'react-i18next';
import './EarlySlotsBanner.css';

const TOTAL = 20;

/**
 * Shows remaining early-adopter places (first 20 schools).
 */
export default function EarlySlotsBanner({ slotsLeft, className = '' }) {
  const { t } = useTranslation();

  if (typeof slotsLeft !== 'number') return null;

  const left = Math.max(0, slotsLeft);
  const filled = TOTAL - left;
  const pct = Math.min(100, Math.round((filled / TOTAL) * 100));
  const soldOut = left === 0;
  const urgent = !soldOut && left <= 5;

  return (
    <div
      className={`slots-banner${soldOut ? ' is-soldout' : ''}${
        urgent ? ' is-urgent' : ''
      } ${className}`.trim()}
      role="status"
    >
      <div className="slots-banner-top">
        <span className="slots-banner-label">
          {soldOut ? t('slots.labelSoldOut') : t('slots.labelOpen')}
        </span>
        <span className="slots-banner-count">
          {soldOut ? (
            t('slots.complete')
          ) : (
            <>
              <strong>{left}</strong>
              <span> {t('slots.remainingUnit', { count: left })}</span>
            </>
          )}
        </span>
      </div>
      <div
        className="slots-banner-bar"
        aria-hidden="true"
        title={t('slots.barTitle', { filled, total: TOTAL })}
      >
        <span className="slots-banner-fill" style={{ width: `${pct}%` }} />
      </div>
      <p className="slots-banner-note">
        {soldOut
          ? t('slots.noteSoldOut')
          : t('slots.noteOpen', { filled, total: TOTAL })}
      </p>
    </div>
  );
}
