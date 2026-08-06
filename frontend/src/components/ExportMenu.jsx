import React, { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Download } from 'lucide-react';

/**
 * Menu d'export (Excel / PDF / Word) rendu en portal pour éviter
 * le clipping overflow / stacking des cartes glass.
 */
export default function ExportMenu({
  label = 'Exporter',
  exporting = false,
  options = [
    { id: 'excel', label: 'Excel (.xlsx)' },
    { id: 'pdf', label: 'PDF' },
    { id: 'word', label: 'Word (.docx)' },
  ],
  onExport,
  disabled = false,
  className = '',
  buttonClassName = '',
}) {
  const [open, setOpen] = useState(false);
  const [coords, setCoords] = useState({ top: 0, left: 0, width: 176 });
  const btnRef = useRef(null);
  const menuRef = useRef(null);
  const menuId = useId();

  const updatePosition = () => {
    const el = btnRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const width = 176;
    const left = Math.min(
      Math.max(8, rect.right - width),
      window.innerWidth - width - 8,
    );
    setCoords({
      top: rect.bottom + 8,
      left,
      width,
    });
  };

  useLayoutEffect(() => {
    if (!open) return undefined;
    updatePosition();
    const onScroll = () => updatePosition();
    window.addEventListener('resize', onScroll);
    window.addEventListener('scroll', onScroll, true);
    return () => {
      window.removeEventListener('resize', onScroll);
      window.removeEventListener('scroll', onScroll, true);
    };
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const onPointerDown = (event) => {
      const t = event.target;
      if (btnRef.current?.contains(t) || menuRef.current?.contains(t)) return;
      setOpen(false);
    };
    const onKey = (event) => {
      if (event.key === 'Escape') setOpen(false);
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  const handlePick = (id) => {
    setOpen(false);
    onExport?.(id);
  };

  return (
    <div className={`export-menu ${className}`.trim()}>
      <button
        ref={btnRef}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        disabled={disabled || exporting}
        onClick={() => setOpen((v) => !v)}
        className={
          buttonClassName
          || 'bg-white border border-gray-200 text-gray-700 px-4 py-2.5 rounded-xl font-medium hover:bg-gray-50 transition-all shadow-sm text-sm inline-flex items-center gap-2 disabled:opacity-60'
        }
      >
        <Download className="w-4 h-4 text-gray-500" />
        {exporting ? '…' : label}
      </button>
      {open
        ? createPortal(
          <div
            ref={menuRef}
            id={menuId}
            role="menu"
            className="export-menu-panel"
            style={{
              position: 'fixed',
              top: coords.top,
              left: coords.left,
              width: coords.width,
              zIndex: 10050,
            }}
          >
            {options.map((opt) => (
              <button
                key={opt.id}
                type="button"
                role="menuitem"
                className="export-menu-item"
                onClick={() => handlePick(opt.id)}
              >
                {opt.label}
              </button>
            ))}
          </div>,
          document.body,
        )
        : null}
    </div>
  );
}
