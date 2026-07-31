import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ExternalLink, Sparkles } from 'lucide-react';
import { fetchEarlyAdopters, fetchSuperAdminStats } from '../../services/superadminService';
import { useAuth } from '../../context/AuthContext';
import { SaError, SaLoading, SaPageHeader } from './saShared';

const SuperAdminSettings = () => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [early, setEarly] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [ea, s] = await Promise.all([fetchEarlyAdopters(), fetchSuperAdminStats()]);
        if (cancelled) return;
        setEarly(ea);
        setStats(s);
      } catch (err) {
        if (!cancelled) setError(err.response?.data?.error || t('errors.loadSuperadmin'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  if (loading) return <SaLoading />;

  const djangoAdminUrl = `${window.location.protocol}//${window.location.hostname}:8000/admin/`;

  return (
    <div className="space-y-6">
      <SaPageHeader title={t('nav.saSettings')} subtitle={t('superadmin.settingsLede')} />
      <SaError message={error} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel p-5 space-y-3">
          <h2 className="text-white font-bold">{t('superadmin.saAccount')}</h2>
          <p className="text-sm text-slate-300">
            <span className="text-slate-500">{t('common.user')}:</span>{' '}
            {user?.username || '—'}
          </p>
          <p className="text-sm text-slate-300">
            <span className="text-slate-500">Email:</span> {user?.email || '—'}
          </p>
          <p className="text-sm text-slate-300">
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
          <h2 className="text-white font-bold flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-amber-400" />
            {t('superadmin.earlySlots')}
          </h2>
          <p className="text-3xl font-black text-white">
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
    </div>
  );
};

export default SuperAdminSettings;
