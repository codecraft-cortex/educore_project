import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  ExternalLink, Sparkles, Calendar, ShieldCheck, Mail, User, Plus, Users,
} from 'lucide-react';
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
  const totalSlots = early?.total_slots ?? 20;
  const usedSlots = early?.used_slots ?? 0;
  const remainingSlots = early?.remaining_slots ?? Math.max(0, totalSlots - usedSlots);
  const usedPct = Math.min(100, Math.round((usedSlots / Math.max(totalSlots, 1)) * 100));
  const initials = (user?.username || 'SA').slice(0, 2).toUpperCase();

  return (
    <div className="space-y-6">
      <SaPageHeader title={t('nav.saSettings')} subtitle={t('superadmin.settingsLede')} />
      <SaError message={error} />
      <SaMsg message={msg} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* SuperAdmin Identity Card */}
        <div className="sa-cp-panel p-6 flex flex-col justify-between gap-5">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <p className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">
                PLATFORM OPERATOR
              </p>
              <span className="inline-flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase px-2.5 py-1 rounded-md bg-amber-500/15 border border-amber-500/35 text-amber-300">
                <ShieldCheck className="w-3.5 h-3.5" />
                {t('nav.saBadge')}
              </span>
            </div>

            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-amber-400 to-amber-600 text-slate-950 font-extrabold text-base flex items-center justify-center shrink-0">
                {initials}
              </div>
              <div className="min-w-0">
                <h2 className="text-lg font-extrabold text-slate-100 truncate">
                  {user?.username || '—'}
                </h2>
                <p className="text-xs text-slate-400 truncate">{t('superadmin.saAccount')}</p>
              </div>
            </div>

            <div className="space-y-2.5 pt-2 border-t border-slate-800/80 text-xs">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-2 text-slate-400">
                  <Mail className="w-3.5 h-3.5 text-slate-500" />
                  Email
                </span>
                <span className="font-mono text-slate-200">{user?.email || '—'}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-2 text-slate-400">
                  <User className="w-3.5 h-3.5 text-slate-500" />
                  {t('common.role')}
                </span>
                <span className="font-mono text-slate-200">{user?.role || 'super_admin'}</span>
              </div>
            </div>
          </div>

          <a
            href={djangoAdminUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#080D18] hover:bg-slate-800 border border-slate-700 text-xs font-bold text-slate-200 transition-colors"
          >
            <ExternalLink className="w-3.5 h-3.5 text-amber-400" />
            {t('superadmin.openDjangoAdmin')}
          </a>
        </div>

        {/* Early Adopter Launch Quota Card */}
        <div className="sa-cp-panel p-6 flex flex-col justify-between gap-5">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <p className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-amber-400 flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5" />
                {t('superadmin.earlySlots')}
              </p>
              <span className="font-mono text-[11px] font-bold text-amber-300 bg-amber-500/12 border border-amber-500/30 px-2.5 py-0.5 rounded-md">
                70 000 FCFA / an
              </span>
            </div>

            <div className="flex items-baseline gap-2">
              <span className="text-4xl font-black text-white tabular-nums">{remainingSlots}</span>
              <span className="text-sm font-mono text-slate-400">/ {totalSlots} disponibles</span>
            </div>

            <div className="space-y-1.5">
              <div className="h-2.5 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-amber-500 to-emerald-400"
                  style={{ width: `${usedPct}%` }}
                />
              </div>
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>{t('superadmin.earlyUsed', { count: usedSlots })}</span>
                <span className="font-mono font-bold text-slate-200">{usedPct}%</span>
              </div>
            </div>
          </div>

          <div className="rounded-xl bg-[#080D18] border border-slate-800 px-4 py-3 flex items-center justify-between text-xs">
            <span className="inline-flex items-center gap-2 text-slate-400">
              <Users className="w-4 h-4 text-emerald-400" />
              {t('superadmin.referrals')}
            </span>
            <span className="font-mono text-sm font-extrabold text-emerald-400 tabular-nums">
              {stats?.parrainage?.total_parrainages ?? 0}
            </span>
          </div>
        </div>
      </div>

      {/* Academic Years Catalog */}
      <div className="sa-cp-panel p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800/80">
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">
              GLOBAL ACADEMIC CALENDAR
            </p>
            <h2 className="text-base font-bold text-slate-100 flex items-center gap-2 mt-0.5">
              <Calendar className="w-4 h-4 text-amber-400" />
              {t('superadmin.yearCatalog')}
            </h2>
          </div>

          <form onSubmit={handleAddYear} className="flex items-center gap-2">
            <input
              value={newLabel}
              onChange={(e) => setNewLabel(e.target.value)}
              placeholder="2027-2028"
              className="bg-[#080D18] border border-slate-700 focus:border-amber-500 text-slate-100 text-xs font-mono rounded-xl px-3.5 py-2.5 w-36 outline-none"
              pattern="\d{4}-\d{4}"
              required
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-extrabold transition-colors cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              {t('superadmin.addYear')}
            </button>
          </form>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {catalog.map((c) => (
            <div
              key={c.id}
              className="flex items-center justify-between rounded-xl bg-[#080D18] border border-slate-800 px-4 py-3"
            >
              <span className="font-mono text-sm font-bold text-slate-100">{c.label}</span>
              <button
                type="button"
                onClick={() => toggleYear(c)}
                className={`text-[11px] font-mono px-2.5 py-1 rounded-md font-bold border transition-colors cursor-pointer ${
                  c.is_active
                    ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35 hover:bg-emerald-500/25'
                    : 'bg-slate-800/80 text-slate-400 border-slate-700 hover:text-slate-200'
                }`}
              >
                {c.is_active ? t('common.active') : t('common.inactive')}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default SuperAdminSettings;
