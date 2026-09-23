/** Shared display helpers */

import { getCurrency } from '../data/currencies';

export function formatMoney(value, { suffix = ' FCFA' } = {}) {
  const n = Number(value);
  if (!Number.isFinite(n)) return `—${suffix}`;
  return `${new Intl.NumberFormat('fr-FR').format(Math.round(n))}${suffix}`;
}

/** Split amount + unit for pricing UI (hero / cards). */
export function formatPlanAmountParts(value, currencyCode = 'XAF') {
  const n = Number(value);
  const cur = getCurrency(currencyCode);
  const unit = cur?.unit || 'FCFA';
  if (!Number.isFinite(n)) return { amount: '—', unit };

  if (currencyCode === 'USD') {
    return {
      amount: new Intl.NumberFormat('en-US').format(Math.round(n)),
      unit: '$',
      prefix: true,
    };
  }
  if (currencyCode === 'NGN') {
    return {
      amount: new Intl.NumberFormat('en-NG').format(Math.round(n)),
      unit: '₦',
      prefix: true,
    };
  }
  if (currencyCode === 'GHS') {
    return {
      amount: new Intl.NumberFormat('en-GH').format(Math.round(n)),
      unit: 'GH₵',
      prefix: true,
    };
  }
  return {
    amount: new Intl.NumberFormat(cur?.locale || 'fr-FR').format(Math.round(n)),
    unit: 'FCFA',
    prefix: false,
  };
}

/** Full price string for a plan in the selected currency. */
export function formatPlanPrice(value, currencyCode = 'XAF') {
  const { amount, unit, prefix } = formatPlanAmountParts(value, currencyCode);
  if (amount === '—') return '—';
  return prefix ? `${unit}${amount}` : `${amount} ${unit}`;
}

export function formatCompactMoney(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return '—';
  if (Math.abs(n) >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (Math.abs(n) >= 1_000) return `${Math.round(n / 1_000)}K`;
  return String(Math.round(n));
}

/** Map i18n language code to Intl locale (fr → fr-FR, en → en-GB). */
export function dateLocaleFromI18n(lang) {
  return lang?.startsWith('en') ? 'en-GB' : 'fr-FR';
}

export function formatDate(value, locale = 'fr-FR') {
  if (!value) return '—';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleDateString(locale, {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

/** Local calendar date as YYYY-MM-DD (avoids UTC shift from toISOString). */
export function toLocalDateString(d = new Date()) {
  const dt = d instanceof Date ? d : new Date(d);
  if (Number.isNaN(dt.getTime())) return '';
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, '0');
  const day = String(dt.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

/**
 * Extract a human-readable error from an axios error (incl. blob JSON responses).
 */
export async function readApiError(err, fallback = 'Une erreur est survenue.') {
  const data = err?.response?.data;
  if (!data) return err?.message || fallback;
  if (typeof data === 'string' && data.trim()) return data;
  if (data instanceof Blob) {
    try {
      const text = await data.text();
      try {
        const json = JSON.parse(text);
        return (
          json.error
          || json.detail
          || (Array.isArray(json.non_field_errors) && json.non_field_errors[0])
          || text
          || fallback
        );
      } catch {
        return text || fallback;
      }
    } catch {
      return fallback;
    }
  }
  if (typeof data === 'object') {
    return (
      data.error
      || data.detail
      || (Array.isArray(data.non_field_errors) && data.non_field_errors[0])
      || (typeof data.message === 'string' && data.message)
      || fallback
    );
  }
  return fallback;
}
