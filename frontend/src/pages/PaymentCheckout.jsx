import React, { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Info } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from '../components/LanguageSelector';
import PhoneField from '../components/PhoneField';
import { formatFcfa } from '../components/PricingSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import {
  processNotchPayPayment,
  verifyNotchPayPayment,
} from '../services/authService';
import './Register.css';
import './PaymentCheckout.css';

const CHANNELS = [
  { id: 'cm.mtn', labelKey: 'payment.channelMtn' },
  { id: 'cm.orange', labelKey: 'payment.channelOrange' },
];

const POLL_MS = 3000;
const POLL_MAX_MS = 180_000;

function goToLogin(navigate, t, { username, schoolName } = {}) {
  navigate('/login', {
    replace: true,
    state: {
      username: username || undefined,
      message: schoolName
        ? t('payment.loginPrefillWithSchool', { school: schoolName })
        : t('payment.successBody'),
    },
  });
}

export default function PaymentCheckout() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const { languageCode, setLanguage } = useLanguagePreference();
  const locale = i18n.language?.startsWith('en') ? 'en-US' : 'fr-FR';

  const navState = location.state || {};
  const initialReference =
    navState.reference || params.get('reference') || params.get('trxref') || '';
  const amount = Number(navState.amount || params.get('amount') || 0);
  const currency = navState.currency || params.get('currency') || 'XAF';
  const initialPhone = navState.phone || params.get('phone') || '';

  const [reference, setReference] = useState(initialReference);
  const [channel, setChannel] = useState('cm.mtn');
  const [phone, setPhone] = useState(initialPhone);
  const [phase, setPhase] = useState('form'); // form | waiting | done | failed
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  const [schoolName, setSchoolName] = useState('');
  const [adminUsername, setAdminUsername] = useState('');
  const [submitting, setSubmitting] = useState(false);
  // Notification idempotence : checkout repris (l'inscription avait déjà
  // créé une demande de paiement, on la reprend au lieu d'en créer une).
  const [notice, setNotice] = useState(
    navState.resumed
      ? t(
        'payment.checkoutResumed',
        'Demande de paiement existante reprise : vous ne serez pas débité deux fois.',
      )
      : '',
  );
  const pollStarted = useRef(0);

  // Préselection MTN / Orange selon le préfixe Cameroun
  useEffect(() => {
    const digits = String(phone || '').replace(/\D/g, '');
    let national = digits;
    if (national.startsWith('237') && national.length >= 12) {
      national = national.slice(3);
    }
    if (national.startsWith('0') && national.length === 10) {
      national = national.slice(1);
    }
    if (national.length < 2) return;
    const p2 = national.slice(0, 2);
    const p3 = national.slice(0, 3);
    if (p2 === '69' || ['655', '656', '657', '658', '659'].includes(p3)) {
      setChannel('cm.orange');
    } else if (
      p2 === '67' ||
      ['650', '651', '652', '653', '654', '680', '681', '682', '683', '684'].includes(p3)
    ) {
      setChannel('cm.mtn');
    }
  }, [phone]);

  useEffect(() => {
    if (!reference) {
      navigate('/register', { replace: true });
    }
  }, [reference, navigate]);

  useEffect(() => {
    if (phase !== 'waiting' || !reference) return undefined;

    let cancelled = false;
    pollStarted.current = Date.now();

    const tick = async () => {
      try {
        const data = await verifyNotchPayPayment(reference);
        if (cancelled) return;
        const st = (data?.status || '').toLowerCase();
        setStatus(st);
        if (st === 'complete') {
          setSchoolName(data?.school?.name || '');
          setAdminUsername(data?.admin_username || '');
          setPhase('done');
          return;
        }
        if (['failed', 'canceled', 'cancelled', 'expired'].includes(st)) {
          setPhase('failed');
          return;
        }
      } catch {
        // keep waiting — network blips are ok while user confirms on phone
      }
      if (Date.now() - pollStarted.current >= POLL_MAX_MS) {
        if (!cancelled) setPhase('failed');
        return;
      }
      if (!cancelled) {
        window.setTimeout(tick, POLL_MS);
      }
    };

    const timer = window.setTimeout(tick, POLL_MS);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [phase, reference]);

  // Après confirmation : redirection login (username prérempli, pas le mot de passe)
  useEffect(() => {
    if (phase !== 'done') return undefined;
    const timer = window.setTimeout(() => {
      goToLogin(navigate, t, {
        username: adminUsername,
        schoolName,
      });
    }, 1200);
    return () => window.clearTimeout(timer);
  }, [phase, adminUsername, schoolName, navigate, t]);

  const phoneDigits = String(phone || '').replace(/\D/g, '');
  const canSubmit =
    Boolean(reference) &&
    Boolean(channel) &&
    phoneDigits.length >= 11 &&
    !submitting;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setError('');
    setNotice('');
    try {
      const data = await processNotchPayPayment({
        reference,
        channel,
        phone,
      });
      if (data?.reference && data.reference !== reference) {
        setReference(data.reference);
      }
      if (data?.resent === false) {
        // Idempotence : la demande avait déjà été envoyée (retry réseau).
        // Pas de nouveau prompt → pas de double confirmation possible.
        setNotice(
          data?.message
          || t('payment.promptAlreadySent', {
            default: 'Demande déjà envoyée : confirmez le paiement sur votre téléphone. Aucun nouveau débit n\'a été créé.',
          }),
        );
      }
      setPhase('waiting');
    } catch (err) {
      const d = err?.response?.data;
      setError(
        String(
          d?.error ||
            d?.detail ||
            t('payment.processFailed'),
        ),
      );
    } finally {
      setSubmitting(false);
    }
  };

  if (!reference) return null;

  return (
    <div className="rg pc">
      <div className="rg-orb rg-orb-1" aria-hidden="true" />
      <div className="rg-orb rg-orb-2" aria-hidden="true" />

      <header className="pc-top">
        <Link to="/" className="rg-brand">
          <img src={logo} alt="EduCore" width={160} height={46} />
        </Link>
        <LanguageSelector
          compact
          value={languageCode}
          onChange={setLanguage}
          label={t('common.language')}
        />
      </header>

      <main className="pc-main">
        <div className="pc-card">
          {phase === 'form' ? (
            <>
              <h1 className="pc-title">{t('payment.checkoutTitle')}</h1>
              <p className="pc-lede">{t('payment.checkoutLede')}</p>
              {amount > 0 ? (
                <p className="pc-amount">
                  {t('payment.amountDue', {
                    amount: formatFcfa(amount, locale),
                  })}
                </p>
              ) : null}

              <form className="pc-form" onSubmit={handleSubmit}>
                <fieldset className="pc-channels">
                  <legend>{t('payment.chooseOperator')}</legend>
                  <div className="pc-channel-row" role="radiogroup">
                    {CHANNELS.map((c) => (
                      <button
                        key={c.id}
                        type="button"
                        role="radio"
                        aria-checked={channel === c.id}
                        className={`pc-channel${channel === c.id ? ' is-active' : ''}`}
                        onClick={() => setChannel(c.id)}
                      >
                        {t(c.labelKey)}
                      </button>
                    ))}
                  </div>
                </fieldset>

                <PhoneField
                  currencyCode={currency}
                  value={phone}
                  onChange={setPhone}
                  label={t('payment.momoPhone')}
                  id="momo-phone"
                />

                {error ? (
                  <p className="pc-error" role="alert">
                    {error}
                  </p>
                ) : null}

                <button
                  type="submit"
                  className="pc-submit"
                  disabled={!canSubmit}
                >
                  {submitting
                    ? t('payment.sendingPrompt')
                    : t('payment.sendPrompt')}
                </button>
              </form>

              <p className="pc-hint">{t('payment.checkoutHint')}</p>
              <Link to="/register" className="pc-back">
                {t('payment.backRegister')}
              </Link>
            </>
          ) : null}

          {phase === 'waiting' ? (
            <>
              <h1 className="pc-title">{t('payment.waitingTitle')}</h1>
              <p className="pc-lede">{t('payment.waitingBody')}</p>
              {notice ? (
                <div
                  role="status"
                  className="pc-notice"
                  style={{
                    display: 'flex', alignItems: 'flex-start', gap: 8,
                    background: '#EFF6FF', border: '1px solid #BFDBFE',
                    color: '#1D4ED8', borderRadius: 12, padding: '10px 14px',
                    fontSize: 14, textAlign: 'left', marginBottom: 10,
                  }}
                >
                  <Info size={16} style={{ marginTop: 2, flexShrink: 0 }} />
                  <span>{notice}</span>
                </div>
              ) : null}
              <div className="pc-pulse" aria-hidden="true" />
              <p className="pc-status">
                {t('payment.statusLabel', { status: status || 'pending' })}
              </p>
              <button
                type="button"
                className="pc-linkish"
                onClick={async () => {
                  try {
                    const data = await verifyNotchPayPayment(reference);
                    const st = (data?.status || '').toLowerCase();
                    setStatus(st);
                    if (st === 'complete') {
                      setSchoolName(data?.school?.name || '');
                      setAdminUsername(data?.admin_username || '');
                      setPhase('done');
                    } else if (
                      ['failed', 'canceled', 'cancelled', 'expired'].includes(st)
                    ) {
                      setPhase('failed');
                    }
                  } catch (err) {
                    setError(
                      String(
                        err?.response?.data?.error || t('payment.verifyFailed'),
                      ),
                    );
                  }
                }}
              >
                {t('payment.refresh')}
              </button>
            </>
          ) : null}

          {phase === 'done' ? (
            <>
              <h1 className="pc-title">{t('payment.successTitle')}</h1>
              <p className="pc-lede">{t('payment.redirectingLogin')}</p>
              {schoolName ? (
                <p className="pc-school">{schoolName}</p>
              ) : null}
              <button
                type="button"
                className="pc-submit"
                onClick={() =>
                  goToLogin(navigate, t, {
                    username: adminUsername,
                    schoolName,
                  })
                }
              >
                {t('payment.goLogin')}
              </button>
            </>
          ) : null}

          {phase === 'failed' ? (
            <>
              <h1 className="pc-title">{t('payment.failedTitle')}</h1>
              <p className="pc-lede">
                {t('payment.statusLabel', { status: status || '—' })}
              </p>
              <button
                type="button"
                className="pc-submit"
                onClick={() => {
                  setPhase('form');
                  setError('');
                  setStatus('');
                }}
              >
                {t('payment.retry')}
              </button>
              <Link to="/register" className="pc-back">
                {t('payment.backRegister')}
              </Link>
            </>
          ) : null}
        </div>
      </main>
    </div>
  );
}
