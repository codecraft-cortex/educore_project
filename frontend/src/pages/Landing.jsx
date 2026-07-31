import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { Mail, Phone, MapPin, Shield, TrendingUp, Users, Cloud } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import MorphingIcon from '../components/MorphingIcon';
import CurrencySelector from '../components/CurrencySelector';
import LanguageSelector from '../components/LanguageSelector';
import EarlySlotsBanner from '../components/EarlySlotsBanner';
import { useCurrencyPreference } from '../hooks/useCurrencyPreference';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { getPlanPrice } from '../data/currencies';
import { formatPlanAmountParts, formatPlanPrice } from '../utils/format';
import './Landing.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const VALUE_ICONS = {
  fiable: Shield,
  efficace: TrendingUp,
  collaboratif: Users,
  accessible: Cloud,
};

function IconWhatsApp({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M17.472 14.382c-.297-.139-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.435 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z" />
    </svg>
  );
}

function IconInstagram({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.85" aria-hidden="true">
      <rect x="3" y="3" width="18" height="18" rx="5" />
      <circle cx="12" cy="12" r="4" />
      <circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none" />
    </svg>
  );
}

function IconLinkedIn({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
    </svg>
  );
}

function IconFacebook({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M24 12.073C24 5.405 18.627 0 12 0S0 5.405 0 12.073C0 18.1 4.388 23.094 10.125 24v-8.437H7.078v-3.49h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.49h-2.796V24C19.612 23.094 24 18.1 24 12.073z" />
    </svg>
  );
}

const VALUES = [
  { id: 'fiable', tone: 'blue' },
  { id: 'efficace', tone: 'green' },
  { id: 'collaboratif', tone: 'violet' },
  { id: 'accessible', tone: 'amber' },
];

const FALLBACK_PLANS = [
  {
    id: 'monthly_classic',
    price: 20_000,
    currency: 'FCFA',
    highlight: false,
  },
  {
    id: 'monthly_loyalty',
    price: 15_000,
    currency: 'FCFA',
    highlight: true,
    badge: '-25%',
  },
  {
    id: 'annual_standard',
    price: 120_000,
    currency: 'FCFA',
    highlight: false,
  },
  {
    id: 'annual_promo',
    price: 100_000,
    currency: 'FCFA',
    highlight: true,
    badge: 'PROMO',
    available: true,
    slots_left: 20,
  },
];

const FEATURE_META = [
  { tone: 'blue', morph: 'users' },
  { tone: 'green', morph: 'shield' },
  { tone: 'violet', morph: 'check' },
  { tone: 'amber', morph: 'chart' },
  { tone: 'cyan', morph: 'cloud' },
  { tone: 'blue', morph: 'arrow' },
  { tone: 'green', morph: 'cloud' },
  { tone: 'violet', morph: 'users' },
];

const PLAN_IDS = new Set([
  'monthly_classic',
  'monthly_loyalty',
  'annual_standard',
  'annual_promo',
]);

function planCopy(t, planId) {
  const id = PLAN_IDS.has(planId) ? planId : 'monthly_classic';
  const base = `landing.plans.${id}`;
  return {
    label: t(`${base}.label`),
    short: t(`${base}.short`),
    duration: t(`${base}.duration`),
    description: t(`${base}.description`),
    perks: t(`${base}.perks`, { returnObjects: true }),
  };
}

/** Plan le plus choisi — badge + sélection initiale */
const MOST_CHOSEN_PLAN = 'monthly_loyalty';
const PLAN_CYCLE_MS = 4500;

const SOCIALS = [
  {
    id: 'whatsapp',
    label: 'WhatsApp',
    href: 'https://wa.me/237698070143',
    Icon: IconWhatsApp,
  },
  {
    id: 'instagram',
    label: 'Instagram',
    href: 'https://instagram.com/educore',
    Icon: IconInstagram,
  },
  {
    id: 'linkedin',
    label: 'LinkedIn',
    href: 'https://linkedin.com/company/educore',
    Icon: IconLinkedIn,
  },
  {
    id: 'facebook',
    label: 'Facebook',
    href: 'https://facebook.com/educore',
    Icon: IconFacebook,
  },
];

const easeOut = [0.16, 1, 0.3, 1];
const springTap = { type: 'spring', stiffness: 480, damping: 28 };

function Landing() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;
  const { currencyCode, setCurrency } = useCurrencyPreference();
  const { languageCode, setLanguage } = useLanguagePreference();
  const [plans, setPlans] = useState(FALLBACK_PLANS);
  const [heroPlanId, setHeroPlanId] = useState(MOST_CHOSEN_PLAN);
  const [cardPlanId, setCardPlanId] = useState(MOST_CHOSEN_PLAN);
  const [paneKey, setPaneKey] = useState(0);
  const [ctaHover, setCtaHover] = useState(false);
  const [activeValue, setActiveValue] = useState(null);
  const [cyclePaused, setCyclePaused] = useState(false);
  const [slotsLeft, setSlotsLeft] = useState(20);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_URL}/schools/pricing/`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((json) => {
        if (cancelled || !json?.plans?.length) return;
        // Keep structural fields from API; UI copy comes from i18n (FR/EN)
        setPlans(
          json.plans.map((p) => ({
            id: p.id,
            price: p.price,
            currency: p.currency,
            highlight: p.highlight,
            badge: p.badge,
            available: p.available,
            slots_left: p.slots_left,
          })),
        );
        const promo = json.plans.find((p) => p.id === 'annual_promo');
        const left =
          typeof json.early_adopter_slots_left === 'number'
            ? json.early_adopter_slots_left
            : promo?.slots_left;
        if (typeof left === 'number') setSlotsLeft(left);
        const preferred =
          json.plans.find((p) => p.id === MOST_CHOSEN_PLAN)?.id ||
          json.plans.find((p) => p.highlight)?.id ||
          json.plans[0].id;
        setHeroPlanId(preferred);
        setCardPlanId(preferred);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  const features = t('landing.features', { returnObjects: true });
  const heroCopy = planCopy(t, heroPlanId);
  const heroPlan = plans.find((p) => p.id === heroPlanId) || plans[0];
  const heroIndex = Math.max(
    0,
    plans.findIndex((p) => p.id === heroPlan.id),
  );
  const heroPrice = getPlanPrice(heroPlan.id, currencyCode) ?? heroPlan.price;
  const heroParts = formatPlanAmountParts(heroPrice, currencyCode);

  const selectHeroPlan = (id, { fromUser = true } = {}) => {
    if (id === heroPlanId) return;
    setHeroPlanId(id);
    setPaneKey((k) => k + 1);
    if (fromUser) setCyclePaused(true);
  };

  const selectCardPlan = (id) => {
    if (id === cardPlanId) return;
    setCardPlanId(id);
  };

  // Soft in-place cycle — hero specimen only (cards stay independent)
  useEffect(() => {
    if (reduced || cyclePaused || plans.length < 2) return undefined;
    const timer = window.setInterval(() => {
      setHeroPlanId((curr) => {
        const idx = plans.findIndex((p) => p.id === curr);
        const next = plans[(idx + 1) % plans.length];
        return next?.id || curr;
      });
      setPaneKey((k) => k + 1);
    }, PLAN_CYCLE_MS);
    return () => window.clearInterval(timer);
  }, [reduced, cyclePaused, plans]);

  useEffect(() => {
    if (!cyclePaused || reduced) return undefined;
    const resume = window.setTimeout(() => setCyclePaused(false), 10000);
    return () => window.clearTimeout(resume);
  }, [cyclePaused, reduced, heroPlanId]);

  const enter = (delay = 0) =>
    reduced
      ? undefined
      : {
          initial: { opacity: 0, y: 10 },
          animate: { opacity: 1, y: 0 },
          transition: { duration: 0.45, ease: easeOut, delay },
        };

  return (
    <div className="lp">
      <div className="lp-orb lp-orb-1" aria-hidden="true" />
      <div className="lp-orb lp-orb-2" aria-hidden="true" />
      <div className="lp-orb lp-orb-3" aria-hidden="true" />
      <div className="lp-grain" aria-hidden="true" />

      <main className="lp-sheet">
        <motion.header className="lp-top lp-glass lp-glass-bar" {...enter(0)}>
          <Link to="/" className="lp-brand" aria-label={t('landing.brandHome')}>
            <img
              src={logo}
              alt="EduCore"
              className="lp-brand-logo"
              width={196}
              height={56}
            />
          </Link>
          <div className="lp-top-actions">
            <LanguageSelector
              compact
              value={languageCode}
              onChange={setLanguage}
              label={t('common.language')}
            />
            <motion.div whileTap={reduced ? undefined : { scale: 0.97 }} transition={springTap}>
              <Link to="/login" className="lp-btn lp-btn-nav">
                <span className="lp-btn-nav-label">{t('common.login')}</span>
              </Link>
            </motion.div>
          </div>
        </motion.header>

        <section className="lp-hero" aria-labelledby="lp-title">
          <motion.div className="lp-hero-copy" {...enter(0.06)}>
            <p className="lp-kicker">
              <span className="lp-kicker-script">{t('landing.kickerScript')}</span>
              <span className="lp-kicker-rest">{t('landing.kickerRest')}</span>
            </p>
            <h1 id="lp-title" className="lp-title">
              <span className="lp-title-brand">
                <span className="lp-edu">Edu</span>
                <span className="lp-core">Core</span>
              </span>
              <span className="lp-title-script">
                {t('landing.tagline')}
              </span>
            </h1>
            <p className="lp-lede">
              {t('landing.lede')}
            </p>
            <div className="lp-cta">
              <motion.div
                whileTap={reduced ? undefined : { scale: 0.97 }}
                transition={springTap}
                onHoverStart={() => setCtaHover(true)}
                onHoverEnd={() => setCtaHover(false)}
                onFocus={() => setCtaHover(true)}
                onBlur={() => setCtaHover(false)}
              >
                <Link to="/register" className="lp-btn lp-btn-primary lp-btn-cta">
                  <span className="lp-btn-shine" aria-hidden="true" />
                  <span>{t('landing.ctaCreate')}</span>
                  <span className="lp-btn-glyph">
                    <MorphingIcon
                      name={ctaHover ? 'check' : 'arrow'}
                      size={20}
                      color="#ffffff"
                    />
                  </span>
                </Link>
              </motion.div>
              <motion.div whileTap={reduced ? undefined : { scale: 0.97 }} transition={springTap}>
                <a href="#plans" className="lp-btn lp-btn-outline">
                  {t('landing.ctaPricing')}
                </a>
              </motion.div>
            </div>
          </motion.div>

          <motion.aside
            className="lp-specimen"
            aria-label={t('landing.specimenAria')}
            {...enter(0.12)}
            onMouseEnter={() => setCyclePaused(true)}
            onMouseLeave={() => setCyclePaused(false)}
            onFocusCapture={() => setCyclePaused(true)}
            onBlurCapture={(e) => {
              if (!e.currentTarget.contains(e.relatedTarget)) {
                setCyclePaused(false);
              }
            }}
          >
            <div
              className={`lp-specimen-frame lp-glass lp-glass-card${
                reduced ? '' : ' is-alive'
              }`}
            >
              <div className="lp-specimen-glow" aria-hidden="true" />
              <div className="lp-specimen-ring" aria-hidden="true" />
              <div className="lp-specimen-top">
                <p className="lp-specimen-eyebrow">{t('landing.specimenEyebrow')}</p>
                {heroPlan.id === MOST_CHOSEN_PLAN ? (
                  <span className="lp-specimen-popular">{t('landing.mostChosen')}</span>
                ) : heroPlan.badge ? (
                  <span className="lp-pane-badge">{heroPlan.badge}</span>
                ) : (
                  <span className="lp-specimen-pill">
                    {String(heroIndex + 1).padStart(2, '0')} /{' '}
                    {String(plans.length).padStart(2, '0')}
                  </span>
                )}
              </div>

              <div className="lp-pane-stage">
                <motion.div
                  className="lp-pane"
                  key={paneKey}
                  initial={
                    reduced ? false : { opacity: 0, scale: 0.985 }
                  }
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{
                    duration: 0.45,
                    ease: easeOut,
                  }}
                >
                  <p className="lp-pane-label">{heroCopy.label}</p>
                  <p className="lp-pane-price">
                    {heroParts.prefix ? (
                      <span className="lp-pane-cur lp-pane-cur--prefix">
                        <span>{heroParts.unit}</span>
                      </span>
                    ) : null}
                    <motion.span
                      className="lp-pane-num"
                      key={`${currencyCode}-${heroPrice}`}
                      initial={reduced ? false : { opacity: 0.2 }}
                      animate={{ opacity: 1 }}
                      transition={{ duration: 0.4, ease: easeOut }}
                    >
                      {heroParts.amount}
                    </motion.span>
                    <span className="lp-pane-cur">
                      {heroParts.prefix ? null : <span>{heroParts.unit}</span>}
                      <span className="lp-pane-slash">/</span>
                      <span>{heroCopy.duration}</span>
                    </span>
                  </p>
                  <p className="lp-pane-desc">{heroCopy.description}</p>
                  {heroPlan.id === 'annual_promo' ? (
                    <p className="lp-pane-slots">
                      {slotsLeft > 0
                        ? t('landing.earlySlotsLeft', { count: slotsLeft })
                        : t('landing.earlySoldOutHero')}
                    </p>
                  ) : null}
                </motion.div>
                {!reduced ? (
                  <div
                    className={`lp-pane-pulse${cyclePaused ? ' is-paused' : ''}`}
                    key={`pulse-${heroPlanId}-${cyclePaused}`}
                    style={{ '--lp-cycle': `${PLAN_CYCLE_MS}ms` }}
                    aria-hidden="true"
                  />
                ) : null}
              </div>

              <div
                className="lp-seg"
                role="listbox"
                aria-label={t('landing.choosePlan')}
              >
                <motion.span
                  className="lp-seg-thumb"
                  aria-hidden="true"
                  animate={
                    reduced
                      ? undefined
                      : {
                          x: `calc(${heroIndex} * 100%)`,
                        }
                  }
                  style={{
                    width: `calc((100% - 8px) / ${Math.max(plans.length, 1)})`,
                  }}
                  transition={{ type: 'spring', stiffness: 380, damping: 34 }}
                />
                {plans.map((plan) => {
                  const active = plan.id === heroPlan.id;
                  const short = planCopy(t, plan.id).short;
                  return (
                    <button
                      key={plan.id}
                      type="button"
                      role="option"
                      aria-selected={active}
                      className={`lp-seg-btn${active ? ' is-active' : ''}${
                        plan.id === MOST_CHOSEN_PLAN ? ' is-popular' : ''
                      }`}
                      onClick={() => selectHeroPlan(plan.id)}
                    >
                      <span className="lp-seg-btn-label">{short}</span>
                      {plan.badge === 'PROMO' ? (
                        <span className="lp-seg-promo">promo</span>
                      ) : null}
                    </button>
                  );
                })}
              </div>

              <motion.div
                whileHover={reduced ? undefined : { y: -2 }}
                whileTap={reduced ? undefined : { scale: 0.98 }}
                transition={springTap}
              >
                <Link
                  to={`/register?plan=${encodeURIComponent(heroPlan.id)}&currency=${encodeURIComponent(currencyCode)}`}
                  className="lp-specimen-cta"
                >
                  {t('landing.chooseThisPlan')}
                  <MorphingIcon name="arrow" size={18} color="currentColor" />
                </Link>
              </motion.div>
            </div>
          </motion.aside>
        </section>

        <motion.section
          className="lp-values"
          aria-labelledby="lp-values-title"
          {...enter(0.16)}
        >
          <h2 id="lp-values-title" className="lp-h2">
            {t('landing.valuesTitle')}
          </h2>
          <ul className="lp-values-list">
            {VALUES.map(({ id, tone }) => {
              const live = activeValue === id;
              const Icon = VALUE_ICONS[id];
              return (
                <li key={id}>
                  <button
                    type="button"
                    className={`lp-value lp-glass lp-glass-tile lp-value--${tone}${
                      live ? ' is-live' : ''
                    }`}
                    onMouseEnter={() => setActiveValue(id)}
                    onMouseLeave={() => setActiveValue(null)}
                    onFocus={() => setActiveValue(id)}
                    onBlur={() => setActiveValue(null)}
                  >
                    <span className="lp-value-icon" aria-hidden="true">
                      <Icon size={22} strokeWidth={1.85} />
                    </span>
                    <span className="lp-value-copy">
                      <span className="lp-value-title">
                        {t(`landing.values.${id}.title`)}
                      </span>
                      <span className="lp-value-sub">
                        {t(`landing.values.${id}.subtitle`)}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </motion.section>

        <section id="plans" className="lp-plans" aria-labelledby="lp-plans-title">
          <motion.div className="lp-section-head" {...enter(0.18)}>
            <h2 id="lp-plans-title" className="lp-h2">
              {t('landing.plansTitle')}
            </h2>
            <p className="lp-section-lede">
              {t('landing.plansLede')}
            </p>
            <CurrencySelector
              className="lp-currency"
              value={currencyCode}
              onChange={setCurrency}
              label={t('common.displayCurrency')}
            />
            <EarlySlotsBanner className="lp-slots" slotsLeft={slotsLeft} />
          </motion.div>

          <motion.div className="lp-plan-grid" {...enter(0.22)}>
            {plans.map((plan) => {
              const active = plan.id === cardPlanId;
              const unavailable = plan.available === false;
              const popular = plan.id === MOST_CHOSEN_PLAN;
              const copy = planCopy(t, plan.id);
              const perks = Array.isArray(copy.perks) ? copy.perks : [];
              const displayPrice = getPlanPrice(plan.id, currencyCode) ?? plan.price;
              const priceParts = formatPlanAmountParts(displayPrice, currencyCode);
              return (
                <article
                  key={plan.id}
                  className={`lp-plan-card lp-glass lp-glass-tile${
                    active ? ' is-active' : ''
                  }${unavailable ? ' is-muted' : ''}${
                    popular ? ' is-popular' : ''
                  }`}
                >
                  <button
                    type="button"
                    className="lp-plan-card-hit"
                    onClick={() => !unavailable && selectCardPlan(plan.id)}
                    disabled={unavailable}
                    aria-pressed={active}
                  >
                    <header className="lp-plan-card-head">
                      <div className="lp-plan-card-titles">
                        <h3 className="lp-plan-card-name">{copy.label}</h3>
                        {plan.badge ? (
                          <span
                            className={`lp-inline-badge${
                              plan.badge === 'PROMO' ? ' lp-inline-badge--promo' : ''
                            }`}
                          >
                            {plan.badge}
                          </span>
                        ) : null}
                        {popular ? (
                          <span className="lp-plan-card-ribbon">
                            {t('landing.mostChosen')}
                          </span>
                        ) : null}
                      </div>
                      <p className="lp-plan-card-desc">{copy.description}</p>
                    </header>

                    <div className="lp-plan-card-price">
                      <span className="lp-plan-card-num">
                        {priceParts.prefix
                          ? `${priceParts.unit}${priceParts.amount}`
                          : priceParts.amount}
                      </span>
                      <span className="lp-plan-card-meta">
                        {priceParts.prefix ? currencyCode : priceParts.unit} ·{' '}
                        {copy.duration}
                      </span>
                    </div>
                  </button>

                  <div className="lp-plan-card-body">
                    <p className="lp-plan-card-perks-label">{t('landing.perksLabel')}</p>
                    <ul className="lp-plan-perks">
                      {perks.map((perk) => (
                        <li key={perk}>
                          <span className="lp-perk-mark" aria-hidden="true">
                            <MorphingIcon name="check" size={14} color="#10B981" />
                          </span>
                          <span>{perk}</span>
                        </li>
                      ))}
                    </ul>
                    {plan.id === 'annual_promo' ? (
                      <p className="lp-plan-card-slots">
                        {slotsLeft > 0
                          ? t('landing.earlySlotsLeftShort', { count: slotsLeft })
                          : t('landing.earlySoldOutCard')}
                      </p>
                    ) : null}
                    <Link
                      to={`/register?plan=${encodeURIComponent(plan.id)}&currency=${encodeURIComponent(currencyCode)}`}
                      className={`lp-btn ${
                        popular || active ? 'lp-btn-primary' : 'lp-btn-outline'
                      } lp-plan-card-cta`}
                    >
                      {t('landing.choose')}
                    </Link>
                  </div>
                </article>
              );
            })}
          </motion.div>

          <motion.div className="lp-extras" {...enter(0.26)}>
            <div className="lp-extra lp-glass lp-glass-tile">
              <span className="lp-extra-mark lp-extra-mark--gift" aria-hidden="true">
                +2
              </span>
              <div className="lp-extra-copy">
                <p className="lp-extra-title">{t('landing.bonus.title')}</p>
                <p className="lp-extra-desc">{t('landing.bonus.description')}</p>
              </div>
            </div>
            <div className="lp-extra lp-glass lp-glass-tile">
              <span className="lp-extra-mark lp-extra-mark--ref" aria-hidden="true">
                ×3
              </span>
              <div className="lp-extra-copy">
                <p className="lp-extra-title">{t('landing.referral.title')}</p>
                <p className="lp-extra-desc">
                  {t('landing.referralDesc', {
                    price: formatPlanPrice(
                      getPlanPrice('annual_promo', currencyCode),
                      currencyCode,
                    ),
                  })}
                </p>
              </div>
            </div>
          </motion.div>
        </section>

        <motion.section
          className="lp-features"
          aria-labelledby="lp-feat-title"
          {...enter(0.28)}
        >
          <div className="lp-section-head">
            <h2 id="lp-feat-title" className="lp-h2">
              {t('landing.featuresTitle')}
            </h2>
            <p className="lp-section-lede">{t('landing.featuresLede')}</p>
          </div>
          <ul className="lp-feat-mosaic">
            {(Array.isArray(features) ? features : []).map((feat, i) => {
              const meta = FEATURE_META[i % FEATURE_META.length];
              return (
                <li
                  key={feat.text || i}
                  className={`lp-feat-tile lp-glass lp-glass-tile lp-feat-tile--${meta.tone}`}
                >
                  <span className="lp-feat-icon" aria-hidden="true">
                    <MorphingIcon
                      name={meta.morph}
                      size={22}
                      color="currentColor"
                    />
                  </span>
                  <span className="lp-feat-body">
                    <span className="lp-feat-label">{feat.label}</span>
                    <span className="lp-feat-text">{feat.text}</span>
                  </span>
                </li>
              );
            })}
          </ul>
        </motion.section>

        <motion.footer className="lp-foot lp-glass lp-glass-bar" {...enter(0.32)}>
          <div className="lp-foot-brand">
            <img
              src={logo}
              alt="EduCore"
              className="lp-foot-logo"
              width={140}
              height={40}
            />
            <p className="lp-foot-tag">Smart School Management System</p>
          </div>

          <div className="lp-foot-contact">
            <a className="lp-foot-link" href="mailto:contact@educore.com">
              <Mail size={15} aria-hidden="true" />
              <span>contact@educore.com</span>
            </a>
            <a className="lp-foot-link" href="tel:+237698070143">
              <Phone size={15} aria-hidden="true" />
              <span>+237 698 070 143</span>
            </a>
            <p className="lp-foot-link lp-foot-link--static">
              <MapPin size={15} aria-hidden="true" />
              <span>{t('landing.location')}</span>
            </p>
          </div>

          <div className="lp-foot-aside">
            <div className="lp-foot-actions" aria-label={t('landing.socialAria')}>
              {SOCIALS.map(({ id, label, href, Icon }) => (
                <a
                  key={id}
                  href={href}
                  className="lp-social"
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={label}
                  title={label}
                >
                  <Icon size={18} aria-hidden="true" />
                </a>
              ))}
              <motion.div
                className="lp-foot-login-wrap"
                whileTap={reduced ? undefined : { scale: 0.97 }}
                transition={springTap}
              >
                <Link to="/login" className="lp-btn lp-btn-primary lp-foot-login">
                  <span className="lp-btn-shine" aria-hidden="true" />
                  {t('landing.schoolLogin')}
                </Link>
              </motion.div>
            </div>
          </div>
        </motion.footer>
      </main>
    </div>
  );
}

export default Landing;
