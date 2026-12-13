import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { Inbox } from 'lucide-react';
import './dashkit.css';

/**
 * Kit de composition des tableaux de bord (espace école).
 *
 * Panneaux, en-têtes, pieds de statistiques, segmentés de période et états
 * vides partagent ici le même vocabulaire visuel — Dashboard, Élèves,
 * Finances et Pédagogie l'utilisent, ce qui évite quatre styles concurrents.
 *
 * Motion : entrée en fade + y uniquement, coupée par prefers-reduced-motion.
 */

const EASE = [0.23, 1, 0.32, 1];

/* ── Panneau ─────────────────────────────────────────────────────────────── */
export function Panel({
  as = 'section',
  tone = '#2563EB',
  eyebrow,
  title,
  subtitle,
  action,
  footer,
  className = '',
  bodyClassName = '',
  delay = 0,
  reduced = false,
  children,
  ...rest
}) {
  const prefersReduced = useReducedMotion();
  const rm = reduced || !!prefersReduced;
  // motion[as] couvre div / section / article / aside — un seul composant,
  // une seule logique reduced-motion.
  const Tag = motion[as] || motion.section;

  return (
    <Tag
      className={`dp-card ${className}`.trim()}
      style={{ '--dp-tone': tone }}
      initial={rm ? false : { opacity: 0, y: 16 }}
      animate={rm ? undefined : { opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: EASE, delay }}
      {...rest}
    >
      {title || eyebrow || action ? (
        <header className="dp-head">
          <div className="dp-head-titles">
            {eyebrow ? <p className="dp-eyebrow">{eyebrow}</p> : null}
            {title ? <h2 className="dp-title">{title}</h2> : null}
            {subtitle ? <p className="dp-sub">{subtitle}</p> : null}
          </div>
          {action ? <div className="dp-action">{action}</div> : null}
        </header>
      ) : null}

      <div className={`dp-body ${bodyClassName}`.trim()}>{children}</div>

      {footer ? <div className="dp-foot">{footer}</div> : null}
    </Tag>
  );
}

/* ── Item de pied de statistiques ────────────────────────────────────────── */
export function Stat({ label, value, title }) {
  return (
    <div className="dp-foot-item" title={title}>
      <span className="dp-foot-label">{label}</span>
      <span className="dp-foot-value">{value}</span>
    </div>
  );
}

/* ── En-tête compact (hors panneau) ──────────────────────────────────────── */
export function SectionHead({ eyebrow, title, subtitle, action, className = '' }) {
  return (
    <div className={`dp-section-head ${className}`.trim()}>
      <div className="dp-head-titles">
        {eyebrow ? <p className="dp-eyebrow">{eyebrow}</p> : null}
        <h2 className="dp-title dp-title--lg">{title}</h2>
        {subtitle ? <p className="dp-sub">{subtitle}</p> : null}
      </div>
      {action ? <div className="dp-action">{action}</div> : null}
    </div>
  );
}

/* ── Sélecteur de période en pastilles ───────────────────────────────────── */
export function Segmented({ options, value, onChange, label }) {
  return (
    <div className="dp-seg" role="group" aria-label={label}>
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          className={`dp-seg-btn${o.value === value ? ' is-active' : ''}`}
          aria-pressed={o.value === value}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

/* ── État vide ───────────────────────────────────────────────────────────── */
export function Empty({ icon: Icon = Inbox, title, hint, tone }) {
  const style = tone ? { '--dp-tone': tone } : undefined;
  return (
    <div className="dp-empty" style={style}>
      <span className="dp-empty-icon" aria-hidden="true">
        <Icon size={22} strokeWidth={1.9} />
      </span>
      {title ? <p className="dp-empty-title">{title}</p> : null}
      {hint ? <p className="dp-empty-hint">{hint}</p> : null}
    </div>
  );
}

/* ── Légende ─────────────────────────────────────────────────────────────── */
export function Legend({ items }) {
  return (
    <div className="dp-legend">
      {items.map((it) => (
        <span className="dp-legend-item" key={it.label}>
          <span
            className="dp-legend-dot"
            style={{ background: it.color }}
            aria-hidden="true"
          />
          {it.label}
          {it.value != null ? (
            <span className="dp-legend-value">{it.value}</span>
          ) : null}
        </span>
      ))}
    </div>
  );
}

/* ── Tuile KPI ─────────────────────────────────────────────────────────────
   Même signature pour tous les tableaux de bord : sur-titre discret, valeur
   enorme en chiffres tabuliques, pastille d'icône tonale. `value` accepte un
   nœud (CountUp) pour que les compteurs restent pilotés par la page.        */
export function KpiTile({
  icon,
  tone = '#2563EB',
  label,
  value,
  sub,
  subTone,
  loading = false,
  delay = 0,
  className = '',
  reduced = false,
}) {
  const prefersReduced = useReducedMotion();
  const rm = reduced || !!prefersReduced;
  const style = { '--kpi-tone': tone };
  if (subTone) style['--kpi-sub'] = subTone;

  return (
    <motion.article
      className={`kpi-tile ${className}`.trim()}
      style={style}
      initial={rm ? false : { opacity: 0, y: 18 }}
      animate={rm ? undefined : { opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: EASE, delay }}
    >
      <div className="kpi-tile-top">
        <span className="kpi-tile-label">{label}</span>
        <span className="kpi-tile-icon" aria-hidden="true">{icon}</span>
      </div>
      {loading ? (
        <span className="skeleton kpi-tile-skeleton" />
      ) : (
        <span className="kpi-tile-value">{value}</span>
      )}
      {loading ? (
        <span className="skeleton kpi-tile-skeleton kpi-tile-skeleton--sub" />
      ) : sub ? (
        <span className="kpi-tile-sub">{sub}</span>
      ) : null}
    </motion.article>
  );
}
