import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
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

  return (
    <div className="space-y-3">
      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      <p className="text-sm text-gray-600">
        {t('settings.currentYearLabel')}: <strong>{currentYear || '—'}</strong>
      </p>
      <select
        className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm disabled:bg-gray-50"
        value={years.find((y) => y.is_current)?.id || ''}
        disabled={!isAdmin || busy}
        onChange={(e) => e.target.value && setCurrent(Number(e.target.value))}
      >
        <option value="">{t('settings.chooseYear')}</option>
        {years.map((y) => (
          <option key={y.id} value={y.id}>{y.label}{y.is_current ? ' ★' : ''}</option>
        ))}
      </select>

      {isAdmin && (
        <>
          <div className="flex flex-wrap gap-2">
            {catalog.filter((c) => !existingLabels.has(c.label)).map((c) => (
              <button
                key={c.id}
                type="button"
                disabled={busy}
                onClick={() => activateCatalog(c.id)}
                className="text-xs px-2 py-1 rounded border border-gray-200 hover:bg-gray-50"
              >
                + {c.label}
              </button>
            ))}
          </div>
          <ul className="space-y-1 text-sm">
            {years.filter((y) => !y.is_current).map((y) => (
              <li key={`act-${y.id}`} className="flex items-center justify-between gap-2">
                <span className="text-gray-600">{y.label}</span>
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
                  className="text-xs text-red-600 hover:underline"
                >
                  {t('common.deactivate', { defaultValue: 'Désactiver' })}
                </button>
              </li>
            ))}
          </ul>
          <form onSubmit={addCustom} className="flex gap-2">
            <input
              value={custom}
              onChange={(e) => setCustom(e.target.value)}
              placeholder="2027-2028"
              pattern="\d{4}-\d{4}"
              className="flex-1 px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
            />
            <button
              type="submit"
              disabled={busy}
              className="px-3 py-2 rounded-lg bg-primary text-white text-sm"
            >
              {t('settings.addYear')}
            </button>
          </form>
        </>
      )}
    </div>
  );
};

export default AcademicYearPicker;
