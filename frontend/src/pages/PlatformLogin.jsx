import React, { useState } from 'react';
import { Link, Navigate, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import LanguageSelector from '../components/LanguageSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { Eye, EyeOff, Shield, Lock } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import posthog, { isPostHogConfigured } from '../posthog';
import './PlatformLogin.css';

const PlatformLogin = () => {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const location = useLocation();
  const [username, setUsername] = useState(location.state?.username || '');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [info] = useState(location.state?.message || '');
  const [isLoading, setIsLoading] = useState(false);
  const navigate = useNavigate();
  const { user, loading, platformLogin } = useAuth();

  if (!loading && user?.role === 'super_admin') {
    return <Navigate to="/superadmin" replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      const result = await platformLogin(username, password);
      if (!result.success) {
        setError(result.message || t('errors.invalidCredentials'));
        return;
      }
      if (isPostHogConfigured) posthog.capture('platform_login_succeeded');
      const dest = location.state?.from?.pathname?.startsWith('/superadmin')
        ? location.state.from.pathname
        : '/superadmin';
      navigate(dest, { replace: true });
    } catch {
      setError(t('errors.invalidCredentials'));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="pl-root">
      <div className="pl-grid" aria-hidden="true" />
      <div className="pl-orb pl-orb-a" aria-hidden="true" />
      <div className="pl-orb pl-orb-b" aria-hidden="true" />

      <div className="pl-shell">
        <aside className="pl-aside" aria-hidden="true">
          <div className="pl-aside-inner">
            <div className="pl-aside-brand">
              <Link to="/" aria-label={t('landing.brandHome')}>
                <img src={logo} alt="" className="pl-aside-logo" />
              </Link>
              <p className="pl-aside-kicker">{t('platformLogin.kicker')}</p>
              <h1 className="pl-aside-title">{t('platformLogin.asideTitle')}</h1>
              <p className="pl-aside-lede">{t('platformLogin.asideLede')}</p>
            </div>
            <div className="pl-aside-footer">
              <Lock size={14} aria-hidden="true" />
              <span>{t('platformLogin.secureNote')}</span>
            </div>
          </div>
        </aside>

        <div className="pl-panel">
          <div className="pl-mobile-brand">
            <Link to="/" aria-label={t('landing.brandHome')}>
              <img src={logo} alt="EduCore" />
            </Link>
          </div>

          <header className="pl-header">
            <div className="pl-header-top">
              <p className="pl-badge">
                <Shield size={14} aria-hidden="true" />
                {t('platformLogin.badge')}
              </p>
              <LanguageSelector
                compact
                value={languageCode}
                onChange={setLanguage}
                label={t('common.language')}
              />
            </div>
            <h2 className="pl-title">{t('platformLogin.title')}</h2>
            <p className="pl-sub">{t('platformLogin.lede')}</p>
          </header>

          {info ? (
            <div className="pl-alert pl-alert-info" role="status">
              {info}
            </div>
          ) : null}
          {error ? (
            <div className="pl-alert pl-alert-error" role="alert">
              {error}
            </div>
          ) : null}

          <form onSubmit={handleSubmit} className="pl-form" noValidate>
            <div className="pl-field">
              <label className="pl-label" htmlFor="plat-user">
                {t('common.username')}
              </label>
              <input
                id="plat-user"
                className="pl-input"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                placeholder={t('login.usernamePlaceholder')}
                required
              />
            </div>

            <div className="pl-field">
              <label className="pl-label" htmlFor="plat-pass">
                {t('common.password')}
              </label>
              <div className="pl-input-wrap">
                <input
                  id="plat-pass"
                  type={showPassword ? 'text' : 'password'}
                  className="pl-input"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                  placeholder={t('login.passwordPlaceholder')}
                  required
                />
                <button
                  type="button"
                  className="pl-eye"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? t('login.hidePassword') : t('login.showPassword')}
                >
                  {showPassword ? <EyeOff size={16} aria-hidden="true" /> : <Eye size={16} aria-hidden="true" />}
                </button>
              </div>
            </div>

            <button type="submit" className="pl-submit" disabled={isLoading}>
              {isLoading ? <span className="pl-spinner" aria-hidden="true" /> : null}
              {isLoading ? t('login.submitting') : t('platformLogin.submit')}
            </button>
          </form>

          <p className="pl-footer">
            <Link to="/">{t('common.backToHome')}</Link>
            {' · '}
            <Link to="/login">{t('platformLogin.backSchool')}</Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export default PlatformLogin;
