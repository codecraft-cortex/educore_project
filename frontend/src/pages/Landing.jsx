import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion, useScroll, useTransform } from 'framer-motion';
import { Play, Quote, Shield, TrendingUp, Users, Cloud } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import heroSchool from '../assets/highschool-hero.jpg';
import MorphingIcon from '../components/MorphingIcon';
import LanguageSelector from '../components/LanguageSelector';
import EarlySlotsModal from '../components/EarlySlotsModal';
import SwooshNavBar from '../components/SwooshNavBar';
import {
  KineticWords,
  KineticLetters,
  TiltCard,
  Magnetic,
  CountUp,
  ScrollRail,
  RevealRule,
} from './marketing/LandingMotion';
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
import api from '../services/api';
import '../public-theme.css';
import './Landing.css';
import './marketing/MarketingPages.css';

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

/* Preuve sociale — réutilise le contenu de la page Références */
const PROOF_METRICS = [
  {
    id: 'schools',
    tone: 'emerald',
    valueKey: 'references.metrics.schools.value',
    labelKey: 'references.metrics.schools.label',
  },
  {
    id: 'pilots',
    tone: 'sky',
    valueKey: 'references.metrics.pilots.value',
    labelKey: 'references.metrics.pilots.label',
  },
  {
    id: 'modules',
    tone: 'amber',
    valueKey: 'references.metrics.modules.value',
    labelKey: 'references.metrics.modules.label',
  },
];

const PROOF_QUOTE_IDS = ['director', 'accountant', 'surveillant'];

const PLAN_IDS = new Set([
  'classic_1',
  'classic_3',
  'classic_6',
  'classic_12',
]);

function planCopy(t, planId) {
  const id = PLAN_IDS.has(planId) ? planId : 'classic_3';
  const base = `landing.plans.${id}`;
  const shared = t('landing.sharedPerks', { returnObjects: true, defaultValue: [] });
  return {
    label: t(`${base}.label`, { defaultValue: planId }),
    short: t(`${base}.short`, { defaultValue: planId }),
    duration: t(`${base}.duration`, { defaultValue: '' }),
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

  /* Parallaxe du visuel hero — transform seul (compositing GPU) */
  const { scrollY } = useScroll();
  const photoY = useTransform(scrollY, [0, 900], [0, 148]);
  const photoScale = useTransform(scrollY, [0, 900], [1.02, 1.14]);
  const heroParallax = reduced
    ? undefined
    : { y: photoY, scale: photoScale };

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
    const signup = mapped.filter(
      (p) =>
        p.signup_available !== false &&
        p.id !== 'classic_12_promo' &&
        p.id !== 'sandbox' &&
        p.plan !== 'sandbox',
    );
    const preferred =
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
    api.get('/schools/pricing/', { skipCache: true })
      .then((res) => applyPricing(res.data))
      .catch(() => {});
  }, [applyPricing]);

  useEffect(() => {
    let cancelled = false;
    api.get('/schools/pricing/')
      .then((res) => {
        if (!cancelled) applyPricing(res.data);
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
  const faq = t('landing.faq', { returnObjects: true, defaultValue: [] });
  const signupPlans = useMemo(
    () =>
      plans.filter(
        (p) =>
          p.signup_available !== false &&
          p.id !== 'classic_12_promo' &&
          !p.early_adopter_promo &&
          p.id !== 'sandbox' &&
          p.plan !== 'sandbox',
      ),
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
    <div className="lp pub-root">
      <ScrollRail className="lp-scroll-rail" />
      <div className="lp-orb lp-orb-1" aria-hidden="true" />
      <div className="lp-orb lp-orb-2" aria-hidden="true" />
      <div className="lp-orb lp-orb-3" aria-hidden="true" />
      <div className="lp-grain" aria-hidden="true" />

      <section className="lp-hero-stage" aria-labelledby="lp-title">
        <div className="lp-hero-media" aria-hidden="true">
          <motion.div className="lp-hero-photo-par" style={heroParallax}>
            <motion.img
              src={heroSchool}
              alt=""
              className={`lp-hero-photo${reduced ? '' : ' is-alive'}`}
              initial={reduced ? false : { opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 1.1, ease: easeOut }}
            />
          </motion.div>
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
                  <KineticLetters
                    text="Edu"
                    className="lp-edu"
                    delay={0.14}
                    stagger={0.07}
                    reduced={reduced}
                  />
                  <KineticLetters
                    text="Core"
                    className="lp-core"
                    delay={0.36}
                    stagger={0.07}
                    reduced={reduced}
                  />
                </span>
                <span className="lp-title-script">
                  <KineticWords
                    text={t('landing.tagline')}
                    delay={0.62}
                    stagger={0.075}
                    reduced={reduced}
                  />
                </span>
              </h1>
              <p className="lp-lede">
                {t('landing.lede')}
              </p>
              <div className="lp-cta">
                <Magnetic
                  className="lp-cta-magnet"
                  reduced={reduced}
                  strength={0.18}
                  maxShift={9}
                >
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
                </Magnetic>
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
              <TiltCard
                className="lp-specimen-tilt"
                reduced={reduced}
                max={5}
                glareStrength={0.42}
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
                      heroPlan.early_adopter_promo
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
              </TiltCard>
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
          <div className="lp-section-head">
            <h2 id="lp-values-title" className="lp-h2">
              {t('landing.valuesTitle')}
            </h2>
            <RevealRule reduced={reduced} tone="blue" />
          </div>
          <ul className="lp-values-list">
            {VALUES.map(({ id, tone }) => {
              const live = activeValue === id;
              const Icon = VALUE_ICONS[id];
              return (
                <li key={id} className="lp-value-cell">
                  <TiltCard
                    as="button"
                    type="button"
                    className={`lp-value lp-glass lp-glass-tile lp-value--${tone}${
                      live ? ' is-live' : ''
                    }`}
                    reduced={reduced}
                    max={9}
                    lift={7}
                    glareStrength={0.5}
                    onPointerEnter={() => setActiveValue(id)}
                    onPointerLeave={() => setActiveValue(null)}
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
                    <span className="lp-value-index" aria-hidden="true">
                      {String(VALUES.findIndex((v) => v.id === id) + 1).padStart(2, '0')}
                    </span>
                  </TiltCard>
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
            {plans
              .filter(
                (p) =>
                  p.signup_available !== false &&
                  p.id !== 'classic_12_promo' &&
                  p.id !== 'sandbox' &&
                  p.plan !== 'sandbox',
              )
              .map((plan) => {
              const active = plan.id === cardPlanId;
              const unavailable = plan.available === false;
              const popular =
                plan.id === MOST_CHOSEN_PLAN
                || plan.early_adopter_promo;
              const copy = planCopy(t, plan.id);
              const perks = Array.isArray(copy.perks) ? copy.perks : [];
              const displayPrice = plan.early_adopter_promo
                ? plan.price
                : (getPlanPrice(plan.id, currencyCode) ?? plan.price);
              const priceParts = formatPlanAmountParts(displayPrice, currencyCode);
              const perMonthVal = plan.duration_months > 1
                ? Math.round(displayPrice / plan.duration_months)
                : displayPrice;
              const perMonthParts = formatPlanAmountParts(perMonthVal, currencyCode);

              return (
                <article
                  key={plan.id}
                  className={`lp-plan-card lp-plan-card--vps lp-glass${
                    active ? ' is-active' : ''
                  }${unavailable ? ' is-muted' : ''}${
                    popular ? ' is-popular' : ''
                  }`}
                >
                  {popular ? (
                    <div className="lp-plan-card-popular-badge">
                      <span>{t('landing.mostChosen')}</span>
                    </div>
                  ) : null}

                  <div className="lp-plan-card-top-section">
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
                      </div>
                    </header>

                    {/* Strikethrough reference price if savings */}
                    <div className="lp-plan-card-pricing-block">
                      {plan.saving > 0 ? (
                        <div className="lp-plan-card-original-price">
                          <del>{formatPlanPrice(displayPrice + plan.saving, currencyCode)}</del>
                        </div>
                      ) : (
                        <div className="lp-plan-card-original-spacer" />
                      )}

                      {/* Main Large Price */}
                      <div className="lp-plan-card-main-price">
                        <span className="lp-plan-card-huge-num">
                          {perMonthParts.amount}
                        </span>
                        <span className="lp-plan-card-unit-label">
                          {perMonthParts.prefix ? currencyCode : perMonthParts.unit} / mois
                        </span>
                      </div>

                      <div className="lp-plan-card-sub-price">
                        {plan.duration_months > 1 ? (
                          <span>
                            {formatPlanPrice(displayPrice, currencyCode)} pour {copy.duration}
                          </span>
                        ) : (
                          <span>Accès mensuel standard</span>
                        )}
                      </div>
                    </div>

                    {/* CTA Button prominently under price */}
                    <Link
                      to={`/register?months=${encodeURIComponent(plan.duration_months || 1)}${
                        plan.early_adopter_promo
                          ? '&promo=1'
                          : ''
                      }`}
                      className={`lp-plan-card-cta-btn ${
                        popular || active ? 'lp-btn-primary' : 'lp-btn-outline'
                      }`}
                    >
                      {t('landing.choose')}
                    </Link>
                  </div>

                  {/* Centered Check Icon Divider */}
                  <div className="lp-plan-card-divider" aria-hidden="true">
                    <span className="lp-plan-card-check-pill">
                      <MorphingIcon name="check" size={16} color="#2563EB" />
                    </span>
                  </div>

                  {/* Feature specs list */}
                  <div className="lp-plan-card-specs-list">
                    {perks.map((perk, idx) => (
                      <div
                        key={perk}
                        className={`lp-plan-spec-row${idx % 2 === 1 ? ' is-zebra' : ''}`}
                      >
                        <span>{perk}</span>
                      </div>
                    ))}
                  </div>

                  {/* Bottom Badge Pill */}
                  <div className="lp-plan-card-footer-pill">
                    {plan.saving > 0 ? (
                      <span className="lp-pill-badge is-saving">
                        {t('landing.youSave', {
                          amount: formatPlanPrice(plan.saving, currencyCode),
                        })}
                      </span>
                    ) : (
                      <span className="lp-pill-badge is-setup">
                        Sans frais d'installation
                      </span>
                    )}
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

        {/* ── Preuve sociale : indicateurs + témoignages ── */}
        <motion.section
          className="lp-proof"
          aria-labelledby="lp-proof-title"
          {...enter(0.3)}
        >
          <div className="lp-section-head">
            <h2 id="lp-proof-title" className="lp-h2">
              {t('landing.proofTitle')}
            </h2>
            <RevealRule reduced={reduced} tone="emerald" />
            <p className="lp-section-lede">{t('landing.proofLede')}</p>
          </div>

          <ul
            className="lp-proof-metrics"
            aria-label={t('landing.proofMetricsAria')}
          >
            {PROOF_METRICS.map((m, i) => (
              <li
                key={m.id}
                className={`lp-proof-metric lp-glass lp-glass-tile lp-proof-metric--${m.tone}`}
              >
                <CountUp
                  className="lp-proof-metric-value"
                  value={t(m.valueKey)}
                  delay={0.15 + i * 0.14}
                  reduced={reduced}
                />
                <span className="lp-proof-metric-label">{t(m.labelKey)}</span>
              </li>
            ))}
          </ul>

          <ul
            className="lp-proof-quotes"
            aria-label={t('landing.proofQuotesAria')}
          >
            {PROOF_QUOTE_IDS.map((id) => (
              <li key={id}>
                <blockquote className="lp-proof-quote lp-glass lp-glass-tile">
                  <Quote
                    className="lp-proof-quote-mark"
                    size={22}
                    aria-hidden="true"
                  />
                  <p className="lp-proof-quote-text">
                    {t(`references.quotes.${id}.text`)}
                  </p>
                  <footer className="lp-proof-quote-foot">
                    <cite className="lp-proof-quote-name">
                      {t(`references.quotes.${id}.name`)}
                    </cite>
                    <span className="lp-proof-quote-role">
                      {t(`references.quotes.${id}.role`)}
                    </span>
                  </footer>
                </blockquote>
              </li>
            ))}
          </ul>
        </motion.section>

        {/* ── Questions fréquentes ── */}
        <motion.section
          className="lp-faq"
          aria-labelledby="lp-faq-title"
          {...enter(0.32)}
        >
          <div className="lp-section-head">
            <h2 id="lp-faq-title" className="lp-h2">
              {t('landing.faqTitle')}
            </h2>
            <RevealRule reduced={reduced} tone="violet" />
            <p className="lp-section-lede">{t('landing.faqLede')}</p>
          </div>

          <div className="lp-faq-list" aria-label={t('landing.faqAria')}>
            {(Array.isArray(faq) ? faq : []).map((item, i) => (
              <details
                key={item.q}
                className="lp-faq-item lp-glass lp-glass-tile"
                open={i === 0}
              >
                <summary className="lp-faq-q">
                  <span className="lp-faq-q-text">{item.q}</span>
                  <span className="lp-faq-caret" aria-hidden="true" />
                </summary>
                <p className="lp-faq-a">{item.a}</p>
              </details>
            ))}
          </div>
        </motion.section>

        <MarketingFooter />
      </main>

      {earlySlots?.available && earlySlots?.remaining_slots > 0 ? (
        <EarlySlotsModal
          remaining={earlySlots?.remaining_slots}
          total={earlySlots?.total_slots || 20}
          promoPrice={earlySlots?.annual_promo_price}
          onRefresh={refreshPricing}
        />
      ) : null}
    </div>
  );
}

export default Landing;
