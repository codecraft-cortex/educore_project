import React from 'react';
import { LANGUAGES } from '../data/languages';
import './LanguageSelector.css';

/**
 * Compact FR / EN picker.
 * Local languages intentionally omitted until participatory translation.
 */
export default function LanguageSelector({
  value,
  onChange,
  className = '',
  label = 'Langue',
  compact = false,
}) {
  return (
    <div
      className={`lang-sel${compact ? ' lang-sel--compact' : ''} ${className}`.trim()}
      role="group"
      aria-label={label}
    >
      {!compact ? <p className="lang-sel-label">{label}</p> : null}
      <div className="lang-sel-row">
        {LANGUAGES.map((lang) => {
          const active = lang.code === value;
          return (
            <button
              key={lang.code}
              type="button"
              className={`lang-bubble${active ? ' is-active' : ''}`}
              aria-pressed={active}
              title={`${lang.nativeLabel} — ${lang.tip}`}
              onClick={() => onChange?.(lang.code)}
            >
              <span className="lang-bubble-code">{lang.code.toUpperCase()}</span>
              {!compact ? (
                <span className="lang-bubble-tip">{lang.tip}</span>
              ) : null}
            </button>
          );
        })}
      </div>
    </div>
  );
}
