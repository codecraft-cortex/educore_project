import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Calendar,
  CalendarCheck,
  Check,
  ChevronDown,
  Loader2,
  Plus,
  Star,
  Archive,
  PowerOff,
  AlertCircle,
} from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { fetchSchoolAcademicYears } from '../../services/academicService';

const AcademicYearPicker = ({ isAdmin, currentYear, onChanged }) => {
  const { t } = useTranslation();
  const { patchActiveSchool } = useAuth();
  const [years, setYears] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [custom, setCustom] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const applyYear = (label) => {
    if (!label) return;
    if (onChanged) onChanged(label);
    patchActiveSchool?.({ current_year: label });
  };

  const load = async () => {
    try {
      const data = await fetchSchoolAcademicYears();
      setYears(data.years || []);
      setCatalog(data.catalog || []);
      if (data.current_year) applyYear(data.current_year);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadFailed'));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const setCurrent = async (yearId) => {
    if (!isAdmin) return;
    setBusy(true);
    setError('');
    try {
      const { data } = await api.patch(`/schools/academic-years/${yearId}/`, { is_current: true });
      applyYear(data.label);
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const activateCatalog = async (catalogId) => {
    if (!isAdmin) return;
    setBusy(true);
    setError('');
    try {
      const { data } = await api.post('/schools/academic-years/', {
        catalog_id: catalogId,
        is_current: true,
      });
      applyYear(data.label);
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const addCustom = async (e) => {
    e.preventDefault();
    if (!isAdmin || !custom.trim()) return;
    setBusy(true);
    setError('');
    try {
      const { data } = await api.post('/schools/academic-years/', {
        label: custom.trim(),
        is_current: true,
      });
      setCustom('');
      applyYear(data.label);
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const existingLabels = new Set(years.map((y) => y.label));
  const otherYears = years.filter((y) => !y.is_current);
  const catalogSuggestions = catalog.filter((c) => !existingLabels.has(c.label));

  return (
    <div className="space-y-3">
      {error ? (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {/* Active year card */}
      <div className="flex items-center justify-between p-3 rounded-xl bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200/70">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-primary/10 text-primary flex items-center justify-center font-bold">
            <CalendarCheck className="w-4 h-4" />
          </div>
          <div>
            <span className="block text-[11px] font-semibold text-slate-500 uppercase tracking-wide">
              {t('settings.currentYearLabel')}
            </span>
            <span className="text-sm font-bold text-slate-900 font-mono tracking-tight">
              {currentYear || '—'}
            </span>
          </div>
        </div>
        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-xs font-semibold">
          <Star className="w-3 h-3 fill-emerald-600 text-emerald-600" />
          {t('settings.ongoingBadge', { defaultValue: 'En cours' })}
        </span>
      </div>

      {/* Select active year */}
      <div>
        <label className="block text-xs font-medium text-slate-500 mb-1">
          {t('settings.changeActiveYear', { defaultValue: "Changer l'année active" })}
        </label>
        <Select
          className="block w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60 transition-all"
          value={years.find((y) => y.is_current)?.id || ''}
          disabled={!isAdmin || busy}
          onChange={(e) => e.target.value && setCurrent(Number(e.target.value))}
        >
          <option value="">{t('settings.chooseYear')}</option>
          {years.map((y) => (
            <option key={y.id} value={y.id}>
              {y.label} {y.is_current ? `★ (${t('common.active')})` : ''} {y.is_archived ? `(${t('settings.archivedTag')})` : ''}
            </option>
          ))}
        </Select>
      </div>

      {isAdmin && (
        <div className="space-y-3 pt-2">
          {catalogSuggestions.length > 0 && (
            <div>
              <span className="block text-xs font-medium text-slate-500 mb-1.5">
                {t('settings.suggestedYears', { defaultValue: 'Années suggérées :' })}
              </span>
              <div className="flex flex-wrap gap-2">
                {catalogSuggestions.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    disabled={busy}
                    onClick={() => activateCatalog(c.id)}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1.5 rounded-lg bg-white border border-slate-200 text-slate-700 hover:border-primary hover:text-primary hover:bg-blue-50/50 shadow-2xs transition-all disabled:opacity-50"
                  >
                    <Plus className="w-3.5 h-3.5 text-primary" />
                    <span>{c.label}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Other years actions */}
          {otherYears.length > 0 && (
            <div className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-3 space-y-2">
              <span className="block text-xs font-semibold text-slate-600 uppercase tracking-wide">
                {t('settings.otherSessions', { defaultValue: 'Autres sessions scolaires' })}
              </span>
              <ul className="space-y-1.5 text-xs">
                {otherYears.map((y) => (
                  <li
                    key={`act-${y.id}`}
                    className="flex items-center justify-between gap-2 p-2 rounded-lg bg-white border border-slate-200/60"
                  >
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-800 font-mono">{y.label}</span>
                      {y.is_archived ? (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                          {t('settings.archivedTag')}
                        </span>
                      ) : null}
                    </div>
                    <div className="flex items-center gap-2">
                      {!y.is_archived ? (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={async () => {
                            if (!window.confirm(t('settings.archiveYearConfirm', { label: y.label }))) return;
                            setBusy(true);
                            setError('');
                            try {
                              await api.post(`/schools/academic-years/${y.id}/archive/`);
                              await load();
                            } catch (err) {
                              setError(err.response?.data?.error || t('errors.saveFailed'));
                            } finally {
                              setBusy(false);
                            }
                          }}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded text-amber-700 hover:bg-amber-50 font-medium transition-colors"
                        >
                          <Archive className="w-3 h-3" />
                          <span>{t('settings.archiveYear')}</span>
                        </button>
                      ) : null}
                      <button
                        type="button"
                        disabled={busy}
                        onClick={async () => {
                          setBusy(true);
                          setError('');
                          try {
                            await api.patch(`/schools/academic-years/${y.id}/`, { is_active: false });
                            await load();
                          } catch (err) {
                            setError(err.response?.data?.error || t('errors.saveFailed'));
                          } finally {
                            setBusy(false);
                          }
                        }}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded text-rose-600 hover:bg-rose-50 font-medium transition-colors"
                      >
                        <PowerOff className="w-3 h-3" />
                        <span>{t('common.deactivate', { defaultValue: 'Désactiver' })}</span>
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Add custom year */}
          <form onSubmit={addCustom} className="flex gap-2">
            <input
              value={custom}
              onChange={(e) => setCustom(e.target.value)}
              placeholder="Ex: 2027-2028"
              pattern="\d{4}-\d{4}"
              className="flex-1 px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs sm:text-sm font-mono placeholder:font-sans focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
            />
            <button
              type="submit"
              disabled={busy || !custom.trim()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-primary text-white text-xs sm:text-sm font-semibold hover:bg-primary-hover shadow-xs transition-all disabled:opacity-50"
            >
              <Plus className="w-4 h-4" />
              <span>{t('settings.addYear')}</span>
            </button>
          </form>
        </div>
      )}
    </div>
  );
};

export default AcademicYearPicker;
