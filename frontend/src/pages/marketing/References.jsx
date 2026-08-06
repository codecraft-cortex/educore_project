import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { Quote } from 'lucide-react';
import MarketingShell from '../../components/MarketingShell';
import MorphingIcon from '../../components/MorphingIcon';
import './MarketingPages.css';

const easeOut = [0.16, 1, 0.3, 1];

const METRICS = [
  { id: 'schools', valueKey: 'references.metrics.schools.value', labelKey: 'references.metrics.schools.label' },
  { id: 'pilots', valueKey: 'references.metrics.pilots.value', labelKey: 'references.metrics.pilots.label' },
  { id: 'modules', valueKey: 'references.metrics.modules.value', labelKey: 'references.metrics.modules.label' },
];

const TESTIMONIAL_IDS = ['director', 'accountant', 'surveillant'];

export default function References() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;

  const enter = (delay = 0) =>
    reduced
      ? undefined
      : {
          initial: { opacity: 0, y: 10 },
          animate: { opacity: 1, y: 0 },
          transition: { duration: 0.45, ease: easeOut, delay },
        };

  return (
    <MarketingShell titleId="mp-ref-title">
      <motion.header className="mp-page-head" {...enter(0.04)}>
        <p className="mp-kicker">{t('references.kicker')}</p>
        <h1 id="mp-ref-title" className="mp-title">
          {t('references.title')}
        </h1>
        <p className="mp-lede">{t('references.lede')}</p>
        <div className="mp-cta-row">
          <Link to="/register" className="lp-btn lp-btn-primary lp-btn-cta">
            <span className="lp-btn-shine" aria-hidden="true" />
            <span>{t('landing.ctaCreate')}</span>
            <span className="lp-btn-glyph">
              <MorphingIcon name="arrow" size={20} color="#ffffff" />
            </span>
          </Link>
          <Link to="/demo" className="lp-btn lp-btn-outline">
            {t('landing.navDemo')}
          </Link>
        </div>
      </motion.header>

      <motion.section className="mp-metrics" aria-label={t('references.metricsAria')} {...enter(0.08)}>
        {METRICS.map((m) => (
          <div key={m.id} className="mp-metric lp-glass lp-glass-tile">
            <p className="mp-metric-value">{t(m.valueKey)}</p>
            <p className="mp-metric-label">{t(m.labelKey)}</p>
          </div>
        ))}
      </motion.section>

      <motion.section
        className="mp-pilot lp-glass lp-glass-tile"
        aria-labelledby="mp-pilot-title"
        {...enter(0.12)}
      >
        <p className="mp-pilot-badge">{t('references.pilotBadge')}</p>
        <h2 id="mp-pilot-title" className="mp-pilot-title">
          {t('references.pilotTitle')}
        </h2>
        <p className="mp-pilot-lede">{t('references.pilotLede')}</p>
      </motion.section>

      <motion.section
        className="mp-quote-grid"
        aria-label={t('references.quotesAria')}
        {...enter(0.16)}
      >
        {TESTIMONIAL_IDS.map((id) => (
          <blockquote key={id} className="mp-quote lp-glass lp-glass-tile">
            <Quote className="mp-quote-mark" size={22} aria-hidden="true" />
            <p className="mp-quote-text">{t(`references.quotes.${id}.text`)}</p>
            <footer className="mp-quote-foot">
              <cite className="mp-quote-name">
                {t(`references.quotes.${id}.name`)}
              </cite>
              <span className="mp-quote-role">
                {t(`references.quotes.${id}.role`)}
              </span>
            </footer>
          </blockquote>
        ))}
      </motion.section>

      <motion.aside className="mp-band lp-glass lp-glass-tile" {...enter(0.2)}>
        <div className="mp-band-copy">
          <h2 className="mp-band-title">{t('references.bandTitle')}</h2>
          <p className="mp-band-lede">{t('references.bandLede')}</p>
        </div>
        <Link to="/register" className="lp-btn lp-btn-primary">
          <span className="lp-btn-shine" aria-hidden="true" />
          {t('landing.ctaCreate')}
        </Link>
      </motion.aside>
    </MarketingShell>
  );
}
