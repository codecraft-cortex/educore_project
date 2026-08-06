import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ExternalLink, Sparkles, Calendar } from 'lucide-react';
import api from '../../services/api';
import {
  fetchAcademicYearCatalog,
  fetchEarlyAdopters,
  fetchSuperAdminStats,
  saveAcademicYearCatalog,
} from '../../services/superadminService';
import { useAuth } from '../../context/AuthContext';
import { SaError, SaLoading, SaMsg, SaPageHeader } from './saShared';

const SuperAdminSettings = () => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [early, setEarly] = useState(null);
  const [stats, setStats] = useState(null);
  const [catalog, setCatalog] = useState([]);
  const [newLabel, setNewLabel] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [msg, setMsg] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [ea, s, cat] = await Promise.all([
        fetchEarlyAdopters(),
        fetchSuperAdminStats(),
        fetchAcademicYearCatalog(),
      ]);
      setEarly(ea);
      setStats(s);
      setCatalog(cat.results || []);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadSuperadmin'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAddYear = async (e) => {
    e.preventDefault();
    setMsg('');
    setError('');
    try {
      await saveAcademicYearCatalog({ label: newLabel.trim(), is_active: true });
      setNewLabel('');
      setMsg(t('superadmin.yearAdded'));
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    }
  };

  const toggleYear = async (row) => {
    setError('');
    try {
      await api.patch('/superadmin/academic-years/', {
        id: row.id,
        is_active: !row.is_active,
      });
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    }
  };

  if (loading) return <SaLoading />;

  const djangoAdminUrl = `${window.location.protocol}//${window.location.hostname}:8000/admin/`;

  return (
    <div className="space-y-6">
      <SaPageHeader title={t('nav.saSettings')} subtitle={t('superadmin.settingsLede')} />
      <SaError message={error} />
      <SaMsg message={msg} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel p-5 space-y-3">
          <h2 className="text-slate-900 font-bold">{t('superadmin.saAccount')}</h2>
          <p className="text-sm text-slate-600">
            <span className="text-slate-500">{t('common.user')}:</span>{' '}
            {user?.username || '—'}
          </p>
          <p className="text-sm text-slate-600">
            <span className="text-slate-500">Email:</span> {user?.email || '—'}
          </p>
          <p className="text-sm text-slate-600">
            <span className="text-slate-500">{t('common.role')}:</span> {user?.role || '—'}
            {user?.is_platform_admin ? ` · ${t('nav.saBadge')}` : ''}
          </p>
          <a
            href={djangoAdminUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 mt-2 text-sm text-primary hover:underline"
          >
            <ExternalLink className="w-4 h-4" />
            {t('superadmin.openDjangoAdmin')}
          </a>
        </div>

        <div className="glass-panel p-5 space-y-3">
          <h2 className="text-slate-900 font-bold flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-amber-400" />
            {t('superadmin.earlySlots')}
          </h2>
          <p className="text-3xl font-black text-slate-900">
            {early?.remaining_slots ?? '—'}
            <span className="text-base font-medium text-slate-400"> / {early?.total_slots ?? 20}</span>
          </p>
          <p className="text-sm text-slate-400">
            {t('superadmin.earlyUsed', { count: early?.used_slots || 0 })}
          </p>
          <p className="text-sm text-slate-400">
            {t('superadmin.referrals')}: {stats?.parrainage?.total_parrainages ?? 0}
          </p>
        </div>
      </div>

      <div className="glass-panel p-5 space-y-4">
        <h2 className="text-slate-900 font-bold flex items-center gap-2">
          <Calendar className="w-4 h-4" />
          {t('superadmin.yearCatalog')}
        </h2>
        <form onSubmit={handleAddYear} className="flex flex-wrap gap-2">
          <input
            value={newLabel}
            onChange={(e) => setNewLabel(e.target.value)}
            placeholder="2027-2028"
            className="bg-white border border-slate-200 text-slate-800 text-sm rounded-lg px-3 py-2"
            pattern="\d{4}-\d{4}"
            required
          />
          <button type="submit" className="px-3 py-2 rounded-lg bg-primary text-white text-sm">
            {t('superadmin.addYear')}
          </button>
        </form>
        <ul className="space-y-2 text-sm">
          {catalog.map((c) => (
            <li key={c.id} className="flex items-center justify-between border-b border-slate-100 pb-2 text-slate-700">
              <span>{c.label}</span>
              <button
                type="button"
                onClick={() => toggleYear(c)}
                className={`text-xs px-2.5 py-1 rounded-md font-semibold border ${
                  c.is_active
                    ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                    : 'bg-slate-100 text-slate-600 border-slate-200'
                }`}
              >
                {c.is_active ? t('common.active') : t('common.inactive')}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};

export default SuperAdminSettings;
