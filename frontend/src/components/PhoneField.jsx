import React, { useEffect, useState } from 'react';
import {
  defaultCountryForCurrency,
  formatNationalNumber,
  nationalFromE164,
  toE164,
} from '../data/phoneCountries';

/**
 * Indicatif fixe (Cameroun +237 pour XAF) + numéro formaté localement.
 * `value` / `onChange` use E.164 (+237670111222).
 */
export default function PhoneField({
  currencyCode,
  value = '',
  onChange,
  label,
  id = 'phone',
  autoComplete = 'tel-national',
  className = '',
}) {
  const country = defaultCountryForCurrency(currencyCode);
  const [national, setNational] = useState(() =>
    nationalFromE164(value, country),
  );

  // Prefill / sync when parent provides a different E.164 value
  useEffect(() => {
    if (!value) return;
    const current = toE164(country.dial, national);
    if (current === value) return;
    setNational(nationalFromE164(value, country));
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only react to external value
  }, [value, country.dial]);

  // Sync outward E.164 when national digits change
  useEffect(() => {
    const e164 = toE164(country.dial, national);
    if (e164 !== (value || '')) {
      onChange?.(e164);
    }
    // intentionally omit value/onChange to avoid loops from parent
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [national, country.dial]);

  const handleNational = (raw) => {
    setNational(formatNationalNumber(raw, country));
  };

  const maxDigits = (country.groups || []).reduce((a, b) => a + b, 9);
  const placeholder = formatNationalNumber('0'.repeat(maxDigits), country);
  const dialAria = label ? `${label} — indicatif` : 'Indicatif pays';

  return (
    <label className={`rg-field ${className}`.trim()} htmlFor={id}>
      {label ? <span>{label}</span> : null}
      <div className="rg-phone is-fixed-dial">
        <span className="rg-phone-dial is-static" aria-label={dialAria}>
          +{country.dial}
        </span>
        <input
          id={id}
          type="tel"
          inputMode="numeric"
          autoComplete={autoComplete}
          className="rg-phone-national"
          value={national}
          onChange={(e) => handleNational(e.target.value)}
          placeholder={placeholder}
        />
      </div>
    </label>
  );
}
