import React from 'react';
import { Link, NavLink } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { Mail, Phone, MapPin } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from './LanguageSelector';
import CodeCraftCredit from './CodeCraftCredit';
import SwooshNavBar from './SwooshNavBar';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import '../pages/Landing.css';
import '../pages/marketing/MarketingPages.css';

function IconWhatsApp({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M17.472 14.382c-.297-.139-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.435 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z" />
    </svg>
  );
}

function IconInstagram({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.85" aria-hidden="true">
      <rect x="3" y="3" width="18" height="18" rx="5" />
      <circle cx="12" cy="12" r="4" />
      <circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none" />
    </svg>
  );
}

function IconLinkedIn({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
    </svg>
  );
}

function IconFacebook({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M24 12.073C24 5.405 18.627 0 12 0S0 5.405 0 12.073C0 18.1 4.388 23.094 10.125 24v-8.437H7.078v-3.49h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.49h-2.796V24C19.612 23.094 24 18.1 24 12.073z" />
    </svg>
  );
}

const SOCIALS = [
  { id: 'whatsapp', label: 'WhatsApp', href: 'https://wa.me/message/JHAVLCBOVFXGI1', Icon: IconWhatsApp },
  { id: 'instagram', label: 'Instagram', href: 'https://instagram.com/educore', Icon: IconInstagram },
  { id: 'linkedin', label: 'LinkedIn', href: 'https://linkedin.com/company/educore', Icon: IconLinkedIn },
  { id: 'facebook', label: 'Facebook', href: 'https://facebook.com/educore', Icon: IconFacebook },
];

const springTap = { type: 'spring', stiffness: 480, damping: 28 };
const easeOut = [0.16, 1, 0.3, 1];

export const MARKETING_NAV = [
  { to: '/demo', labelKey: 'landing.navDemo' },
  { to: '/references', labelKey: 'landing.navReferences' },
];

export function MarketingNavLinks({ className = '' }) {
  const { t } = useTranslation();
  return (
    <nav className={`lp-mkt-nav ${className}`.trim()} aria-label={t('landing.navAria')}>
      {MARKETING_NAV.map(({ to, labelKey }) => (
        <NavLink
          key={to}
          to={to}
          className={({ isActive }) =>
            `lp-mkt-nav-link${isActive ? ' is-active' : ''}`
          }
        >
          {t(labelKey)}
        </NavLink>
      ))}
    </nav>
  );
}

export function MarketingFooter() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;

  return (
    <motion.footer
      className="lp-foot"
      initial={reduced ? false : { opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: easeOut, delay: 0.12 }}
    >
      <div className="lp-foot-waves" aria-hidden="true">
        <svg
          className="lp-foot-wave-svg"
          viewBox="0 0 720 280"
          preserveAspectRatio="xMaxYMid slice"
          xmlns="http://www.w3.org/2000/svg"
        >
          <path className="lp-foot-w1" d="M220 280C300 210 380 40 520 20C620 6 680 40 720 70V280H220Z" />
          <path className="lp-foot-w2" d="M160 280C250 200 360 70 490 55C600 42 670 90 720 130V280H160Z" />
          <path className="lp-foot-w3" d="M90 280C200 195 340 110 470 105C590 100 670 150 720 190V280H90Z" />
          <path className="lp-foot-w4" d="M0 280C140 220 300 165 450 175C580 184 670 220 720 250V280H0Z" />
        </svg>
      </div>

      <div className="lp-foot-inner">
        <div className="lp-foot-brand">
          <img src={logo} alt="EduCore" className="lp-foot-logo" width={160} height={46} />
          <p className="lp-foot-kicker">EduCore</p>
          <p className="lp-foot-tag">Smart School Management System</p>
        </div>

        <div className="lp-foot-contact">
          <div className="lp-foot-page-links">
            <Link className="lp-foot-link" to="/demo">
              <span>{t('landing.navDemo')}</span>
            </Link>
            <Link className="lp-foot-link" to="/references">
              <span>{t('landing.navReferences')}</span>
            </Link>
            <a className="lp-foot-link" href="/#plans">
              <span>{t('landing.ctaPricing')}</span>
            </a>
            <Link className="lp-foot-link" to="/terms">
              <span>{t('landing.navTerms', { defaultValue: 'CGU' })}</span>
            </Link>
            <Link className="lp-foot-link" to="/privacy">
              <span>{t('landing.navPrivacy', { defaultValue: 'Confidentialité & Données' })}</span>
            </Link>
          </div>
          <a className="lp-foot-link" href="mailto:contact@educore.com">
            <Mail size={17} aria-hidden="true" />
            <span>contact@educore.com</span>
          </a>
          <a className="lp-foot-link" href="tel:+237698070143">
            <Phone size={17} aria-hidden="true" />
            <span>+237 698 070 143</span>
          </a>
          <p className="lp-foot-link lp-foot-link--static">
            <MapPin size={17} aria-hidden="true" />
            <span>{t('landing.location')}</span>
          </p>
        </div>

        <div className="lp-foot-aside">
          <div className="lp-foot-cluster">
            <div className="lp-foot-actions" aria-label={t('landing.socialAria')}>
              {SOCIALS.map(({ id, label, href, Icon }) => (
                <a
                  key={id}
                  href={href}
                  className="lp-social"
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={label}
                  title={label}
                >
                  <Icon size={18} aria-hidden="true" />
                </a>
              ))}
            </div>
            <motion.div
              className="lp-foot-login-wrap"
              whileTap={reduced ? undefined : { scale: 0.97 }}
              transition={springTap}
            >
              <Link to="/login" className="lp-btn lp-btn-primary lp-foot-login">
                <span className="lp-btn-shine" aria-hidden="true" />
                {t('landing.schoolLogin')}
              </Link>
            </motion.div>
          </div>
        </div>
      </div>

      <CodeCraftCredit className="ccc-credit--landing" />
    </motion.footer>
  );
}

/**
 * Shared chrome for public marketing satellite pages (/demo, /references).
 */
export default function MarketingShell({ children, titleId }) {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;
  const { languageCode, setLanguage } = useLanguagePreference();

  return (
    <div className="lp lp-mkt">
      <div className="lp-orb lp-orb-1" aria-hidden="true" />
      <div className="lp-orb lp-orb-2" aria-hidden="true" />
      <div className="lp-orb lp-orb-3" aria-hidden="true" />
      <div className="lp-grain" aria-hidden="true" />

      <div className="lp-mkt-top-wrap">
        <SwooshNavBar
          as={motion.header}
          className="lp-top"
          initial={reduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, ease: easeOut }}
        >
          <Link to="/" className="lp-brand" aria-label={t('landing.brandHome')}>
            <img
              src={logo}
              alt="EduCore"
              className="lp-brand-logo"
              width={196}
              height={56}
            />
          </Link>
          <MarketingNavLinks />
          <div className="lp-top-actions">
            <LanguageSelector
              compact
              className="lp-top-lang"
              value={languageCode}
              onChange={setLanguage}
              label={t('common.language')}
            />
            <motion.div whileTap={reduced ? undefined : { scale: 0.97 }} transition={springTap}>
              <Link to="/login" className="lp-btn lp-btn-nav">
                <span className="lp-btn-shine" aria-hidden="true" />
                <span className="lp-btn-nav-label">{t('common.login')}</span>
              </Link>
            </motion.div>
          </div>
        </SwooshNavBar>
      </div>

      <main className="lp-sheet lp-mkt-sheet" aria-labelledby={titleId}>
        {children}
        <MarketingFooter />
      </main>
    </div>
  );
}
