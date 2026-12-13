import React, { useCallback, useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronDown } from 'lucide-react';
import './Select.css';

/**
 * Select de formulaire — même rendu que le sélecteur école/rôle du header.
 *
 * Remplace le <select> natif (options tronquées, menu système incohérent) :
 * - le bouton affiche l'option choisie EN ENTIER (wrap sur plusieurs lignes) ;
 * - le menu s'ouvre en portail (fixed, z-10060) avec check sur l'actif ;
 * - un <select> natif « sr-only » conserve la validation native (`required`)
 *   et la soumission (name/value) des formulaires existants.
 *
 * API : mêmes props qu'un <select> — value, onChange, disabled, required,
 * id, name, className, aria-label + les <option> en children. `onChange`
 * reçoit un événement synthétique portant `target.value` / `target.name`,
 * donc le code existant (`e.target.value`) fonctionne à l'identique.
 */
export default function Select({
  value,
  onChange,
  children,
  className = '',
  disabled = false,
  required = false,
  id,
  name,
  'aria-label': ariaLabel,
  placeholder,
  ...rest
}) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);
  const btnRef = useRef(null);
  const panelRef = useRef(null);
  const panelId = useId();
  const [coords, setCoords] = useState({ top: 0, bottom: 0, left: 0, width: 220, up: false });

  // ── Lecture des <option> children (y compris fragments / tableaux) ──
  const options = useMemo(() => {
    const out = [];
    let n = 0;
    const walk = (nodes) => {
      React.Children.forEach(nodes, (child) => {
        if (!React.isValidElement(child)) return;
        if (child.type === 'option') {
          out.push({
            value: String(child.props.value ?? ''),
            label: child.props.children,
            disabled: !!child.props.disabled,
            // index stable : deux options peuvent partager une value
            // (placeholder vide) et un key statique React est null.
            key: `o${n++}`,
          });
        } else if (child.props && child.props.children != null) {
          walk(child.props.children);
        }
      });
    };
    walk(children);
    return out;
  }, [children]);

  const current = options.find((o) => o.value === String(value ?? ''));
  const emptyOpt = options.find((o) => o.value === '');
  const displayLabel = current
    ? current.label
    : (value ? String(value) : (placeholder ?? emptyOpt?.label ?? ''));

  const close = useCallback(() => setOpen(false), []);

  // Fermeture : clic extérieur + Escape
  useEffect(() => {
    if (!open) return undefined;
    const onPointer = (e) => {
      const t = e.target;
      if (rootRef.current?.contains(t) || panelRef.current?.contains(t)) return;
      close();
    };
    const onKey = (e) => { if (e.key === 'Escape') close(); };
    document.addEventListener('mousedown', onPointer);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onPointer);
      document.removeEventListener('keydown', onKey);
    };
  }, [open, close]);

  // Fermeture au scroll (même comportement que le switcher du header)
  useEffect(() => {
    if (!open) return undefined;
    const onScroll = (e) => {
      if (panelRef.current?.contains(e.target)) return;
      close();
    };
    window.addEventListener('scroll', onScroll, true);
    return () => window.removeEventListener('scroll', onScroll, true);
  }, [open, close]);

  // Positionnement sous le bouton (ouverture vers le haut si pas de place)
  useLayoutEffect(() => {
    if (!open) return undefined;
    const place = () => {
      const el = btnRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const width = Math.min(Math.max(rect.width, 200), window.innerWidth - 24);
      let left = rect.left;
      if (left + width > window.innerWidth - 12) {
        left = window.innerWidth - 12 - width;
      }
      if (left < 12) left = 12;
      const est = Math.min(options.length * 36 + 12, window.innerHeight * 0.6);
      const spaceBelow = window.innerHeight - rect.bottom;
      const spaceAbove = rect.top;
      const up = spaceBelow < est + 8 && spaceAbove > spaceBelow;
      // up : le panneau est calé PAR-DESSUS le bouton (bottom mesuré
      // depuis le bas du viewport jusqu'au bas du panneau).
      setCoords({
        top: rect.bottom + 6,
        bottom: window.innerHeight - rect.top + 6,
        left,
        width,
        up,
      });
    };
    place();
    window.addEventListener('resize', place);
    return () => window.removeEventListener('resize', place);
  }, [open, options.length]);

  // Focus initial sur l'option active (ou la première)
  useEffect(() => {
    if (!open) return;
    const panel = panelRef.current;
    if (!panel) return;
    const active = panel.querySelector('[aria-selected="true"]') || panel.querySelector('button:not(:disabled)');
    active?.focus();
  }, [open]);

  const emit = (next) => {
    if (!onChange) return;
    onChange({
      target: { value: next, name, type: 'select-one' },
      currentTarget: { value: next, name },
    });
  };

  const pick = (opt) => {
    if (opt.disabled) return;
    close();
    emit(opt.value);
    btnRef.current?.focus();
  };

  const onPanelKeyDown = (e) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      close();
      btnRef.current?.focus();
      return;
    }
    if (e.key === 'Tab') { close(); return; }
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    e.preventDefault();
    const items = [...panelRef.current.querySelectorAll('button:not(:disabled)')];
    if (!items.length) return;
    const i = items.indexOf(document.activeElement);
    const next = e.key === 'ArrowDown'
      ? items[(i + 1) % items.length]
      : items[(i - 1 + items.length) % items.length];
    next?.focus();
  };

  return (
    <div className="ed-select" ref={rootRef}>
      {/* Le BOUTON vient en premier : un <label> enveloppant sans `for`
          active le premier élément « labelable » du bloc — c'est lui qui
          doit ouvrir le menu (le select natif masqué est aussi labelable). */}
      <button
        ref={btnRef}
        type="button"
        id={id}
        className={`ed-select-btn ${className}`.trim()}
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        aria-label={ariaLabel}
        onClick={() => setOpen((v) => !v)}
      >
        <span className="ed-select-value">{displayLabel}</span>
        <ChevronDown
          className={`ed-select-caret ${open ? 'is-open' : ''}`}
          size={14}
          aria-hidden="true"
        />
      </button>

      {/* Sélecteur natif masqué : required + name/value des formulaires */}
      <select
        className="ed-select-native"
        value={value ?? ''}
        onChange={onChange}
        disabled={disabled}
        required={required}
        name={name}
        aria-hidden="true"
        tabIndex={-1}
        {...rest}
      >
        {children}
      </select>

      {open && createPortal(
        <div
          ref={panelRef}
          id={panelId}
          role="listbox"
          aria-label={ariaLabel}
          className={`ed-select-panel ${coords.up ? 'is-up' : ''}`}
          style={{
            top: coords.up ? 'auto' : coords.top,
            bottom: coords.up ? coords.bottom : 'auto',
            left: coords.left,
            width: coords.width,
          }}
          onKeyDown={onPanelKeyDown}
        >
          {options.map((opt) => {
            const active = opt.value === String(value ?? '');
            return (
              <button
                key={opt.key}
                type="button"
                role="option"
                aria-selected={active}
                disabled={opt.disabled}
                className={`ed-select-option ${active ? 'is-active' : ''}`}
                onClick={() => pick(opt)}
              >
                <span className="ed-select-option-label">{opt.label}</span>
                {active && <Check size={14} aria-hidden="true" />}
              </button>
            );
          })}
        </div>,
        document.body,
      )}
    </div>
  );
}
