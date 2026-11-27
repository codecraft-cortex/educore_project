import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { Eye, EyeOff, BookOpen, ShieldCheck, Zap } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import logo from '../assets/EduCore_Logo_Transparent.png';
import managementBg from '../assets/management.png';
import LanguageSelector from '../components/LanguageSelector';
import CodeCraftCredit from '../components/CodeCraftCredit';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { homePathForRole } from '../utils/portal';
import posthog, { isPostHogConfigured } from '../posthog';
import './Login.css';

const Login = () => {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const location = useLocation();
  const prefillUsername =
    location.state?.username ||
    new URLSearchParams(location.search).get('username') ||
    '';
  const [username, setUsername] = useState(prefillUsername);
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState(location.state?.message || '');
  const [isLoading, setIsLoading] = useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();

  const FEATURES = [
    { icon: BookOpen, title: t('login.featureAcademicTitle'), desc: t('login.featureAcademicDesc') },
    { icon: ShieldCheck, title: t('login.featureSecureTitle'), desc: t('login.featureSecureDesc') },
    { icon: Zap, title: t('login.featureFastTitle'), desc: t('login.featureFastDesc') },
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      const result = await login(username, password, rememberMe);
      if (!result.success) {
        if (result.platformLogin) {
          navigate('/login/platform', {
            state: { message: result.message, username },
          });
          return;
        }
        setError(result.message || t('errors.invalidCredentials'));
        return;
      }
      if (isPostHogConfigured) posthog.capture('school_login_succeeded', {
        active_role: result.activeRole,
        needs_school_selection: Boolean(result.needsSchoolSelection),
      });
      if (result.needsSchoolSelection) {
        navigate('/select-school');
      } else {
        navigate(homePathForRole(result.activeRole));
      }
    } catch {
      setError(t('errors.invalidCredentials'));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-root">
      <div className="login-orb login-orb-1" aria-hidden="true" />
      <div className="login-orb login-orb-2" aria-hidden="true" />
      <div className="login-orb login-orb-3" aria-hidden="true" />

      <div
        className="login-left"
        style={{ '--login-bg-image': `url(${managementBg})` }}
      >
        <motion.div
          className="login-left-inner"
          initial={{ opacity: 0, x: -40 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.7, ease: [0.23, 1, 0.32, 1] }}
        >
          <div className="login-brand">
            <Link to="/" aria-label={t('landing.brandHome')}>
              <img src={logo} alt="EduCore" className="login-logo" />
            </Link>
          </div>

          <div className="login-hero">
            <h1 className="login-hero-title">
              {t('login.heroTitle')}<br />
              <span className="gradient-text">{t('login.heroTitleAccent')}</span>
            </h1>
            <p className="login-hero-sub">{t('login.heroSub')}</p>
          </div>

          <motion.div
            className="login-features"
            initial="hidden"
            animate="visible"
            variants={{
              visible: { transition: { staggerChildren: 0.12, delayChildren: 0.4 } },
            }}
          >
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <motion.div
                key={title}
                className="login-feature-card glass"
                variants={{
                  hidden: { opacity: 0, y: 16 },
                  visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.23, 1, 0.32, 1] } },
                }}
              >
                <div className="login-feature-icon">
                  <Icon size={18} aria-hidden="true" />
                </div>
                <div>
                  <p className="login-feature-title">{title}</p>
                  <p className="login-feature-desc">{desc}</p>
                </div>
              </motion.div>
            ))}
          </motion.div>

          <p className="login-quote-note">{t('login.roleNote')}</p>
        </motion.div>
      </div>

      <div className="login-right">
        <motion.div
          className="login-form-container glass-card"
          initial={{ opacity: 0, y: 24, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.6, ease: [0.23, 1, 0.32, 1], delay: 0.1 }}
        >
          <div className="login-form-header">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
              <div>
                <h2 className="login-form-title">{t('login.title')}</h2>
                <p className="login-form-sub">{t('login.subtitle')}</p>
              </div>
              <LanguageSelector
                compact
                value={languageCode}
                onChange={setLanguage}
                label={t('common.language')}
              />
            </div>
          </div>

          <form onSubmit={handleSubmit} className="login-form" noValidate>
            <AnimatePresence>
              {info && !error && (
                <motion.div
                  className="login-error"
                  style={{ background: '#ECFDF5', color: '#065F46', borderColor: '#A7F3D0' }}
                  initial={{ opacity: 0, height: 0, scale: 0.97 }}
                  animate={{ opacity: 1, height: 'auto', scale: 1 }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.25 }}
                >
                  {info}
                </motion.div>
              )}
            </AnimatePresence>

            <AnimatePresence>
              {error && (
                <motion.div
                  className="login-error"
                  initial={{ opacity: 0, height: 0, scale: 0.97 }}
                  animate={{ opacity: 1, height: 'auto', scale: 1 }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.25 }}
                >
                  {error}
                </motion.div>
              )}
            </AnimatePresence>

            <div className="login-field">
              <label htmlFor="username" className="login-label">
                {t('common.username')}
              </label>
              <input
                id="username"
                name="username"
                type="text"
                autoComplete="username"
                required
                className="login-input"
                placeholder={t('login.usernamePlaceholder')}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>

            <div className="login-field">
              <label htmlFor="password" className="login-label">
                {t('common.password')}
              </label>
              <div className="login-input-wrap">
                <input
                  id="password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  required
                  className="login-input"
                  placeholder={t('login.passwordPlaceholder')}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="login-eye-btn"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? t('login.hidePassword') : t('login.showPassword')}
                >
                  {showPassword
                    ? <EyeOff size={16} aria-hidden="true" />
                    : <Eye size={16} aria-hidden="true" />
                  }
                </button>
              </div>
            </div>

            <div className="login-options">
              <label className="login-remember-toggle">
                <input
                  type="checkbox"
                  name="remember-me"
                  id="remember-me"
                  className="login-toggle-input"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                />
                <span className="login-toggle-slider" />
                <span className="login-toggle-label">{t('login.rememberMe')}</span>
              </label>
              <Link to="/forgot-password" className="login-forgot">
                {t('login.forgotPassword')}
              </Link>
            </div>

            <motion.button
              type="submit"
              className="login-submit"
              disabled={isLoading}
              whileTap={{ scale: 0.98 }}
              transition={{ duration: 0.1 }}
            >
              {isLoading ? (
                <span className="login-spinner" aria-hidden="true" />
              ) : null}
              {isLoading ? t('login.submitting') : t('login.submit')}
            </motion.button>
          </form>

          <p className="login-register">
            {t('login.newSchool')}{' '}
            <Link to="/register">{t('login.seePricing')}</Link>
          </p>

          <div className="login-home-wrap">
            <Link to="/" className="login-home-box">
              {t('common.backToHome')}
            </Link>
          </div>

          <CodeCraftCredit className="ccc-credit--app" />
          <p className="login-footer-text">
            {t('common.copyright', { year: new Date().getFullYear() })}
          </p>
        </motion.div>
      </div>
    </div>
  );
};

export default Login;
