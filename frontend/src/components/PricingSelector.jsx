import { useTranslation } from 'react-i18next';
import {
  CLASSIC_MONTHLY_REF,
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
 *   annualPromoPrice?: number | null,
 *   promoLabel?: string | null,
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
  annualPromoPrice = null,
  promoLabel = null,
  className = '',
}) {
  const { t, i18n } = useTranslation();
  const locale = i18n.language?.startsWith('en') ? 'en-US' : 'fr-FR';
  const money = (n) => formatFcfa(n, locale);

  const durationOptions = (allowMonthlyClassic
    ? CLASSIC_PRICING
    : SIGNUP_CLASSIC_PRICING
  ).map((p) => {
    if (p.months === 12 && annualPromoPrice != null) {
      const price = Number(annualPromoPrice);
      const saving = CLASSIC_MONTHLY_REF * 12 - price;
      return {
        ...p,
        price,
        saving,
        savingPct: Math.round((100 * saving) / (CLASSIC_MONTHLY_REF * 12)),
        isPromo: true,
      };
    }
    return { ...p, isPromo: false };
  });
  const current =
    durationOptions.find((p) => p.months === selectedMonths)
    || durationOptions.find((p) => p.months === 3)
    || durationOptions[0];
  const isSandbox = showSandbox && offer === 'sandbox';
  const payAmount = isSandbox ? SANDBOX_PRICE : current.price;
  const showPromoBadge = Boolean(current?.isPromo);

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
              className={`px-sel-bubble${selectedMonths === p.months ? ' is-active' : ''}${
                p.isPromo ? ' is-promo' : ''
              }`}
              onClick={() => onSelectMonths(p.months)}
            >
              <span className="px-sel-bubble-label">
                {t('pricingSelector.months', { count: p.months })}
              </span>
              {p.isPromo ? (
                <span className="px-sel-bubble-badge px-sel-bubble-badge--promo">
                  {t('pricingSelector.promoBadge')}
                </span>
              ) : p.savingPct > 0 ? (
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
        {showPromoBadge ? (
          <p className="px-sel-promo px-sel-promo--referral">
            {promoLabel || t('pricingSelector.referralAnnualPromo', { amount: money(payAmount) })}
          </p>
        ) : null}
        {!isSandbox && current.saving > 0 ? (
          <p className="px-sel-saving">
            {t('pricingSelector.youSave', { amount: money(current.saving) })}
            {current.months > 1
              ? ` ${t('pricingSelector.equivPerMonth', {
                amount: money(Math.round(current.price / current.months)),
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
          <div className="px-sel-welcome-banner">
            <p className="px-sel-promo">
              🎁 {t('pricingSelector.firstSubPromo')}
            </p>
            <p className="px-sel-welcome-detail">
              {current.months} mois payés ➔ <strong>{current.months + 2} mois d&apos;accès</strong> (+2 mois gratuits offerts).
            </p>
          </div>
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
