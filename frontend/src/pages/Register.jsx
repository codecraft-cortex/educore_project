import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { Eye, EyeOff } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import registerBg from '../assets/SCHOOLE-MANAGEMENT-SYSTEM.png';
import LanguageSelector from '../components/LanguageSelector';
import MorphingIcon from '../components/MorphingIcon';
import PhoneField from '../components/PhoneField';
import PricingSelector, { formatFcfa } from '../components/PricingSelector';
import SwooshNavBar from '../components/SwooshNavBar';
import { MarketingNavLinks } from '../components/MarketingShell';
import { getClassicRow, SANDBOX_PRICE, SIGNUP_DURATIONS } from '../data/currencies';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { registerSchool } from '../services/authService';
import posthog, { isPostHogConfigured } from '../posthog';
import './Register.css';
import './marketing/MarketingPages.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

function Register() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const reduced = useReducedMotion() ?? false;
  const [params] = useSearchParams();
  const { languageCode, setLanguage } = useLanguagePreference();

  const paramMonths = Number(params.get('months') || params.get('duration') || 3);
  const initialMonths = SIGNUP_DURATIONS.includes(paramMonths) ? paramMonths : 3;
  const initialRef = (params.get('ref') || params.get('referral') || '')
    .trim()
    .toUpperCase();
  const wantSandbox =
    params.get('plan') === 'sandbox' || params.get('test') === '1';
  const wantEarlyPromo =
    params.get('promo') === '1'
    || params.get('early') === '1'
    || params.get('plan') === 'classic_12_promo';

  const [offer, setOffer] = useState(wantSandbox ? 'sandbox' : 'classic');
  const [sandboxAvailable, setSandboxAvailable] = useState(
    Boolean(import.meta.env.DEV) || wantSandbox,
  );
  const [durationMonths, setDurationMonths] = useState(
    wantEarlyPromo ? 12 : initialMonths,
  );
  const [earlyPromo, setEarlyPromo] = useState(wantEarlyPromo);
  const [schoolName, setSchoolName] = useState('');
  const [contactName, setContactName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [city, setCity] = useState('');
  const [country, setCountry] = useState('Cameroun');
  const [password, setPassword] = useState('');
  const [password2, setPassword2] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showPassword2, setShowPassword2] = useState(false);
  const [referralCode, setReferralCode] = useState(initialRef);
  const [referralStatus, setReferralStatus] = useState(null);
  const [referrerName, setReferrerName] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_URL}/schools/pricing/`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((json) => {
        if (cancelled) return;
        const enabled = Boolean(
          json?.sandbox?.signup_available
          || json?.plans?.some((p) => p.id === 'sandbox' && p.available),
        );
        setSandboxAvailable(enabled);
        if (!enabled) {
          setOffer((curr) => (curr === 'sandbox' ? 'classic' : curr));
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

  const isSandbox = offer === 'sandbox';
  const row = getClassicRow(durationMonths);
  const payAmount = isSandbox
    ? SANDBOX_PRICE
    : earlyPromo && durationMonths === 12
      ? 100_000
      : row.price;
  const emailTrim = email.trim();
  const emailLooksValid =
    !emailTrim || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailTrim);

  const canSubmit =
    schoolName.trim().length > 1 &&
    contactName.trim().length > 1 &&
    password.length >= 8 &&
    password === password2 &&
    emailLooksValid &&
    (emailTrim.includes('@') || phone.trim().length >= 6) &&
    referralStatus !== 'bad' &&
    !submitting;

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
        plan: isSandbox ? 'sandbox' : 'classic',
        duration_months: isSandbox ? 1 : durationMonths,
        currency: 'XAF',
        referral_code: referralCode.trim().toUpperCase(),
        password,
        password2,
        early_promo: !isSandbox && earlyPromo && durationMonths === 12,
        plan_id:
          !isSandbox && earlyPromo && durationMonths === 12
            ? 'classic_12_promo'
            : undefined,
      });
      if (data?.reference) {
        if (isPostHogConfigured) posthog.capture('school_registration_submitted', {
          plan: isSandbox ? 'sandbox' : 'classic',
          duration_months: isSandbox ? 1 : durationMonths,
          has_referral: Boolean(referralCode.trim()),
          early_promotion: !isSandbox && earlyPromo && durationMonths === 12,
        });
        navigate('/payment/checkout', {
          state: {
            reference: data.reference,
            amount: data.amount,
            currency: data.currency || 'XAF',
            phone: phone.trim(),
            plan: data.plan,
            duration_months: data.duration_months,
          },
        });
        return;
      }
      setFormError(t('register.checkoutMissingUrl'));
    } catch (err) {
      const d = err?.response?.data;
      const msg =
        d?.error ||
        d?.message ||
        d?.password?.[0] ||
        d?.email?.[0] ||
        d?.school_name?.[0] ||
        d?.plan?.[0] ||
        (typeof d === 'object' && d
          ? Object.values(d).flat?.()?.[0]
          : null) ||
        (err?.code === 'ERR_NETWORK' || !err?.response
          ? t('register.backendUnreachable')
          : null) ||
        t('register.createFailed');
      setFormError(String(msg));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="rg"
      style={{ '--rg-bg-image': `url(${registerBg})` }}
    >
      <div className="rg-orb rg-orb-1" aria-hidden="true" />
      <div className="rg-orb rg-orb-2" aria-hidden="true" />

      <SwooshNavBar className="rg-top">
        <Link to="/" className="rg-brand">
          <img src={logo} alt="EduCore" width={196} height={56} />
        </Link>
        <MarketingNavLinks />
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
      </SwooshNavBar>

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

        <PricingSelector
          className="rg-pricing"
          selectedMonths={durationMonths}
          onSelectMonths={(months) => {
            setDurationMonths(months);
            if (months !== 12) setEarlyPromo(false);
          }}
          offer={offer}
          onOfferChange={setOffer}
          showSandbox={sandboxAvailable}
          isFirstSubscription={!isSandbox}
        />

        <form className="rg-form" onSubmit={handleSubmit}>
          <p className="rg-form-summary">
            {t('register.selectedPlan')}{' '}
            <strong>
              {isSandbox
                ? t('register.sandboxPlan', { defaultValue: 'Test paiement' })
                : durationMonths === 1
                  ? t('register.durationOne')
                  : t('register.durationMonths', { count: durationMonths })}
            </strong>
            {' — '}
            <strong>{formatFcfa(payAmount)}</strong>
            {!isSandbox && row.saving > 0 ? (
              <span className="rg-form-dur">
                {' '}
                ({t('register.youSave', { amount: formatFcfa(row.saving) })})
              </span>
            ) : null}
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
                placeholder={t('register.countryByCurrency.XAF')}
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
                placeholder={t('register.cityByCurrency.XAF')}
                autoComplete="address-level2"
              />
            </label>
            <PhoneField
              currencyCode="XAF"
              value={phone}
              onChange={setPhone}
              label={t('register.phone')}
            />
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
              <div className="rg-input-wrap">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t('register.passwordPlaceholder')}
                  autoComplete="new-password"
                  required
                  minLength={8}
                />
                <button
                  type="button"
                  className="rg-eye-btn"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={
                    showPassword
                      ? t('login.hidePassword')
                      : t('login.showPassword')
                  }
                >
                  {showPassword ? (
                    <EyeOff size={16} aria-hidden="true" />
                  ) : (
                    <Eye size={16} aria-hidden="true" />
                  )}
                </button>
              </div>
            </label>
            <label className="rg-field">
              <span>{t('register.passwordConfirm')}</span>
              <div className="rg-input-wrap">
                <input
                  type={showPassword2 ? 'text' : 'password'}
                  value={password2}
                  onChange={(e) => setPassword2(e.target.value)}
                  placeholder={t('register.passwordConfirmPlaceholder')}
                  autoComplete="new-password"
                  required
                  minLength={8}
                />
                <button
                  type="button"
                  className="rg-eye-btn"
                  onClick={() => setShowPassword2((v) => !v)}
                  aria-label={
                    showPassword2
                      ? t('login.hidePassword')
                      : t('login.showPassword')
                  }
                >
                  {showPassword2 ? (
                    <EyeOff size={16} aria-hidden="true" />
                  ) : (
                    <Eye size={16} aria-hidden="true" />
                  )}
                </button>
              </div>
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
            {submitting
              ? t('register.submitting')
              : t('register.payAmount', { amount: formatFcfa(payAmount) })}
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
