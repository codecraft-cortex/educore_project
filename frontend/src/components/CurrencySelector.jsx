import React from 'react';
import { CURRENCIES } from '../data/currencies';
import './CurrencySelector.css';

/**
 * Bubble-style currency picker for Africa pricing.
 * Controlled: pass `value` + `onChange`.
 */
export default function CurrencySelector({
  value,
  onChange,
  className = '',
  label = 'Devise',
}) {
  return (
    <div className={`cur-sel ${className}`.trim()} role="group" aria-label={label}>
      <p className="cur-sel-label">{label}</p>
      <div className="cur-sel-row">
        {CURRENCIES.map((cur) => {
          const active = cur.code === value;
          return (
            <button
              key={cur.code}
              type="button"
              className={`cur-bubble${active ? ' is-active' : ''}`}
              aria-pressed={active}
              title={`${cur.label} — ${cur.tip}`}
              onClick={() => onChange?.(cur.code)}
            >
              <span className="cur-bubble-code">{cur.code}</span>
              <span className="cur-bubble-tip">{cur.label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
