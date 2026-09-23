import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { TrendingUp, Activity, Wallet } from 'lucide-react';
import {
  AreaChart, Area, BarChart, Bar, Cell, XAxis, YAxis, Tooltip, ResponsiveContainer,
} from 'recharts';
import { fetchSuperAdminStats } from '../../services/superadminService';
import { formatCompactMoney, formatMoney } from '../../utils/format';
import {
  KPICard, PLAN_COLORS, PLAN_KEYS, SaError, SaLoading, SaPageHeader,
} from './saShared';

const SuperAdminRevenues = () => {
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

  const revenueData = useMemo(
    () => (stats?.revenus?.par_mois || []).map((r) => ({
      mois: r.mois?.slice(5) || r.mois,
      revenus: Number(r.total) || 0,
      count: r.count || 0,
    })),
    [stats],
  );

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

  const revenus = stats?.revenus || {};

  return (
    <div className="space-y-6">
      <SaPageHeader title={t('nav.saRevenues')} subtitle={t('superadmin.revenuesLede')} />
      <SaError message={error} />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KPICard icon={TrendingUp} label={t('superadmin.kpiRevenue')} value={formatCompactMoney(revenus.ce_mois)} sub="FCFA" color="bg-amber-600" />
        <KPICard icon={Activity} label="MRR" value={formatCompactMoney(revenus.mrr)} sub={t('superadmin.mrrHint')} color="bg-purple-600" />
        <KPICard icon={Wallet} label="ARR" value={formatCompactMoney(revenus.arr)} sub={`${t('superadmin.arrHint')} · ${t('superadmin.totalRevenue')}: ${formatMoney(revenus.total)}`} color="bg-blue-600" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel p-6">
          <h2 className="text-slate-900 font-bold mb-6">{t('superadmin.revenueChart')}</h2>
          {revenueData.length === 0 ? (
            <p className="text-slate-500 text-sm">{t('common.noData')}</p>
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={revenueData}>
                <defs>
                  <linearGradient id="saRevFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#6366f1" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#6366f1" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="mois" stroke="#94a3b8" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis stroke="#94a3b8" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => formatCompactMoney(v)} />
                <Tooltip formatter={(v) => formatMoney(v)} contentStyle={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 14, color: '#0f172a', boxShadow: '0 12px 32px rgba(15,23,42,0.08)' }} />
                <Area type="monotone" dataKey="revenus" stroke="#6366f1" fill="url(#saRevFill)" strokeWidth={2.5} dot={{ r: 3, fill: '#6366f1', strokeWidth: 0 }} />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>
        <div className="glass-panel p-6">
          <h2 className="text-slate-900 font-bold mb-6">{t('superadmin.planDistribution')}</h2>
          {planData.length === 0 ? (
            <p className="text-slate-500 text-sm">{t('common.noData')}</p>
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={planData} barSize={28} barCategoryGap="30%">
                <XAxis dataKey="name" stroke="#94a3b8" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis hide />
                <Tooltip formatter={(v) => formatMoney(v)} contentStyle={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 14, color: '#0f172a', boxShadow: '0 12px 32px rgba(15,23,42,0.08)' }} />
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
    </div>
  );
};

export default SuperAdminRevenues;
