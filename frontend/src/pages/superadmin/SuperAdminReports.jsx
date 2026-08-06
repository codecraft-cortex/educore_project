import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AlertCircle, Building2, Users, Gift } from 'lucide-react';
import { fetchSuperAdminStats } from '../../services/superadminService';
import { formatCompactMoney, formatDate } from '../../utils/format';
import { KPICard, SaError, SaLoading, SaPageHeader } from './saShared';

const SuperAdminReports = () => {
  const { t } = useTranslation();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const s = await fetchSuperAdminStats();
        if (!cancelled) setStats(s);
      } catch (err) {
        if (!cancelled) setError(err.response?.data?.error || t('errors.loadSuperadmin'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  if (loading) return <SaLoading />;

  const ecoles = stats?.ecoles || {};
  const eleves = stats?.eleves || {};
  const parrainage = stats?.parrainage || {};
  const revenus = stats?.revenus || {};

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saReports')}
        subtitle={t('superadmin.reportsLede', { date: formatDate(stats?.generated_at) })}
      />
      <SaError message={error} />

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KPICard icon={Building2} label={t('superadmin.kpiSchools')} value={ecoles.total ?? '—'} sub={`${ecoles.actives || 0} ${t('superadmin.chartActive').toLowerCase()}`} color="bg-primary" />
        <KPICard icon={Users} label={t('common.students')} value={eleves.total ?? '—'} color="bg-blue-600" />
        <KPICard icon={Gift} label={t('superadmin.referrals')} value={parrainage.total_parrainages ?? '—'} sub={t('superadmin.bonusSchools', { count: parrainage.ecoles_avec_bonus || 0 })} color="bg-emerald-600" />
        <KPICard icon={Building2} label={t('superadmin.totalRevenue')} value={formatCompactMoney(revenus.total)} color="bg-amber-600" />
      </div>

      <div className="glass-panel p-5 space-y-3">
        <h2 className="text-slate-900 font-bold">{t('superadmin.alerts')}</h2>
        {(stats?.alertes || []).length === 0 ? (
          <p className="text-slate-500 text-sm">{t('superadmin.noAlerts')}</p>
        ) : (
          stats.alertes.map((a, idx) => (
            <div key={idx} className="flex items-start gap-2 text-sm text-amber-200">
              <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
              <span>{a.message || a.type}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default SuperAdminReports;
