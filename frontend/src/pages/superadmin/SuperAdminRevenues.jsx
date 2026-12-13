import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { TrendingUp, Activity, Wallet, CalendarDays } from 'lucide-react';
import {
  BarChart, Bar, Cell, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts';
import { fetchSuperAdminStats } from '../../services/superadminService';
import { formatCompactMoney, formatMoney } from '../../utils/format';
import {
  CHART_TOOLTIP, KPICard, PLAN_COLORS, SaError, SaLoading, SaPageHeader,
} from './saShared';

const MONTH_LABELS_FR = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Août', 'Sept', 'Oct', 'Nov', 'Déc'];
const MONTH_LABELS_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const SuperAdminRevenues = () => {
  const { t, i18n } = useTranslation();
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

  // Build a continuous 6-month timeline ending at the current month so single-month data never collapses into a lonely dot
  const revenueData = useMemo(() => {
    const raw = stats?.revenus?.par_mois || [];
    const byKey = new Map();
    raw.forEach((r) => {
      const key = String(r.mois || '').slice(0, 7); // YYYY-MM
      if (key) {
        byKey.set(key, {
          revenus: Number(r.total) || 0,
          count: Number(r.count) || 0,
        });
      }
    });

    const isEn = (i18n.language || 'fr').startsWith('en');
    const labels = isEn ? MONTH_LABELS_EN : MONTH_LABELS_FR;
    const now = new Date();
    const months = [];
    for (let offset = 5; offset >= 0; offset -= 1) {
      const d = new Date(now.getFullYear(), now.getMonth() - offset, 1);
      const y = d.getFullYear();
      const m = d.getMonth();
      const key = `${y}-${String(m + 1).padStart(2, '0')}`;
      const hit = byKey.get(key);
      months.push({
        key,
        mois: `${labels[m]} ${String(y).slice(2)}`,
        revenus: hit?.revenus || 0,
        count: hit?.count || 0,
      });
    }
    return months;
  }, [stats, i18n.language]);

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

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          icon={Wallet}
          label={t('superadmin.totalRevenue')}
          value={formatCompactMoney(revenus.total)}
          sub={formatMoney(revenus.total || 0)}
          color="bg-emerald-500"
        />
        <KPICard
          icon={CalendarDays}
          label={t('superadmin.kpiRevenue')}
          value={formatCompactMoney(revenus.ce_mois)}
          sub={formatMoney(revenus.ce_mois || 0)}
          color="bg-amber-500"
        />
        <KPICard
          icon={Activity}
          label="MRR"
          value={formatCompactMoney(revenus.mrr)}
          sub={t('superadmin.mrrHint')}
          color="bg-violet-500"
        />
        <KPICard
          icon={TrendingUp}
          label="ARR"
          value={formatCompactMoney(revenus.arr)}
          sub={t('superadmin.arrHint')}
          color="bg-sky-500"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="sa-cp-panel p-6">
          <div className="flex items-center justify-between mb-5">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-slate-400 font-bold">
                6-MONTH REVENUE STREAM
              </p>
              <h2 className="text-slate-100 font-bold text-base mt-0.5">
                {t('superadmin.revenueChart')}
              </h2>
            </div>
            <span className="font-mono text-xs font-bold text-amber-400">
              {formatMoney(revenus.total || 0)}
            </span>
          </div>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={revenueData} barSize={34} barCategoryGap="24%">
              <defs>
                <linearGradient id="saRevBarGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#f59e0b" stopOpacity={1} />
                  <stop offset="100%" stopColor="#d97706" stopOpacity={0.55} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
              <XAxis
                dataKey="mois"
                stroke="#475569"
                tick={{ fill: '#94a3b8', fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                stroke="#475569"
                tick={{ fill: '#94a3b8', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v) => formatCompactMoney(v)}
              />
              <Tooltip
                formatter={(v) => [formatMoney(v), t('superadmin.kpiRevenue')]}
                {...CHART_TOOLTIP}
              />
              <Bar dataKey="revenus" fill="url(#saRevBarGrad)" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="sa-cp-panel p-6">
          <div className="mb-5">
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-slate-400 font-bold">
              SUBSCRIPTION MIX
            </p>
            <h2 className="text-slate-100 font-bold text-base mt-0.5">
              {t('superadmin.planDistribution')}
            </h2>
          </div>
          {planData.length === 0 ? (
            <p className="text-slate-500 text-sm py-12 text-center">{t('common.noData')}</p>
          ) : (
            <div className="space-y-5">
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={planData} barSize={34} barCategoryGap="28%">
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" vertical={false} />
                  <XAxis
                    dataKey="name"
                    stroke="#475569"
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis hide />
                  <Tooltip
                    formatter={(v, _name, item) => [
                      `${v} ${t('superadmin.kpiSchools').toLowerCase()} · ${formatMoney(item?.payload?.total || 0)}`,
                      item?.payload?.name || '',
                    ]}
                    {...CHART_TOOLTIP}
                  />
                  <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                    {planData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div className="space-y-2 pt-2 border-t border-slate-800/80">
                {planData.map((p) => (
                  <div key={p.name} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: p.color }} />
                      <span className="text-slate-300 truncate">{p.name}</span>
                    </div>
                    <span className="font-mono font-bold text-slate-100 shrink-0 ml-3">
                      {p.value} · <span className="text-amber-300">{formatMoney(p.total)}</span>
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SuperAdminRevenues;
