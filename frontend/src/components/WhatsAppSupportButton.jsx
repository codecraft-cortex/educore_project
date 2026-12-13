import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { MessageCircle, X, ExternalLink, Headphones } from 'lucide-react';
import './WhatsAppSupportButton.css';

const WHATSAPP_URL = 'https://wa.me/message/JHAVLCBOVFXGI1';

export default function WhatsAppSupportButton() {
  const { i18n } = useTranslation();
  const isEn = i18n.language?.startsWith('en');
  const [isOpen, setIsOpen] = useState(false);
  const [isDismissed, setIsDismissed] = useState(false);

  useEffect(() => {
    try {
      if (sessionStorage.getItem('educore_wa_support_dismissed') === '1') {
        setIsDismissed(true);
      }
    } catch {
      // Ignore storage errors
    }
  }, []);

  const handleDismiss = (e) => {
    e.stopPropagation();
    setIsDismissed(true);
    try {
      sessionStorage.setItem('educore_wa_support_dismissed', '1');
    } catch {
      // Ignore storage errors
    }
  };

  if (isDismissed) return null;

  return (
    <div className="wa-support-root">
      {isOpen ? (
        <div className="wa-support-card" role="dialog" aria-label={isEn ? 'WhatsApp Support' : 'Support WhatsApp'}>
          <div className="wa-card-header">
            <div className="wa-header-brand">
              <div className="wa-avatar">
                <Headphones size={18} />
              </div>
              <div>
                <strong className="wa-brand-name">EduCore Support</strong>
                <span className="wa-status-badge">
                  <span className="wa-status-dot" />
                  {isEn ? 'Online on WhatsApp' : 'En ligne sur WhatsApp'}
                </span>
              </div>
            </div>
            <button
              type="button"
              className="wa-close-btn"
              onClick={() => setIsOpen(false)}
              aria-label={isEn ? 'Close' : 'Fermer'}
            >
              <X size={16} />
            </button>
          </div>

          <div className="wa-card-body">
            <p className="wa-message-bubble">
              {isEn
                ? 'Hello! Need help setting up EduCore or have a question about our features? Chat directly with an advisor.'
                : 'Bonjour ! Besoin d’aide pour configurer votre école ou une question sur une fonctionnalité ? Échangez directement avec notre équipe.'}
            </p>
          </div>

          <div className="wa-card-footer">
            <a
              href={WHATSAPP_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="wa-chat-btn"
              onClick={() => setIsOpen(false)}
            >
              <MessageCircle size={18} />
              <span>{isEn ? 'Start WhatsApp Chat' : 'Démarrer la discussion'}</span>
              <ExternalLink size={14} className="wa-ext-icon" />
            </a>
          </div>
        </div>
      ) : (
        <div className="wa-btn-group">
          <button
            type="button"
            className="wa-floating-btn"
            onClick={() => setIsOpen(true)}
            aria-label={isEn ? 'Open WhatsApp Support' : 'Ouvrir le support WhatsApp'}
            title={isEn ? 'EduCore WhatsApp Support' : 'Support WhatsApp EduCore'}
          >
            <span className="wa-ping" />
            <MessageCircle size={24} />
          </button>
          <button
            type="button"
            className="wa-dismiss-btn"
            onClick={handleDismiss}
            title={isEn ? 'Hide for this session' : 'Masquer pour cette session'}
            aria-label={isEn ? 'Hide' : 'Masquer'}
          >
            <X size={12} />
          </button>
        </div>
      )}
    </div>
  );
}
