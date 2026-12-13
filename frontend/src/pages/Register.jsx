import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { Eye, EyeOff } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import registerBg from '../assets/highschool-hero.jpg';
import LanguageSelector from '../components/LanguageSelector';
import MorphingIcon from '../components/MorphingIcon';
import PhoneField from '../components/PhoneField';
import PricingSelector, { formatFcfa } from '../components/PricingSelector';
import SwooshNavBar from '../components/SwooshNavBar';
import { MarketingNavLinks } from '../components/MarketingShell';
import { getClassicRow, SANDBOX_PRICE, SIGNUP_DURATIONS } from '../data/currencies';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import api from '../services/api';
import { registerSchool } from '../services/authService';
import '../public-theme.css';
import './Register.css';
import './marketing/MarketingPages.css';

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
  const [earlyAvailable, setEarlyAvailable] = useState(true);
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
  const [honeypot, setHoneypot] = useState('');

  useEffect(() => {
    let cancelled = false;
    api.get('/schools/pricing/')
      .then(({ data: json }) => {
        if (cancelled) return;
        const enabled = Boolean(
          json?.sandbox?.signup_available
          || json?.plans?.some((p) => p.id === 'sandbox' && p.available),
        );
        setSandboxAvailable(enabled);
        if (!enabled) {
          setOffer((curr) => (curr === 'sandbox' ? 'classic' : curr));
        }
        const promoSlotsAvail = Boolean(
          json?.early_adopter?.available && (json?.early_adopter?.remaining_slots ?? 0) > 0,
        );
        setEarlyAvailable(promoSlotsAvail);
        if (!promoSlotsAvail) {
          setEarlyPromo(false);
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
      api.get('/schools/referral/validate/', {
        params: { code },
        signal: ctrl.signal,
      })
        .then(({ data: json }) => {
          if (json.valid) {
            setReferralStatus('ok');
            setReferrerName(json.referrer_name || '');
          } else {
            setReferralStatus('bad');
            setReferrerName('');
          }
        })
        .catch((err) => {
          if (err?.name === 'AbortError' || err?.name === 'CanceledError') return;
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
    : earlyAvailable && earlyPromo && durationMonths === 12
      ? 70_000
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
    if (!canSubmit || honeypot) return;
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
        security_trap_hp: honeypot,
        early_promo: !isSandbox && earlyAvailable && earlyPromo && durationMonths === 12,
        plan_id:
          !isSandbox && earlyAvailable && earlyPromo && durationMonths === 12
            ? 'classic_12_promo'
            : undefined,
      });
      if (data?.reference) {
        navigate('/payment/checkout', {
          state: {
            reference: data.reference,
            amount: data.amount,
            currency: data.currency || 'XAF',
            phone: phone.trim(),
            plan: data.plan,
            duration_months: data.duration_months,
            // True = checkout existant repris (même e-mail, retry réseau)
            resumed: Boolean(data.resumed),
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
      className="rg pub-root"
      style={{ '--rg-bg-image': `url(${registerBg})` }}
    >
      <div className="rg-orb rg-orb-1" aria-hidden="true" />
      <div className="rg-orb rg-orb-2" aria-hidden="true" />

      {/* ── Bandeau encre : navigation + accroche ── */}
      <div className="rg-band">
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

        <motion.div
          className="rg-intro"
          initial={reduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <p className="rg-kicker">{t('register.kicker')}</p>
          <h1 className="rg-title">
            {t('register.title')}
            <span className="rg-title-slab" aria-hidden="true" />
          </h1>
          <p className="rg-lede">{t('register.lede')}</p>
        </motion.div>
      </div>

      <main className="rg-main">
        <PricingSelector
          className="rg-pricing"
          selectedMonths={durationMonths}
          onSelectMonths={(months) => {
            setDurationMonths(months);
            if (months === 12 && wantEarlyPromo && earlyAvailable) setEarlyPromo(true);
            else if (months !== 12) setEarlyPromo(false);
          }}
          offer={offer}
          onOfferChange={setOffer}
          showSandbox={sandboxAvailable}
          isFirstSubscription={!isSandbox}
          annualPromoPrice={earlyAvailable && earlyPromo && durationMonths === 12 ? 70_000 : null}
          promoLabel={
            earlyAvailable && earlyPromo && durationMonths === 12
              ? t('register.earlyBirdPromoLabel', {
                  defaultValue: 'Offre spéciale 20 premières écoles — 70 000 FCFA pour 12 mois',
                })
              : null
          }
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

          {/* Honeypot anti-spam invisible aux humains */}
          <div style={{ position: 'absolute', opacity: 0, zIndex: -1, pointerEvents: 'none', height: 0, overflow: 'hidden' }} aria-hidden="true">
            <input
              type="text"
              name="security_trap_hp"
              value={honeypot}
              onChange={(e) => setHoneypot(e.target.value)}
              tabIndex={-1}
              autoComplete="off"
            />
          </div>

          <button type="submit" className="rg-submit" disabled={!canSubmit}>
            {submitting
              ? t('register.submitting')
              : t('register.payAmount', { amount: formatFcfa(payAmount) })}
            <MorphingIcon name="arrow" size={20} color="currentColor" />
          </button>

          <p className="rg-terms-notice" style={{ fontSize: '0.8125rem', color: '#64748b', textAlign: 'center', margin: '0.75rem 0' }}>
            En créant votre établissement, vous acceptez nos{' '}
            <Link to="/terms" target="_blank" rel="noopener noreferrer" style={{ color: '#2563eb', textDecoration: 'underline' }}>
              Conditions Générales (CGU)
            </Link>{' '}
            et notre{' '}
            <Link to="/privacy" target="_blank" rel="noopener noreferrer" style={{ color: '#2563eb', textDecoration: 'underline' }}>
              Politique de Confidentialité
            </Link>.
          </p>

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
