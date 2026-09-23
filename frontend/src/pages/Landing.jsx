import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { Play, Shield, TrendingUp, Users, Cloud } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import heroSchool from '../assets/highschool-hero.jpg';
import MorphingIcon from '../components/MorphingIcon';
import LanguageSelector from '../components/LanguageSelector';
import EarlySlotsModal from '../components/EarlySlotsModal';
import SwooshNavBar from '../components/SwooshNavBar';
import {
  MarketingFooter,
  MarketingNavLinks,
} from '../components/MarketingShell';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import {
  getPlanPrice,
  SIGNUP_CLASSIC_PRICING,
} from '../data/currencies';
import { formatPlanAmountParts, formatPlanPrice } from '../utils/format';
import './Landing.css';
import './marketing/MarketingPages.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const VALUE_ICONS = {
  fiable: Shield,
  efficace: TrendingUp,
  collaboratif: Users,
  accessible: Cloud,
};

const VALUES = [
  { id: 'fiable', tone: 'blue' },
  { id: 'efficace', tone: 'green' },
  { id: 'collaboratif', tone: 'violet' },
  { id: 'accessible', tone: 'amber' },
];

const FALLBACK_PLANS = [
  ...SIGNUP_CLASSIC_PRICING.map((p) => ({
    id: `classic_${p.months}`,
    plan: 'classic',
    duration_months: p.months,
    price: p.price,
    saving: p.saving,
    currency: 'FCFA',
    highlight: p.months === 12,
    badge: p.savingPct ? `-${p.savingPct}%` : null,
    available: true,
    signup_available: true,
  })),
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
  'classic_1',
  'classic_3',
  'classic_6',
  'classic_9',
  'classic_12',
  'classic_12_promo',
]);

function planCopy(t, planId) {
  const id = PLAN_IDS.has(planId) ? planId : 'classic_3';
  const copyId = id === 'classic_12_promo' ? 'classic_12_promo' : id;
  const base = `landing.plans.${copyId}`;
  const shared = t('landing.sharedPerks', { returnObjects: true, defaultValue: [] });
  return {
    label: t(`${base}.label`, {
      defaultValue: id === 'classic_12_promo'
        ? t('landing.plans.classic_12.label')
        : planId,
    }),
    short: t(`${base}.short`, {
      defaultValue: id === 'classic_12_promo' ? 'Promo' : planId,
    }),
    duration: t(`${base}.duration`, {
      defaultValue: id === 'classic_12_promo'
        ? t('landing.plans.classic_12.duration')
        : '',
    }),
    description: t(`${base}.description`, { defaultValue: '' }),
    perks: Array.isArray(shared) && shared.length ? shared : [],
  };
}

/** Plan le plus choisi — badge + sélection initiale */
const MOST_CHOSEN_PLAN = 'classic_12';
const PLAN_CYCLE_MS = 4500;

const easeOut = [0.16, 1, 0.3, 1];
const springTap = { type: 'spring', stiffness: 480, damping: 28 };

function Landing() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;
  const currencyCode = 'XAF';
  const { languageCode, setLanguage } = useLanguagePreference();
  const [plans, setPlans] = useState(FALLBACK_PLANS);
  const [earlySlots, setEarlySlots] = useState(null);
  const [heroPlanId, setHeroPlanId] = useState(MOST_CHOSEN_PLAN);
  const [cardPlanId, setCardPlanId] = useState(MOST_CHOSEN_PLAN);
  const [paneKey, setPaneKey] = useState(0);
  const [ctaHover, setCtaHover] = useState(false);
  const [activeValue, setActiveValue] = useState(null);
  const [cyclePaused, setCyclePaused] = useState(false);

  const applyPricing = useCallback((json) => {
    if (!json?.plans?.length) return;
    const mapped = json.plans.map((p) => ({
      id: p.id,
      plan: p.plan,
      duration_months: p.duration_months,
      price: p.price,
      saving: p.saving,
      currency: p.currency,
      highlight: p.highlight,
      badge: p.badge,
      available: p.available !== false,
      signup_available: p.signup_available,
      early_adopter_promo: Boolean(p.early_adopter_promo),
    }));
    setPlans(mapped);
    if (json.early_adopter) {
      setEarlySlots(json.early_adopter);
    }
    const signup = mapped.filter((p) => p.signup_available !== false);
    const preferred =
      signup.find((p) => p.id === 'classic_12_promo')?.id ||
      signup.find((p) => p.id === MOST_CHOSEN_PLAN)?.id ||
      signup.find((p) => p.highlight)?.id ||
      signup[0]?.id ||
      MOST_CHOSEN_PLAN;
    setHeroPlanId((curr) => (
      signup.some((p) => p.id === curr) ? curr : preferred
    ));
    setCardPlanId((curr) => (
      signup.some((p) => p.id === curr) ? curr : preferred
    ));
  }, []);

  const refreshPricing = useCallback(() => {
    fetch(`${API_URL}/schools/pricing/`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((json) => applyPricing(json))
      .catch(() => {});
  }, [applyPricing]);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_URL}/schools/pricing/`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((json) => {
        if (!cancelled) applyPricing(json);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [applyPricing]);

  useEffect(() => {
    const onFocus = () => refreshPricing();
    const onVis = () => {
      if (document.visibilityState === 'visible') refreshPricing();
    };
    window.addEventListener('focus', onFocus);
    document.addEventListener('visibilitychange', onVis);
    return () => {
      window.removeEventListener('focus', onFocus);
      document.removeEventListener('visibilitychange', onVis);
    };
  }, [refreshPricing]);

  const features = t('landing.features', { returnObjects: true });
  const signupPlans = useMemo(
    () => plans.filter((p) => p.signup_available !== false),
    [plans],
  );
  const heroCopy = planCopy(t, heroPlanId);
  const heroPlan = signupPlans.find((p) => p.id === heroPlanId) || signupPlans[0] || plans[0];
  const heroIndex = Math.max(
    0,
    signupPlans.findIndex((p) => p.id === heroPlan?.id),
  );
  const segCount = Math.max(signupPlans.length, 1);
  const heroPrice = heroPlan.early_adopter_promo
    ? heroPlan.price
    : (getPlanPrice(heroPlan.id, currencyCode) ?? heroPlan.price);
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
    if (reduced || cyclePaused || signupPlans.length < 2) return undefined;
    const timer = window.setInterval(() => {
      setHeroPlanId((curr) => {
        const idx = signupPlans.findIndex((p) => p.id === curr);
        const next = signupPlans[(Math.max(0, idx) + 1) % signupPlans.length];
        return next?.id || curr;
      });
      setPaneKey((k) => k + 1);
    }, PLAN_CYCLE_MS);
    return () => window.clearInterval(timer);
  }, [reduced, cyclePaused, signupPlans]);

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

      <section className="lp-hero-stage" aria-labelledby="lp-title">
        <div className="lp-hero-media" aria-hidden="true">
          <motion.img
            src={heroSchool}
            alt=""
            className={`lp-hero-photo${reduced ? '' : ' is-alive'}`}
            initial={reduced ? false : { opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 1.1, ease: easeOut }}
          />
          <div className="lp-hero-veil" />
        </div>

        <div className="lp-hero-inner">
          <SwooshNavBar as={motion.header} className="lp-top" {...enter(0)}>
            <Link to="/" className="lp-brand" aria-label={t('landing.brandHome')}>
              <img
                src={logo}
                alt="EduCore"
                className="lp-brand-logo"
                width={196}
                height={56}
              />
            </Link>
            <MarketingNavLinks />
            <div className="lp-top-actions">
              <LanguageSelector
                compact
                className="lp-top-lang"
                value={languageCode}
                onChange={setLanguage}
                label={t('common.language')}
              />
              <motion.div whileTap={reduced ? undefined : { scale: 0.97 }} transition={springTap}>
                <Link to="/login" className="lp-btn lp-btn-nav">
                  <span className="lp-btn-shine" aria-hidden="true" />
                  <span className="lp-btn-nav-label">{t('common.login')}</span>
                </Link>
              </motion.div>
            </div>
          </SwooshNavBar>

          <div className="lp-hero">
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
                      {String(segCount).padStart(2, '0')}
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
                    {heroPlan.saving > 0 ? (
                      <p className="lp-pane-slots">
                        {t('landing.youSave', {
                          amount: formatPlanPrice(heroPlan.saving, currencyCode),
                        })}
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
                  style={{ '--lp-seg-n': segCount }}
                >
                  <motion.span
                    className="lp-seg-thumb"
                    aria-hidden="true"
                    initial={false}
                    animate={{ x: `calc(${heroIndex} * 100%)` }}
                    transition={
                      reduced
                        ? { duration: 0 }
                        : { type: 'spring', stiffness: 380, damping: 34 }
                    }
                  />
                  {signupPlans.map((plan) => {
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
                    to={`/register?months=${encodeURIComponent(heroPlan.duration_months || 12)}${
                      heroPlan.early_adopter_promo || heroPlan.id === 'classic_12_promo'
                        ? '&promo=1'
                        : ''
                    }`}
                    className="lp-specimen-cta"
                  >
                    {t('landing.chooseThisPlan')}
                    <MorphingIcon name="arrow" size={18} color="currentColor" />
                  </Link>
                </motion.div>
              </div>
            </motion.aside>
          </div>
        </div>
      </section>

      <main className="lp-sheet">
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
          </motion.div>

          <motion.div className="lp-plan-grid" {...enter(0.22)}>
            {plans.filter((p) => p.signup_available !== false).map((plan) => {
              const active = plan.id === cardPlanId;
              const unavailable = plan.available === false;
              const popular =
                plan.id === MOST_CHOSEN_PLAN
                || plan.early_adopter_promo
                || plan.id === 'classic_12_promo';
              const copy = planCopy(t, plan.id);
              const perks = Array.isArray(copy.perks) ? copy.perks : [];
              const displayPrice = plan.early_adopter_promo
                ? plan.price
                : (getPlanPrice(plan.id, currencyCode) ?? plan.price);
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
                    {plan.saving > 0 ? (
                      <p className="lp-plan-card-slots">
                        {t('landing.youSave', {
                          amount: formatPlanPrice(plan.saving, currencyCode),
                        })}
                      </p>
                    ) : null}
                    <Link
                      to={`/register?months=${encodeURIComponent(plan.duration_months || 1)}${
                        plan.early_adopter_promo || plan.id === 'classic_12_promo'
                          ? '&promo=1'
                          : ''
                      }`}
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
                3×
              </span>
              <div className="lp-extra-copy">
                <p className="lp-extra-title">{t('landing.referralExtraTitle')}</p>
                <p className="lp-extra-desc">{t('landing.referralExtraDesc')}</p>
              </div>
            </div>
          </motion.div>
        </section>

        <motion.section
          className="mp-teaser"
          aria-labelledby="lp-demo-teaser-title"
          {...enter(0.26)}
        >
          <div className="mp-teaser-media">
            <img
              src={heroSchool}
              alt=""
              className="mp-teaser-img"
            />
            <div className="mp-teaser-veil" aria-hidden="true" />
            <Link
              to="/demo"
              className="mp-teaser-play"
              aria-label={t('landing.demoTeaserCta')}
            >
              <span className="mp-teaser-play-orb">
                <Play size={26} fill="currentColor" aria-hidden="true" />
              </span>
            </Link>
          </div>
          <div className="mp-teaser-copy">
            <h2 id="lp-demo-teaser-title" className="lp-h2">
              {t('landing.demoTeaserTitle')}
            </h2>
            <p className="lp-section-lede">{t('landing.demoTeaserLede')}</p>
            <div className="mp-teaser-actions">
              <Link to="/demo" className="lp-btn lp-btn-primary">
                <span className="lp-btn-shine" aria-hidden="true" />
                {t('landing.demoTeaserCta')}
              </Link>
              <Link to="/references" className="lp-btn lp-btn-outline">
                {t('landing.navReferences')}
              </Link>
            </div>
          </div>
        </motion.section>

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

        <MarketingFooter />
      </main>

      <EarlySlotsModal
        remaining={earlySlots?.remaining_slots}
        total={earlySlots?.total_slots || 20}
        promoPrice={earlySlots?.annual_promo_price}
        onRefresh={refreshPricing}
      />
    </div>
  );
}

export default Landing;
