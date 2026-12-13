import React, { useEffect, useMemo, useRef, useState } from 'react';
import { motion, useInView, useReducedMotion, useScroll, useSpring } from 'framer-motion';

/**
 * Blocs de motion réutilisés par la Landing.
 *
 * Règles de performance respectées :
 *  - uniquement transform / opacity / filter court (pas de width, top, background)
 *  - springs framer-motion (compositing GPU, hors main thread)
 *  - `reduced` (prefers-reduced-motion) coupe toute animation
 */

const EASE = [0.16, 1, 0.3, 1];
const SPRING_TILT = { stiffness: 180, damping: 20, mass: 0.55 };
const SPRING_SOFT = { stiffness: 220, damping: 24, mass: 0.5 };

/* ═══════════════════════════════════════════════════════════════════════
   Typographie cinétique — révélation mot à mot sous masque
   ═══════════════════════════════════════════════════════════════════════ */

export function KineticWords({
  text,
  className = '',
  delay = 0,
  stagger = 0.06,
  duration = 0.75,
  reduced = false,
  ...rest
}) {
  const words = String(text ?? '').split(/\s+/).filter(Boolean);
  return (
    <span className={`kw-line ${className}`.trim()} {...rest}>
      <span className="lp-sr">{text}</span>
      {words.map((word, i) => (
        <span className="kw" key={`${word}-${i}`} aria-hidden="true">
          <motion.span
            className="kw-in"
            initial={reduced ? false : { y: '118%' }}
            animate={reduced ? undefined : { y: '0%' }}
            transition={{ duration, ease: EASE, delay: delay + i * stagger }}
          >
            {word}
          </motion.span>
        </span>
      ))}
    </span>
  );
}

/* ═══════════════════════════════════════════════════════════════════════
   Typographie cinétique — lettre à lettre (marque)
   ═══════════════════════════════════════════════════════════════════════ */

export function KineticLetters({
  text,
  className = '',
  delay = 0,
  stagger = 0.05,
  reduced = false,
  ...rest
}) {
  const chars = String(text ?? '').split('');
  return (
    <span className={`kl-line ${className}`.trim()} {...rest}>
      <span className="lp-sr">{text}</span>
      {chars.map((c, i) => (
        <span className="kl" key={`${c}-${i}`} aria-hidden="true">
          <motion.span
            className="kl-in"
            initial={reduced ? false : { y: '112%', opacity: 0 }}
            animate={reduced ? undefined : { y: '0%', opacity: 1 }}
            transition={{ duration: 0.7, ease: EASE, delay: delay + i * stagger }}
          >
            {c}
          </motion.span>
        </span>
      ))}
    </span>
  );
}

/* ═══════════════════════════════════════════════════════════════════════
   Tilt 3D + glare spéculaire suivant le pointeur

   `as` permet de rendre un motion.button (valeurs) ou un motion.div
   (carte specimen). Les handlers passés (focus, mouse…) sont préservés.
   ═══════════════════════════════════════════════════════════════════════ */

export function TiltCard({
  as = 'div',
  children,
  className = '',
  reduced = false,
  max = 7,
  lift = 5,
  glare = true,
  glareStrength = 0.55,
  onPointerMove,
  onPointerLeave,
  style,
  ...rest
}) {
  const Comp = motion[as] || motion.div;
  const ref = useRef(null);

  const rx = useSpring(0, SPRING_TILT);
  const ry = useSpring(0, SPRING_TILT);
  const ty = useSpring(0, SPRING_TILT);
  const gx = useSpring(0, SPRING_TILT);
  const gy = useSpring(0, SPRING_TILT);
  const go = useSpring(0, SPRING_SOFT);

  const handleMove = (event) => {
    onPointerMove?.(event);
    if (reduced || event.pointerType === 'touch') return;
    const el = ref.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const px = (event.clientX - rect.left) / rect.width;
    const py = (event.clientY - rect.top) / rect.height;
    ry.set((px - 0.5) * 2 * max);
    rx.set(-(py - 0.5) * 2 * max);
    ty.set(-lift);
    gx.set((px - 0.5) * rect.width);
    gy.set((py - 0.5) * rect.height);
    go.set(glareStrength);
  };

  const handleLeave = (event) => {
    onPointerLeave?.(event);
    rx.set(0);
    ry.set(0);
    ty.set(0);
    gx.set(0);
    gy.set(0);
    go.set(0);
  };

  if (reduced) {
    return (
      <Comp className={className} style={style} {...rest}>
        {children}
      </Comp>
    );
  }

  return (
    <Comp
      ref={ref}
      className={`is-tilt ${className}`.trim()}
      /* le style passeur (ex. --lp-tone) est MELANGÉ, jamais écrasé */
      style={{ ...style, rotateX: rx, rotateY: ry, y: ty }}
      onPointerMove={handleMove}
      onPointerLeave={handleLeave}
      {...rest}
    >
      {children}
      {glare ? (
        <>
          <motion.span
            className="tilt-glare"
            aria-hidden="true"
            style={{ x: gx, y: gy, opacity: go }}
          />
          <motion.span
            className="tilt-tone"
            aria-hidden="true"
            style={{ x: gx, y: gy, opacity: go }}
          />
        </>
      ) : null}
    </Comp>
  );
}

/* ═══════════════════════════════════════════════════════════════════════
   Aimantation — le CTA suit doucement le curseur
   ═══════════════════════════════════════════════════════════════════════ */

export function Magnetic({
  children,
  className = '',
  strength = 0.2,
  maxShift = 10,
  reduced = false,
  onPointerMove,
  onPointerLeave,
  ...rest
}) {
  const x = useSpring(0, SPRING_SOFT);
  const y = useSpring(0, SPRING_SOFT);

  const handleMove = (event) => {
    onPointerMove?.(event);
    if (reduced || event.pointerType === 'touch') return;
    const el = event.currentTarget;
    const rect = el.getBoundingClientRect();
    const dx = event.clientX - (rect.left + rect.width / 2);
    const dy = event.clientY - (rect.top + rect.height / 2);
    x.set(Math.max(-maxShift, Math.min(maxShift, dx * strength)));
    y.set(Math.max(-maxShift, Math.min(maxShift, dy * strength)));
  };

  const handleLeave = (event) => {
    onPointerLeave?.(event);
    x.set(0);
    y.set(0);
  };

  if (reduced) {
    return (
      <div className={className} {...rest}>
        {children}
      </div>
    );
  }

  return (
    <motion.div
      className={className}
      style={{ x, y }}
      onPointerMove={handleMove}
      onPointerLeave={handleLeave}
      {...rest}
    >
      {children}
    </motion.div>
  );
}

/* ═══════════════════════════════════════════════════════════════════════
   Compteur — « 5+ » s'anime à l'entrée en vue ; le texte non numérique
   (« Pilotes », « Cameroun ») fait un fondu flou décalé.
   ═══════════════════════════════════════════════════════════════════════ */

const NUMERIC_RE = /^(\d[\d\s\u202f\u00a0.,]*)(.*)$/;

function parseMetric(raw) {
  const match = NUMERIC_RE.exec(String(raw ?? '').trim());
  if (!match) return null;
  const head = match[1];
  const digits = head.replace(/[^\d]/g, '');
  if (!digits) return null;
  // Les espaces de groupement sont mangés par `head` — on les rattache au
  // suffixe, sinon « 325 000 FCFA » afficherait « 325 000FCFA ».
  const trailing = /[\s\u202f\u00a0]*$/.exec(head)[0];
  return { target: parseInt(digits, 10), suffix: `${trailing}${match[2] || ''}` };
}

export function CountUp({
  value,
  delay = 0,
  duration = 1.3,
  reduced = false,
  className = '',
  locale = 'fr-FR',
}) {
  const ref = useRef(null);
  const inView = useInView(ref, { once: true, margin: '-12% 0px' });
  // Le prop `reduced` est explicite, mais la plupart des appelants ne le
  // passent pas : on lit aussi la préférence système, sinon les compteurs
  // s'animent malgré prefers-reduced-motion.
  const prefersReduced = useReducedMotion();
  const rm = reduced || !!prefersReduced;
  // Mémoïsé : sans ça, `parsed` change à chaque rendu et l'effet redémarre
  // en permanence — le compteur ne finirait jamais sur sa valeur cible.
  const parsed = useMemo(() => parseMetric(value), [value]);
  const [display, setDisplay] = useState(
    parsed && !rm ? `0${parsed.suffix}` : String(value ?? ''),
  );

  // Déclenchement : l'IntersectionObserver suffit dans le cas normal, mais il
  // ne se déclenche JAMAIS si l'élément est franchi d'un seul saut (retour en
  // haut de page, ancre, restauration de scroll) — le compteur resterait à 0.
  const [run, setRun] = useState(false);
  useEffect(() => {
    if (inView) setRun(true);
  }, [inView]);

  useEffect(() => {
    if (run || rm) return undefined;
    const el = ref.current;
    if (!el) return undefined;
    // L'espace école scrolle dans un conteneur interne, la landing sur la
    // fenêtre : on écoute les deux (fenêtre + tous les ascendants défilants).
    const scrollers = new Set([window]);
    let node = el.parentElement;
    while (node) {
      const s = getComputedStyle(node);
      if (s.overflowY !== 'visible' || s.overflowX !== 'visible') scrollers.add(node);
      node = node.parentElement;
    }
    const check = () => {
      // Au-dessus du champ de vision : il a été dépassé, on lance quand même.
      if (el.getBoundingClientRect().bottom < 0) setRun(true);
    };
    check();
    scrollers.forEach((s) => s.addEventListener('scroll', check, { passive: true }));
    return () => scrollers.forEach((s) => s.removeEventListener('scroll', check));
  }, [run, rm]);

  // Mouvement réduit (ou valeur non numérique) : on suit la valeur courante
  // au lieu de figer l'état initial — sinon le compteur reste à 0.
  useEffect(() => {
    if (rm || !parsed) setDisplay(String(value ?? ''));
  }, [rm, parsed, value]);

  useEffect(() => {
    if (!run || rm || !parsed) return undefined;
    let frame;
    const start = performance.now();
    const from = delay * 1000;
    const tick = (now) => {
      const elapsed = now - start - from;
      if (elapsed < 0) {
        frame = requestAnimationFrame(tick);
        return;
      }
      const p = Math.min(1, elapsed / (duration * 1000));
      const eased = 1 - Math.pow(1 - p, 3);
      setDisplay(
        `${Math.round(parsed.target * eased).toLocaleString(locale)}${parsed.suffix}`,
      );
      if (p < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [run, rm, parsed, duration, delay, locale]);

  const animateText = !parsed && !rm;

  return (
    <motion.span
      ref={ref}
      className={className}
      initial={animateText ? { opacity: 0, y: 14, filter: 'blur(7px)' } : false}
      animate={
        run && animateText
          ? { opacity: 1, y: 0, filter: 'blur(0px)' }
          : undefined
      }
      transition={{ duration: 0.7, ease: EASE, delay: delay * 0.6 }}
    >
      {display}
    </motion.span>
  );
}

/* ═══════════════════════════════════════════════════════════════════════
   Rail de progression de lecture (haut de page)
   ═══════════════════════════════════════════════════════════════════════ */

export function ScrollRail({ className = '' }) {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, {
    stiffness: 140,
    damping: 30,
    mass: 0.3,
  });
  return (
    <motion.div
      className={className}
      style={{ scaleX }}
      aria-hidden="true"
    />
  );
}

/* ═══════════════════════════════════════════════════════════════════════
   Filet de section — trait qui se déploie à l'entrée en vue
   ═══════════════════════════════════════════════════════════════════════ */

export function RevealRule({ reduced = false, tone = 'blue', delay = 0 }) {
  return (
    <motion.span
      className={`lp-h2-rule lp-h2-rule--${tone}`}
      aria-hidden="true"
      initial={reduced ? false : { scaleX: 0, opacity: 0 }}
      whileInView={reduced ? undefined : { scaleX: 1, opacity: 1 }}
      viewport={{ once: true, margin: '-10% 0px' }}
      transition={{ duration: 0.9, ease: EASE, delay }}
    />
  );
}
