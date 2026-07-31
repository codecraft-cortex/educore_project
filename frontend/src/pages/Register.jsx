import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import logo from '../assets/EduCore_Logo_Transparent.png';
import CurrencySelector from '../components/CurrencySelector';
import LanguageSelector from '../components/LanguageSelector';
import EarlySlotsBanner from '../components/EarlySlotsBanner';
import MorphingIcon from '../components/MorphingIcon';
import { CURRENCIES, getPlanPrice } from '../data/currencies';
import { useCurrencyPreference } from '../hooks/useCurrencyPreference';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { formatPlanAmountParts, formatPlanPrice } from '../utils/format';
import { registerSchool } from '../services/authService';
import './Register.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const PLAN_IDS = [
  'monthly_classic',
  'monthly_loyalty',
  'annual_standard',
  'annual_promo',
];

const PLAN_BADGES = {
  monthly_loyalty: '-25%',
  annual_promo: 'PROMO',
};

const WHATSAPP = '237698070143';

function Register() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { currencyCode, setCurrency } = useCurrencyPreference();
  const { languageCode, setLanguage } = useLanguagePreference();

  const initialPlan = PLAN_IDS.includes(params.get('plan'))
    ? params.get('plan')
    : 'monthly_loyalty';
  const paramCurrency = params.get('currency');
  const initialCurrency = CURRENCIES.some((c) => c.code === paramCurrency)
    ? paramCurrency
    : null;
  const initialRef = (params.get('ref') || params.get('referral') || '')
    .trim()
    .toUpperCase();

  const [planId, setPlanId] = useState(initialPlan);
  const [schoolName, setSchoolName] = useState('');
  const [contactName, setContactName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [city, setCity] = useState('');
  const [country, setCountry] = useState('');
  const [password, setPassword] = useState('');
  const [password2, setPassword2] = useState('');
  const [referralCode, setReferralCode] = useState(initialRef);
  const [referralStatus, setReferralStatus] = useState(null);
  const [referrerName, setReferrerName] = useState('');
  const [slotsLeft, setSlotsLeft] = useState(20);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');

  useEffect(() => {
    if (initialCurrency) setCurrency(initialCurrency);
  }, [initialCurrency, setCurrency]);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_URL}/schools/pricing/`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((json) => {
        if (cancelled) return;
        const promo = json?.plans?.find((p) => p.id === 'annual_promo');
        const left =
          typeof json?.early_adopter_slots_left === 'number'
            ? json.early_adopter_slots_left
            : promo?.slots_left;
        if (typeof left === 'number') setSlotsLeft(left);
        if (promo?.available === false) {
          setPlanId((curr) =>
            curr === 'annual_promo' ? 'annual_standard' : curr,
          );
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const code = referralCode.trim().toUpperCase();
    if (code.length < 6) {
      setReferralStatus(null);
      setReferrerName('');
      return undefined;
    }

    setReferralStatus('checking');
    const ctrl = new AbortController();
    const timer = window.setTimeout(() => {
      fetch(
        `${API_URL}/schools/referral/validate/?code=${encodeURIComponent(code)}`,
        { signal: ctrl.signal },
      )
        .then((r) => (r.ok ? r.json() : Promise.reject()))
        .then((json) => {
          if (json.valid) {
            setReferralStatus('ok');
            setReferrerName(json.referrer_name || '');
          } else {
            setReferralStatus('bad');
            setReferrerName('');
          }
        })
        .catch((err) => {
          if (err?.name === 'AbortError') return;
          setReferralStatus(null);
          setReferrerName('');
        });
    }, 400);

    return () => {
      window.clearTimeout(timer);
      ctrl.abort();
    };
  }, [referralCode]);

  const selectedId = PLAN_IDS.includes(planId) ? planId : PLAN_IDS[0];
  const selectedLabel = t(`landing.plans.${selectedId}.label`);
  const selectedDuration = t(`landing.plans.${selectedId}.duration`);
  const price = getPlanPrice(selectedId, currencyCode);
  const parts = formatPlanAmountParts(price, currencyCode);
  const promoUnavailable = slotsLeft <= 0 && selectedId === 'annual_promo';

  const buildWhatsAppUrl = (username) => {
    const lines = [
      t('register.waGreeting'),
      '',
      t('register.waIntro'),
      `• ${t('register.waSchool')} : ${schoolName || '—'}`,
      `• ${t('register.waContact')} : ${contactName || '—'}`,
      `• ${t('register.waUsername')} : ${username || '—'}`,
      `• ${t('register.waEmail')} : ${email || '—'}`,
      `• ${t('register.waPhone')} : ${phone || '—'}`,
      `• ${t('register.waCity')} : ${city || '—'}`,
      `• ${t('register.waCountry')} : ${country || '—'}`,
      `• ${t('register.waPlan')} : ${selectedLabel}`,
      `• ${t('register.waPrice')} : ${formatPlanPrice(price, currencyCode)} / ${selectedDuration}`,
      `• ${t('register.waCurrency')} : ${currencyCode}`,
    ];
    const code = referralCode.trim().toUpperCase();
    if (code) {
      lines.push(
        `• ${t('register.waReferral')} : ${code}${
          referrerName ? ` (${referrerName})` : ''
        }`,
      );
    }
    return `https://wa.me/${WHATSAPP}?text=${encodeURIComponent(lines.join('\n'))}`;
  };

  const emailTrim = email.trim();
  // Any deliverable mailbox — no school-domain requirement
  const emailLooksValid =
    !emailTrim || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailTrim);

  const canSubmit =
    schoolName.trim().length > 1 &&
    contactName.trim().length > 1 &&
    password.length >= 8 &&
    password === password2 &&
    emailLooksValid &&
    (emailTrim.includes('@') || phone.trim().length >= 6) &&
    !promoUnavailable &&
    referralStatus !== 'bad' &&
    !submitting;

  const cityPh = t(`register.cityByCurrency.${currencyCode}`, {
    defaultValue: t('register.cityByCurrency.USD'),
  });
  const countryPh = t(`register.countryByCurrency.${currencyCode}`, {
    defaultValue: t('register.countryByCurrency.USD'),
  });
  const phonePh = t(`register.phoneByCurrency.${currencyCode}`, {
    defaultValue: t('register.phoneByCurrency.USD'),
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setFormError('');
    try {
      const data = await registerSchool({
        school_name: schoolName.trim(),
        contact_name: contactName.trim(),
        email: emailTrim,
        phone: phone.trim(),
        city: city.trim(),
        country: country.trim(),
        plan: selectedId,
        referral_code: referralCode.trim().toUpperCase(),
        password,
        password2,
      });
      const username = data?.user?.username || '';
      window.open(buildWhatsAppUrl(username), '_blank', 'noopener,noreferrer');
      navigate('/login', {
        replace: true,
        state: {
          registered: true,
          username,
          message: t('register.successMessage'),
        },
      });
    } catch (err) {
      const d = err?.response?.data;
      const msg =
        d?.error ||
        d?.password?.[0] ||
        d?.email?.[0] ||
        d?.school_name?.[0] ||
        (typeof d === 'object' && d
          ? Object.values(d).flat?.()?.[0]
          : null) ||
        t('register.createFailed');
      setFormError(String(msg));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="rg">
      <div className="rg-orb rg-orb-1" aria-hidden="true" />
      <div className="rg-orb rg-orb-2" aria-hidden="true" />

      <header className="rg-top">
        <Link to="/" className="rg-brand">
          <img src={logo} alt="EduCore" width={196} height={56} />
        </Link>
        <div className="rg-top-actions">
          <LanguageSelector
            compact
            value={languageCode}
            onChange={setLanguage}
            label={t('common.language')}
          />
          <Link to="/login" className="rg-login">
            {t('common.login')}
          </Link>
        </div>
      </header>

      <main className="rg-main">
        <motion.div
          className="rg-intro"
          initial={reduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <h1 className="rg-title">{t('register.title')}</h1>
          <p className="rg-lede">{t('register.lede')}</p>
        </motion.div>

        <EarlySlotsBanner slotsLeft={slotsLeft} />

        <CurrencySelector
          className="rg-currency"
          value={currencyCode}
          onChange={setCurrency}
          label={t('common.displayCurrency')}
        />

        <div className="rg-plans" role="listbox" aria-label={t('register.choosePlan')}>
          {PLAN_IDS.map((id) => {
            const active = id === selectedId;
            const p = getPlanPrice(id, currencyCode);
            const amt = formatPlanAmountParts(p, currencyCode);
            const disabled = id === 'annual_promo' && slotsLeft <= 0;
            const badge = PLAN_BADGES[id];
            return (
              <button
                key={id}
                type="button"
                role="option"
                aria-selected={active}
                disabled={disabled}
                className={`rg-plan${active ? ' is-active' : ''}${
                  disabled ? ' is-disabled' : ''
                }`}
                onClick={() => !disabled && setPlanId(id)}
              >
                <span className="rg-plan-top">
                  <span className="rg-plan-name">
                    {t(`landing.plans.${id}.label`)}
                  </span>
                  {badge ? <span className="rg-plan-badge">{badge}</span> : null}
                </span>
                <span className="rg-plan-price">
                  {amt.prefix
                    ? `${amt.unit}${amt.amount}`
                    : `${amt.amount} ${amt.unit}`}
                </span>
                <span className="rg-plan-meta">
                  {disabled
                    ? t('register.soldOut')
                    : id === 'annual_promo'
                      ? t('register.slotsLeft', { count: slotsLeft })
                      : t(`landing.plans.${id}.duration`)}
                </span>
              </button>
            );
          })}
        </div>

        <form className="rg-form" onSubmit={handleSubmit}>
          <p className="rg-form-summary">
            {t('register.selectedPlan')} <strong>{selectedLabel}</strong>
            {' — '}
            <strong>
              {parts.prefix
                ? `${parts.unit}${parts.amount}`
                : `${parts.amount} ${parts.unit}`}
            </strong>
            <span className="rg-form-dur"> / {selectedDuration}</span>
          </p>

          {formError ? (
            <p className="rg-field-hint is-bad" role="alert">
              {formError}
            </p>
          ) : null}

          <label className="rg-field">
            <span>{t('register.schoolName')}</span>
            <input
              value={schoolName}
              onChange={(e) => setSchoolName(e.target.value)}
              placeholder={t('register.schoolNamePlaceholder')}
              required
              autoComplete="organization"
            />
          </label>

          <div className="rg-grid">
            <label className="rg-field">
              <span>{t('register.contactName')}</span>
              <input
                value={contactName}
                onChange={(e) => setContactName(e.target.value)}
                placeholder={t('register.contactPlaceholder')}
                autoComplete="name"
                required
              />
            </label>
            <label className="rg-field">
              <span>{t('register.country')}</span>
              <input
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                placeholder={countryPh}
                autoComplete="country-name"
              />
            </label>
          </div>

          <div className="rg-grid">
            <label className="rg-field">
              <span>{t('register.city')}</span>
              <input
                value={city}
                onChange={(e) => setCity(e.target.value)}
                placeholder={cityPh}
                autoComplete="address-level2"
              />
            </label>
            <label className="rg-field">
              <span>{t('register.phone')}</span>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder={phonePh}
                autoComplete="tel"
              />
            </label>
          </div>

          <label className="rg-field">
            <span>{t('register.email')}</span>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={t('register.emailPlaceholder')}
              autoComplete="email"
              inputMode="email"
            />
            <span className="rg-field-hint">{t('register.emailHint')}</span>
          </label>

          <div className="rg-grid">
            <label className="rg-field">
              <span>{t('register.password')}</span>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={t('register.passwordPlaceholder')}
                autoComplete="new-password"
                required
                minLength={8}
              />
            </label>
            <label className="rg-field">
              <span>{t('register.passwordConfirm')}</span>
              <input
                type="password"
                value={password2}
                onChange={(e) => setPassword2(e.target.value)}
                placeholder={t('register.passwordConfirmPlaceholder')}
                autoComplete="new-password"
                required
                minLength={8}
              />
            </label>
          </div>
          {password2 && password !== password2 ? (
            <p className="rg-field-hint is-bad">{t('register.passwordMismatch')}</p>
          ) : null}

          <label className="rg-field">
            <span>
              {t('register.referralLabel')}{' '}
              <em className="rg-optional">{t('register.optional')}</em>
            </span>
            <input
              value={referralCode}
              onChange={(e) =>
                setReferralCode(e.target.value.toUpperCase().replace(/\s/g, ''))
              }
              placeholder={t('register.referralPlaceholder')}
              autoComplete="off"
              maxLength={12}
              spellCheck={false}
              aria-invalid={referralStatus === 'bad'}
              aria-describedby="rg-referral-hint"
            />
            <span
              id="rg-referral-hint"
              className={`rg-field-hint${
                referralStatus === 'ok' ? ' is-ok' : ''
              }${referralStatus === 'bad' ? ' is-bad' : ''}`}
            >
              {referralStatus === 'checking'
                ? t('register.referralChecking')
                : referralStatus === 'ok'
                  ? referrerName
                    ? t('register.referralOkWithName', { name: referrerName })
                    : t('register.referralOk')
                  : referralStatus === 'bad'
                    ? t('register.referralBad')
                    : t('register.referralHint')}
            </span>
          </label>

          <button type="submit" className="rg-submit" disabled={!canSubmit}>
            {submitting ? t('register.submitting') : t('register.submit')}
            <MorphingIcon name="arrow" size={20} color="currentColor" />
          </button>

          <p className="rg-alt">
            {t('register.orEmail')}{' '}
            <a href="mailto:contact@educore.com">contact@educore.com</a>
            {' · '}
            <Link to="/">{t('register.backHome')}</Link>
          </p>
        </form>
      </main>
    </div>
  );
}

export default Register;
