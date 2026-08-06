import React, { useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  BookOpen,
  Briefcase,
  Building2,
  Calendar,
  CreditCard,
  GraduationCap,
  LayoutDashboard,
  Loader2,
  Package,
  Search,
  User,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { runGlobalSearch } from '../services/globalSearchService';
import './GlobalSearch.css';

const TYPE_ICONS = {
  page: LayoutDashboard,
  student: User,
  class: Building2,
  subject: BookOpen,
  exam: Calendar,
  finance: CreditCard,
  hr: Briefcase,
  stock: Package,
  user: Users,
};

const TYPE_LABEL_KEYS = {
  page: 'common.searchTypePage',
  student: 'common.searchTypeStudent',
  class: 'common.searchTypeClass',
  subject: 'common.searchTypeSubject',
  exam: 'common.searchTypeExam',
  finance: 'common.searchTypeFinance',
  hr: 'common.searchTypeHr',
  stock: 'common.searchTypeStock',
  user: 'common.searchTypeUser',
};

/**
 * Recherche globale multi-modules (élèves, classes, finances, RH, stocks…).
 */
export default function GlobalSearch({
  className = '',
  inputClassName = '',
  placeholder,
  compact = false,
}) {
  const { t } = useTranslation();
  const { effectiveRole } = useAuth();
  const navigate = useNavigate();
  const listId = useId();
  const wrapRef = useRef(null);
  const inputRef = useRef(null);
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState([]);
  const [coords, setCoords] = useState({ top: 0, left: 0, width: 280 });
  const [activeIdx, setActiveIdx] = useState(-1);

  const updatePosition = () => {
    const el = wrapRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const width = Math.max(rect.width, compact ? 280 : 360);
    const left = Math.min(
      Math.max(8, rect.left),
      window.innerWidth - width - 8,
    );
    setCoords({ top: rect.bottom + 6, left, width });
  };

  useEffect(() => {
    const q = query.trim();
    if (q.length < 2) {
      setResults([]);
      setLoading(false);
      setOpen(false);
      return undefined;
    }

    let cancelled = false;
    setLoading(true);
    const timer = window.setTimeout(async () => {
      try {
        const list = await runGlobalSearch(q, { role: effectiveRole, t });
        if (cancelled) return;
        setResults(list);
        setActiveIdx(list.length ? 0 : -1);
        setOpen(true);
        updatePosition();
      } catch {
        if (!cancelled) {
          setResults([]);
          setOpen(true);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 240);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query, effectiveRole, t]);

  useEffect(() => {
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
    const onPointer = (e) => {
      if (wrapRef.current?.contains(e.target)) return;
      if (e.target?.closest?.('.gs-panel')) return;
      setOpen(false);
    };
    document.addEventListener('pointerdown', onPointer);
    return () => document.removeEventListener('pointerdown', onPointer);
  }, [open]);

  const goTo = (item) => {
    if (!item?.path) return;
    setOpen(false);
    setQuery('');
    navigate(item.path);
  };

  const onKeyDown = (e) => {
    if (!open || !results.length) {
      if (e.key === 'Escape') setOpen(false);
      return;
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActiveIdx((i) => (i + 1) % results.length);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActiveIdx((i) => (i <= 0 ? results.length - 1 : i - 1));
    } else if (e.key === 'Enter' && activeIdx >= 0) {
      e.preventDefault();
      goTo(results[activeIdx]);
    } else if (e.key === 'Escape') {
      setOpen(false);
    }
  };

  const showPanel = open && query.trim().length >= 2;

  return (
    <div className={`gs-wrap ${className}`.trim()} ref={wrapRef}>
      <Search size={15} className="gs-icon" aria-hidden="true" />
      <input
        ref={inputRef}
        type="search"
        className={`gs-input ${inputClassName}`.trim()}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onFocus={() => {
          if (query.trim().length >= 2) {
            setOpen(true);
            updatePosition();
          }
        }}
        onKeyDown={onKeyDown}
        placeholder={placeholder || t('common.search')}
        aria-label={t('common.searchAction')}
        aria-autocomplete="list"
        aria-controls={listId}
        aria-expanded={showPanel}
        autoComplete="off"
      />
      {loading ? <Loader2 size={14} className="gs-spinner" aria-hidden="true" /> : null}

      {showPanel
        ? createPortal(
          <div
            className="gs-panel"
            id={listId}
            role="listbox"
            style={{
              position: 'fixed',
              top: coords.top,
              left: coords.left,
              width: coords.width,
              zIndex: 10060,
            }}
          >
            {results.length === 0 && !loading ? (
              <p className="gs-empty">{t('common.noSearchMatch')}</p>
            ) : (
              results.map((item, idx) => {
                const Icon = TYPE_ICONS[item.type] || GraduationCap;
                const typeLabel = t(TYPE_LABEL_KEYS[item.type] || 'common.search');
                return (
                  <button
                    key={item.key}
                    type="button"
                    role="option"
                    aria-selected={idx === activeIdx}
                    className={`gs-item gs-type-${item.type}${idx === activeIdx ? ' is-active' : ''}`}
                    onMouseEnter={() => setActiveIdx(idx)}
                    onClick={() => goTo(item)}
                  >
                    <span className="gs-item-icon" aria-hidden="true">
                      <Icon size={14} />
                    </span>
                    <span className="gs-item-body">
                      <span className="gs-item-name">{item.title}</span>
                      <span className="gs-item-meta">
                        <span className="gs-type-badge">{typeLabel}</span>
                        {item.subtitle ? ` · ${item.subtitle}` : ''}
                      </span>
                    </span>
                  </button>
                );
              })
            )}
          </div>,
          document.body,
        )
        : null}
    </div>
  );
}
