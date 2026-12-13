import React, { useCallback, useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Building2, ChevronDown, Check, UserCog } from 'lucide-react';
import './SchoolRoleSwitcher.css';

/**
 * Sélecteur école + rôle de la barre principale.
 *
 * Remplace le <select> natif (nom tronqué à 260px) : le nom de l'école et
 * le rôle s'affichent en ENTIER (wrap sur plusieurs lignes si besoin).
 * Le menu s'ouvre en portail (fixed) → jamais rogné par la barre swoosh.
 */
export default function SchoolRoleSwitcher({
  affiliations = [],
  activeSchool,
  activeRole,
  rolesForActive = [],
  roleLabel = '',
  roleLabels = {},
  switchLabel = '',
  switchRoleLabel = '',
  onSwitchSchool,
  onSwitchRole,
  switching = false,
}) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);
  const btnRef = useRef(null);
  const panelRef = useRef(null);
  const panelId = useId();
  const [coords, setCoords] = useState({ top: 0, right: 0, width: 280 });

  const close = useCallback(() => setOpen(false), []);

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

  useEffect(() => {
    if (!open) return undefined;
    const onScroll = (e) => {
      if (panelRef.current?.contains(e.target)) return;
      close();
    };
    window.addEventListener('scroll', onScroll, true);
    return () => window.removeEventListener('scroll', onScroll, true);
  }, [open, close]);

  useEffect(() => {
    if (!open) return undefined;
    const place = () => {
      const el = btnRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const width = Math.min(300, window.innerWidth - 24);
      const right = Math.max(12, window.innerWidth - rect.right);
      setCoords({ top: rect.bottom + 8, right, width });
    };
    place();
    window.addEventListener('resize', place);
    return () => window.removeEventListener('resize', place);
  }, [open]);

  if (!affiliations.length && !activeSchool) return null;

  const schoolName = activeSchool?.name
    || affiliations.find((a) => a.school_id === activeSchool?.id)?.name
    || affiliations[0]?.name
    || '';
  const multiSchool = affiliations.length > 1;
  const multiRole = rolesForActive.length > 1;

  const toggle = () => {
    if (switching) return;
    setOpen((v) => !v);
  };

  return (
    <div className="srs-root" ref={rootRef}>
      <button
        ref={btnRef}
        type="button"
        className="srs-btn"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={panelId}
        title={multiSchool || multiRole ? `${switchLabel} · ${switchRoleLabel}` : schoolName}
        onClick={toggle}
        disabled={switching}
      >
        <span className="srs-icon" aria-hidden="true">
          <Building2 size={15} />
        </span>
        <span className="srs-text">
          {/* Nom d'école COMPLET — wrap, jamais coupé */}
          <span className="srs-school">{schoolName}</span>
          {/* Rôle complet */}
          <span className="srs-role">{roleLabel}</span>
        </span>
        {(multiSchool || multiRole) && (
          <ChevronDown className={`srs-caret ${open ? 'is-open' : ''}`} size={14} aria-hidden="true" />
        )}
      </button>

      {open && (multiSchool || multiRole)
        ? createPortal(
          <div
            ref={panelRef}
            id={panelId}
            role="menu"
            aria-label={switchLabel}
            className="srs-panel"
            style={{ top: coords.top, right: coords.right, width: coords.width }}
          >
            {multiSchool && (
              <div className="srs-section">
                <p className="srs-section-title">{switchLabel}</p>
                {affiliations.map((a) => {
                  const active = a.school_id === activeSchool?.id;
                  return (
                    <button
                      key={a.school_id}
                      type="button"
                      role="menuitemradio"
                      aria-checked={active}
                      className={`srs-option ${active ? 'is-active' : ''}`}
                      onClick={() => { close(); onSwitchSchool?.(a.school_id); }}
                    >
                      <span className="srs-option-name">{a.name}</span>
                      {active && <Check size={14} aria-hidden="true" />}
                    </button>
                  );
                })}
              </div>
            )}
            {multiRole && (
              <div className="srs-section">
                <p className="srs-section-title">
                  <UserCog size={12} aria-hidden="true" />
                  {switchRoleLabel}
                </p>
                {rolesForActive.map((r) => {
                  const active = r.role === activeRole;
                  return (
                    <button
                      key={r.role}
                      type="button"
                      role="menuitemradio"
                      aria-checked={active}
                      className={`srs-option ${active ? 'is-active' : ''}`}
                      onClick={() => { close(); onSwitchRole?.(r.role); }}
                    >
                      <span className="srs-option-name">
                        {roleLabels[r.role] || r.role_display || r.role}
                      </span>
                      {active && <Check size={14} aria-hidden="true" />}
                    </button>
                  );
                })}
              </div>
            )}
          </div>,
          document.body,
        )
        : null}
    </div>
  );
}
