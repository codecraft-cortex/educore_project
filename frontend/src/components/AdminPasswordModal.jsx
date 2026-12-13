import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ShieldAlert, Lock, Eye, EyeOff, AlertCircle } from 'lucide-react';
import './AdminPasswordModal.css';

export default function AdminPasswordModal({
  isOpen,
  onClose,
  onConfirm,
  title,
  message,
  confirmLabel,
  loading = false,
  error: externalError = '',
}) {
  const { i18n } = useTranslation();
  const isEn = i18n.language?.startsWith('en');

  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [localError, setLocalError] = useState('');

  if (!isOpen) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!password.trim()) {
      setLocalError(isEn ? 'Password is required' : 'Le mot de passe administrateur est requis');
      return;
    }
    setLocalError('');
    onConfirm(password.trim());
  };

  const currentError = externalError || localError;

  return (
    <div className="apm-overlay" onClick={onClose}>
      <div
        className="apm-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="apm-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="apm-header">
          <div className="apm-icon-badge">
            <ShieldAlert size={24} />
          </div>
          <h3 id="apm-title" className="apm-title">
            {title || (isEn ? 'Admin Password Required' : 'Confirmation Administrateur Requise')}
          </h3>
        </div>

        <p className="apm-message">
          {message ||
            (isEn
              ? 'This is a sensitive and irreversible operation. Please confirm with your administrator password.'
              : 'Cette opération est sensible et irréversible (annulation de reçu / suppression critique). Veuillez saisir votre mot de passe administrateur pour valider.')}
        </p>

        {currentError ? (
          <div className="apm-error" role="alert">
            <AlertCircle size={16} />
            <span>{currentError}</span>
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="apm-form">
          <label className="apm-field-label">
            <span>{isEn ? 'Administrator Password' : 'Mot de passe administrateur'}</span>
            <div className="apm-input-wrap">
              <Lock size={16} className="apm-input-icon" />
              <input
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (localError) setLocalError('');
                }}
                placeholder={isEn ? 'Enter your password' : 'Votre mot de passe actuel'}
                autoFocus
                required
                className="apm-input"
              />
              <button
                type="button"
                className="apm-toggle-pw"
                onClick={() => setShowPassword(!showPassword)}
                tabIndex={-1}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </label>

          <div className="apm-actions">
            <button
              type="button"
              className="apm-btn-cancel"
              onClick={onClose}
              disabled={loading}
            >
              {isEn ? 'Cancel' : 'Annuler'}
            </button>
            <button
              type="submit"
              className="apm-btn-confirm"
              disabled={loading || !password.trim()}
            >
              {loading
                ? (isEn ? 'Verifying...' : 'Vérification...')
                : confirmLabel || (isEn ? 'Confirm Action' : 'Confirmer l’action')}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
