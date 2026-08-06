import { useTranslation } from 'react-i18next';
import {
  CLASSIC_PRICING,
  SANDBOX_PRICE,
  SIGNUP_CLASSIC_PRICING,
} from '../data/currencies';
import './PricingSelector.css';

function formatFcfa(n, locale = 'fr-FR') {
  return `${Number(n).toLocaleString(locale)} FCFA`;
}

/**
 * Sélecteur durée Classique + plan test (sandbox).
 * @param {{
 *   selectedMonths: number,
 *   onSelectMonths: (m: number) => void,
 *   offer?: 'classic' | 'sandbox',
 *   onOfferChange?: (o: 'classic' | 'sandbox') => void,
 *   showSandbox?: boolean,
 *   isFirstSubscription?: boolean,
 *   allowMonthlyClassic?: boolean,
 *   className?: string,
 * }} props
 */
export default function PricingSelector({
  selectedMonths = 3,
  onSelectMonths,
  offer = 'classic',
  onOfferChange,
  showSandbox = false,
  isFirstSubscription = true,
  allowMonthlyClassic = false,
  className = '',
}) {
  const { t, i18n } = useTranslation();
  const locale = i18n.language?.startsWith('en') ? 'en-US' : 'fr-FR';
  const money = (n) => formatFcfa(n, locale);

  const durationOptions = allowMonthlyClassic
    ? CLASSIC_PRICING
    : SIGNUP_CLASSIC_PRICING;
  const current =
    durationOptions.find((p) => p.months === selectedMonths)
    || durationOptions.find((p) => p.months === 3)
    || durationOptions[0];
  const isSandbox = showSandbox && offer === 'sandbox';
  const payAmount = isSandbox ? SANDBOX_PRICE : current.price;

  return (
    <div className={`px-sel ${className}`.trim()}>
      {showSandbox ? (
        <div
          className="px-sel-offers"
          role="tablist"
          aria-label={t('pricingSelector.offerType')}
        >
          <button
            type="button"
            role="tab"
            aria-selected={offer === 'classic'}
            className={`px-sel-offer${offer === 'classic' ? ' is-active' : ''}`}
            onClick={() => onOfferChange?.('classic')}
          >
            {t('pricingSelector.offerClassic')}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={offer === 'sandbox'}
            className={`px-sel-offer px-sel-offer-test${offer === 'sandbox' ? ' is-active' : ''}`}
            onClick={() => onOfferChange?.('sandbox')}
          >
            {t('pricingSelector.offerSandbox')}
          </button>
        </div>
      ) : null}

      {!isSandbox ? (
        <div className="px-sel-bubbles" role="listbox" aria-label={t('pricingSelector.duration')}>
          {durationOptions.map((p) => (
            <button
              key={p.months}
              type="button"
              role="option"
              aria-selected={selectedMonths === p.months}
              className={`px-sel-bubble${selectedMonths === p.months ? ' is-active' : ''}`}
              onClick={() => onSelectMonths(p.months)}
            >
              <span className="px-sel-bubble-label">
                {t('pricingSelector.months', { count: p.months })}
              </span>
              {p.savingPct > 0 ? (
                <span className="px-sel-bubble-badge">−{p.savingPct}%</span>
              ) : null}
            </button>
          ))}
        </div>
      ) : null}

      <div className="px-sel-details">
        <p className="px-sel-total">
          <strong>{t('pricingSelector.totalPrice')}</strong> {money(payAmount)}
        </p>
        {!isSandbox && current.saving > 0 ? (
          <p className="px-sel-saving">
            {t('pricingSelector.youSave', { amount: money(current.saving) })}
            {current.months > 1
              ? ` ${t('pricingSelector.equivPerMonth', {
                amount: money(current.price / current.months),
              })}`
              : ''}
          </p>
        ) : null}
        {isSandbox ? (
          <p className="px-sel-hint px-sel-hint-test">
            {t('pricingSelector.sandboxHint')}
          </p>
        ) : null}
        {isFirstSubscription && !isSandbox ? (
          <p className="px-sel-promo">{t('pricingSelector.firstSubPromo')}</p>
        ) : null}
        {!isFirstSubscription && !isSandbox ? (
          <p className="px-sel-hint">{t('pricingSelector.renewalNoWelcome')}</p>
        ) : null}
        {!isSandbox ? (
          <p className="px-sel-terms">{t('pricingSelector.noEarlyRefund')}</p>
        ) : null}
      </div>
    </div>
  );
}

export { formatFcfa };
