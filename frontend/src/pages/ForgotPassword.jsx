import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { KeyRound } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from '../components/LanguageSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { requestPasswordReset } from '../services/authService';
import '../public-theme.css';
import './Login.css';

const ForgotPassword = () => {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const [identifier, setIdentifier] = useState('');
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleRequest = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setIsLoading(true);
    try {
      const data = await requestPasswordReset({
        email: identifier.trim(),
        reason: reason.trim() || undefined,
      });
      setInfo(data?.message || t('forgotPassword.requestSent'));
      setIdentifier('');
      setReason('');
    } catch (err) {
      const data = err.response?.data;
      setError(
        data?.error
        || data?.email?.[0]
        || data?.reason?.[0]
        || t('forgotPassword.requestError'),
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-root pub-root login-root--centered">
      <div className="login-orb login-orb-1" aria-hidden="true" />
      <div className="login-orb login-orb-2" aria-hidden="true" />
      <div className="login-orb login-orb-3" aria-hidden="true" />

      <div className="login-right login-right--centered">
        <motion.div
          className="login-form-container"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, ease: [0.23, 1, 0.32, 1] }}
        >
          <div className="login-form-header">
            <div className="login-form-head-row">
              <Link to="/" className="login-forgot-brand" aria-label={t('landing.brandHome')}>
                <img src={logo} alt="EduCore" className="login-forgot-logo" />
              </Link>
              <LanguageSelector
                compact
                value={languageCode}
                onChange={setLanguage}
                label={t('common.language')}
              />
            </div>
            <div className="login-forgot-title">
              <span className="login-forgot-icon" aria-hidden="true">
                <KeyRound size={18} />
              </span>
              <h1 className="login-form-title">{t('forgotPassword.title')}</h1>
            </div>
            <p className="login-form-sub">{t('forgotPassword.requestSubtitle')}</p>
          </div>

          {error ? (
            <div className="login-error" role="alert">{error}</div>
          ) : null}
          {info ? (
            <div className="login-error is-ok" role="status">{info}</div>
          ) : null}

          <form onSubmit={handleRequest} className="login-form">
            <div className="login-field">
              <label htmlFor="reset-identifier" className="login-label">
                {t('forgotPassword.identifierLabel')}
              </label>
              <input
                id="reset-identifier"
                name="email"
                type="text"
                autoComplete="username"
                required
                className="login-input"
                placeholder={t('forgotPassword.identifierPlaceholder')}
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
              />
            </div>

            <div className="login-field">
              <label htmlFor="reset-reason" className="login-label">
                {t('forgotPassword.reasonLabel')}
              </label>
              <textarea
                id="reset-reason"
                name="reason"
                rows={3}
                className="login-input"
                placeholder={t('forgotPassword.reasonPlaceholder')}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </div>

            <motion.button
              type="submit"
              className="login-submit"
              disabled={isLoading}
              whileTap={{ scale: 0.98 }}
              transition={{ duration: 0.1 }}
            >
              {isLoading ? <span className="login-spinner" aria-hidden="true" /> : null}
              {isLoading ? t('forgotPassword.sending') : t('forgotPassword.submitRequest')}
            </motion.button>
          </form>

          <p className="login-register">
            <Link to="/login">{t('forgotPassword.backToLogin')}</Link>
            {' · '}
            <Link to="/">{t('common.backToHome')}</Link>
          </p>
        </motion.div>
      </div>
    </div>
  );
};

export default ForgotPassword;
