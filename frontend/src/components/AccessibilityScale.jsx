import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ALargeSmall } from 'lucide-react';
import { UI_SCALES, useUiScale } from '../context/UiScaleContext';
import './AccessibilityScale.css';

/**
 * Text-size control for the whole platform (persisted).
 * Place next to logout in school / superadmin sidebars.
 */
export default function AccessibilityScale({ className = '' }) {
  const { t } = useTranslation();
  const { scaleId, setScaleId } = useUiScale();
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const onDoc = (e) => {
      if (rootRef.current && !rootRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onDoc);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDoc);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  const labels = {
    normal: t('common.a11yScaleNormal'),
    large: t('common.a11yScaleLarge'),
    xlarge: t('common.a11yScaleXLarge'),
  };

  return (
    <div className={`a11y-scale ${className}`.trim()} ref={rootRef}>
      <button
        type="button"
        className="a11y-scale-btn"
        aria-expanded={open}
        aria-haspopup="listbox"
        aria-label={t('common.a11yScale')}
        title={t('common.a11yScale')}
        onClick={() => setOpen((v) => !v)}
      >
        <ALargeSmall size={16} aria-hidden="true" />
        <span>{t('common.a11yScaleShort')}</span>
      </button>

      {open ? (
        <div className="a11y-scale-panel" role="listbox" aria-label={t('common.a11yScale')}>
          <p className="a11y-scale-lede">{t('common.a11yScaleHint')}</p>
          {UI_SCALES.map((s) => (
            <button
              key={s.id}
              type="button"
              role="option"
              aria-selected={scaleId === s.id}
              className={`a11y-scale-option${scaleId === s.id ? ' is-active' : ''}`}
              onClick={() => {
                setScaleId(s.id);
                setOpen(false);
              }}
            >
              <span className="a11y-scale-option-label">{labels[s.id]}</span>
              <span className="a11y-scale-option-sample" data-preview={s.id}>
                Aa
              </span>
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}
