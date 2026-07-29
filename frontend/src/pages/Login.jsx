import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Eye, EyeOff, BookOpen, ShieldCheck, Zap } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import logo from '../assets/EduCore_Logo_Transparent.png';
import './Login.css';

const FEATURES = [
  { icon: BookOpen, title: 'Gestion académique',  desc: 'Classes, élèves, notes en un seul endroit' },
  { icon: ShieldCheck, title: 'Sécurisé',         desc: 'Données chiffrées et accès contrôlé' },
  { icon: Zap, title: 'Performant',                desc: 'Interface rapide, disponible hors-ligne' },
];

const Login = () => {
  const [username, setUsername]         = useState('');
  const [password, setPassword]         = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError]               = useState('');
  const [isLoading, setIsLoading]       = useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      const result = await login(username, password);
      if (!result?.success) {
        setError(result?.message || 'Identifiants invalides. Vérifiez vos informations.');
        return;
      }
      navigate('/dashboard');
    } catch (err) {
      console.error('Erreur de connexion', err);
      setError('Connexion impossible. Vérifiez votre réseau et réessayez.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-root">
      {/* ── Ambient orbs ── */}
      <div className="login-orb login-orb-1" aria-hidden="true" />
      <div className="login-orb login-orb-2" aria-hidden="true" />
      <div className="login-orb login-orb-3" aria-hidden="true" />

      {/* ── Left panel ── */}
      <div className="login-left">
        <motion.div
          className="login-left-inner"
          initial={{ opacity: 0, x: -40 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.7, ease: [0.23, 1, 0.32, 1] }}
        >
          {/* Brand */}
          <div className="login-brand">
            <img src={logo} alt="EduCore" className="login-logo" />
          </div>

          {/* Hero text */}
          <div className="login-hero">
            <h1 className="login-hero-title">
              Gérez votre école<br />
              <span className="gradient-text">avec élégance.</span>
            </h1>
            <p className="login-hero-sub">
              EduCore est la plateforme tout-en-un pour les établissements scolaires modernes.
            </p>
          </div>

          {/* Feature pills */}
          <motion.div
            className="login-features"
            initial="hidden"
            animate="visible"
            variants={{
              visible: { transition: { staggerChildren: 0.12, delayChildren: 0.4 } }
            }}
          >
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <motion.div
                key={title}
                className="login-feature-card glass"
                variants={{
                  hidden:   { opacity: 0, y: 16 },
                  visible:  { opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.23,1,0.32,1] } }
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

          {/* Testimonial */}
          <blockquote className="login-quote glass">
            <p>"EduCore a transformé la gestion de notre lycée. Tout est centralisé et accessible."</p>
            <footer>— Directeur, Lycée Excellence, Dakar</footer>
          </blockquote>
        </motion.div>
      </div>

      {/* ── Right panel — form ── */}
      <div className="login-right">
        <motion.div
          className="login-form-container glass-card"
          initial={{ opacity: 0, y: 24, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.6, ease: [0.23, 1, 0.32, 1], delay: 0.1 }}
        >
          <div className="login-form-header">
            <h2 className="login-form-title">Connexion</h2>
            <p className="login-form-sub">Entrez vos identifiants pour accéder à votre espace</p>
          </div>

          <form onSubmit={handleSubmit} className="login-form" noValidate>
            {/* Error */}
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

            {/* Username */}
            <div className="login-field">
              <label htmlFor="username" className="login-label">
                Nom d'utilisateur
              </label>
              <input
                id="username"
                name="username"
                type="text"
                autoComplete="username"
                required
                className="login-input"
                placeholder="votre.nom"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>

            {/* Password */}
            <div className="login-field">
              <label htmlFor="password" className="login-label">
                Mot de passe
              </label>
              <div className="login-input-wrap">
                <input
                  id="password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  required
                  className="login-input"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="login-eye-btn"
                  onClick={() => setShowPassword(v => !v)}
                  aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                >
                  {showPassword
                    ? <EyeOff size={16} aria-hidden="true" />
                    : <Eye size={16} aria-hidden="true" />
                  }
                </button>
              </div>
            </div>

            {/* Options */}
            <div className="login-options">
              <label className="login-remember-toggle">
                <input
                  type="checkbox"
                  name="remember-me"
                  id="remember-me"
                  className="login-toggle-input"
                />
                <span className="login-toggle-slider" />
                <span className="login-toggle-label">Se souvenir de moi</span>
              </label>
              <a href="#" className="login-forgot">Mot de passe oublié ?</a>
            </div>

            {/* Submit */}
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
              {isLoading ? 'Connexion en cours...' : 'Se connecter'}
            </motion.button>
          </form>

          <p className="login-footer-text">
            © {new Date().getFullYear()} EduCore — Tous droits réservés
          </p>
        </motion.div>
      </div>
    </div>
  );
};

export default Login;
