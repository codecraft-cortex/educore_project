import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Building2, Users, TrendingUp, Activity, CheckCircle, AlertCircle,
} from 'lucide-react';
import {
  AreaChart, Area, PieChart, Pie, Cell, BarChart, Bar,
  XAxis, YAxis, Tooltip, ResponsiveContainer,
} from 'recharts';
import { fetchSuperAdminStats } from '../../services/superadminService';
import { formatCompactMoney, formatDate, formatMoney } from '../../utils/format';
import { displayFirstName } from '../../utils/userDisplay';
import { getDaypartGreeting } from '../../utils/greeting';
import { useAuth } from '../../context/AuthContext';
import EarlySlotsBanner from '../../components/EarlySlotsBanner';
import {
  KPICard, PLAN_COLORS, PLAN_KEYS, SaError, SaLoading, SaPageHeader, CHART_TOOLTIP,
} from './saShared';

const SuperAdminHome = () => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError('');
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

  const revenueData = useMemo(
    () => (stats?.revenus?.par_mois || []).map((r) => ({
      mois: r.mois?.slice(5) || r.mois,
      revenus: Number(r.total) || 0,
    })),
    [stats],
  );

  const subStatusData = useMemo(() => {
    if (!stats?.ecoles) return [];
    return [
      { name: t('superadmin.chartActive'), value: stats.ecoles.actives || 0, color: '#10b981' },
      { name: t('superadmin.chartGrace'), value: stats.ecoles.en_grace || 0, color: '#f59e0b' },
      { name: t('superadmin.chartExpired'), value: stats.ecoles.expirees || 0, color: '#ef4444' },
    ];
  }, [stats, t]);

  const planData = useMemo(
    () => (stats?.plans || []).map((p, i) => ({
      name: p.label || p.plan,
      value: Number(p.count) || 0,
      total: Number(p.total) || 0,
      color: PLAN_COLORS[i % PLAN_COLORS.length],
    })),
    [stats],
  );

  if (loading) return <SaLoading />;

  const ecoles = stats?.ecoles || {};
  const revenus = stats?.revenus || {};
  const eleves = stats?.eleves || {};
  const firstName = displayFirstName(user, t('nav.userFallback'));
  const greetingTitle = `${getDaypartGreeting(t)}, ${firstName}`;

  return (
    <div className="sa-dash space-y-6 w-full min-w-0">
      <SaPageHeader
        title={greetingTitle}
        subtitle={`${t('superadmin.title')} · ${formatDate(stats?.generated_at)}`}
        actions={(
          <Link
            to="/superadmin/schools"
            className="flex items-center gap-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium shadow-md shadow-primary/25"
          >
            <Building2 className="w-4 h-4" />
            {t('nav.saSchools')}
          </Link>
        )}
      />

      <SaError message={error} />

      {typeof stats?.parrainage?.slots_promo_restants === 'number' ? (
        <EarlySlotsBanner slotsLeft={stats.parrainage.slots_promo_restants} />
      ) : null}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4 w-full">
        <KPICard
          icon={Building2}
          label={t('superadmin.kpiSchools')}
          value={ecoles.total ?? '—'}
          sub={t('common.newThisMonth', { count: ecoles.nouvelles_mois || 0 })}
          color="bg-red-500"
        />
        <KPICard
          icon={Users}
          label={t('common.students')}
          value={eleves.total ?? '—'}
          sub={`${eleves.moyenne_par_ecole ?? '—'} / ${t('common.school').toLowerCase()}`}
          color="bg-amber-500"
        />
        <KPICard
          icon={CheckCircle}
          label={t('superadmin.kpiActiveSubs')}
          value={ecoles.actives ?? '—'}
          sub={`${ecoles.en_grace || 0} ${t('superadmin.chartGrace').toLowerCase()}`}
          color="bg-emerald-500"
        />
        <KPICard
          icon={TrendingUp}
          label={t('superadmin.kpiRevenue')}
          value={formatCompactMoney(revenus.ce_mois)}
          sub="FCFA"
          color="bg-orange-500"
        />
        <KPICard
          icon={Activity}
          label="MRR"
          value={formatCompactMoney(revenus.mrr)}
          sub={`${t('superadmin.mrrHint')} · ARR ${formatCompactMoney(revenus.arr)}`}
          color="bg-violet-500"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 w-full">
        <div className="glass-panel p-6 min-w-0">
          <h2 className="text-slate-900 font-bold mb-6">{t('superadmin.revenueChart')}</h2>
          {revenueData.length === 0 ? (
            <p className="text-slate-500 text-sm">{t('common.noData')}</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={revenueData}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="mois" stroke="#94a3b8" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis stroke="#94a3b8" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => formatCompactMoney(v)} />
                <Tooltip
                  formatter={(v) => [formatMoney(v), t('superadmin.kpiRevenue')]}
                  {...CHART_TOOLTIP}
                />
                <Area type="monotone" dataKey="revenus" stroke="#f59e0b" fill="url(#revGrad)" strokeWidth={2.5} dot={{ r: 3, fill: '#f59e0b', strokeWidth: 0 }} />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="glass-panel p-6 min-w-0">
          <h2 className="text-slate-900 font-bold mb-6">{t('superadmin.subscriptionChart')}</h2>
          <ResponsiveContainer width="100%" height={160}>
            <PieChart>
              <Pie data={subStatusData} cx="50%" cy="50%" innerRadius={48} outerRadius={72} paddingAngle={4} dataKey="value" strokeWidth={3} stroke="#ffffff">
                {subStatusData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip
                formatter={(v, name) => [v, name]}
                {...CHART_TOOLTIP}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="mt-2 space-y-2">
            {subStatusData.map((item) => (
              <div key={item.name} className="flex items-center justify-between text-sm">
                <div className="flex items-center">
                  <span className="w-2.5 h-2.5 rounded-full mr-2" style={{ background: item.color }} />
                  <span className="text-slate-500">{item.name}</span>
                </div>
                <span className="font-bold text-slate-900">{item.value}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-6 min-w-0">
          <h2 className="text-slate-900 font-bold mb-6">{t('superadmin.planDistribution')}</h2>
          {planData.length === 0 ? (
            <p className="text-slate-500 text-sm">{t('common.noData')}</p>
          ) : (
            <ResponsiveContainer width="100%" height={160}>
              <BarChart data={planData} barSize={28} barCategoryGap="30%">
                <XAxis dataKey="name" stroke="#94a3b8" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis hide />
                <Tooltip
                  formatter={(v) => [v, t('superadmin.kpiSchools')]}
                  {...CHART_TOOLTIP}
                />
                <Bar dataKey="value" radius={[14, 14, 0, 0]}>
                  {planData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {(stats?.alertes || []).length > 0 && (
        <div className="glass-panel p-4 space-y-2">
          {stats.alertes.map((a, idx) => (
            <div key={idx} className="flex items-start gap-2 text-sm text-amber-800">
              <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
              <span>{a.message || a.type}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default SuperAdminHome;
