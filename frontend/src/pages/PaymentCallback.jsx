import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { verifyNotchPayPayment } from '../services/authService';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from '../components/LanguageSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';

export default function PaymentCallback() {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const [params] = useSearchParams();
  const [state, setState] = useState({ loading: true, data: null, error: '' });

  const reference =
    params.get('reference') ||
    params.get('trxref') ||
    params.get('trx_ref') ||
    '';

  useEffect(() => {
    if (!reference) {
      setState({ loading: false, data: null, error: t('payment.missingReference') });
      return undefined;
    }

    let cancelled = false;
    (async () => {
      try {
        const data = await verifyNotchPayPayment(reference);
        if (!cancelled) setState({ loading: false, data, error: '' });
      } catch (err) {
        const msg =
          err?.response?.data?.error || t('payment.verifyFailed');
        if (!cancelled) setState({ loading: false, data: null, error: String(msg) });
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [reference, t]);

  const status = state.data?.status;
  const ok = status === 'complete';
  const pending = status === 'pending';

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 bg-slate-50">
      <div className="w-full max-w-md flex justify-end mb-3">
        <LanguageSelector
          compact
          value={languageCode}
          onChange={setLanguage}
          label={t('common.language')}
        />
      </div>
      <Link to="/" className="mb-8">
        <img src={logo} alt="EduCore" width={180} height={52} />
      </Link>
      <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl p-8 shadow-sm text-center">
        {state.loading ? (
          <p className="text-slate-600">{t('payment.checking')}</p>
        ) : state.error ? (
          <>
            <h1 className="text-xl font-bold text-slate-900 mb-2">{t('payment.failedTitle')}</h1>
            <p className="text-sm text-red-600 mb-6">{state.error}</p>
            <Link to="/register" className="text-primary font-medium hover:underline">
              {t('payment.backRegister')}
            </Link>
          </>
        ) : ok ? (
          <>
            <h1 className="text-xl font-bold text-slate-900 mb-2">{t('payment.successTitle')}</h1>
            <p className="text-sm text-slate-600 mb-2">{t('payment.successBody')}</p>
            {state.data?.school?.name ? (
              <p className="text-sm font-medium text-slate-800 mb-6">
                {state.data.school.name}
              </p>
            ) : (
              <div className="mb-6" />
            )}
            <Link
              to="/login"
              state={{
                username: state.data?.admin_username || undefined,
                message: state.data?.school?.name
                  ? t('payment.loginPrefillWithSchool', {
                      school: state.data.school.name,
                    })
                  : t('payment.successBody'),
              }}
              className="inline-flex items-center justify-center px-5 py-2.5 rounded-lg bg-primary text-white font-medium"
            >
              {t('payment.goLogin')}
            </Link>
          </>
        ) : pending ? (
          <>
            <h1 className="text-xl font-bold text-slate-900 mb-2">{t('payment.pendingTitle')}</h1>
            <p className="text-sm text-slate-600 mb-6">{t('payment.pendingBody')}</p>
            <button
              type="button"
              className="text-primary font-medium hover:underline"
              onClick={() => window.location.reload()}
            >
              {t('payment.refresh')}
            </button>
          </>
        ) : (
          <>
            <h1 className="text-xl font-bold text-slate-900 mb-2">{t('payment.failedTitle')}</h1>
            <p className="text-sm text-slate-600 mb-6">
              {t('payment.statusLabel', { status: status || '—' })}
            </p>
            <Link to="/register" className="text-primary font-medium hover:underline">
              {t('payment.backRegister')}
            </Link>
          </>
        )}
      </div>
    </div>
  );
}
