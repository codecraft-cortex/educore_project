import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Building2, Users, TrendingUp, Activity, CheckCircle, AlertCircle,
  CreditCard, KeyRound, Database, Ticket, ArrowUpRight, Sparkles,
} from 'lucide-react';
import {
  AreaChart, Area, PieChart, Pie, Cell, BarChart, Bar,
  XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts';
import { fetchSuperAdminStats } from '../../services/superadminService';
import { formatCompactMoney, formatDate, formatMoney } from '../../utils/format';
import { displayFirstName } from '../../utils/userDisplay';
import { getDaypartGreeting } from '../../utils/greeting';
import { useAuth } from '../../context/AuthContext';
import EarlySlotsBanner from '../../components/EarlySlotsBanner';
import {
  KPICard, PLAN_COLORS, SaError, SaLoading, CHART_TOOLTIP,
} from './saShared';

const MONTH_LABELS_FR = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Août', 'Sept', 'Oct', 'Nov', 'Déc'];
const MONTH_LABELS_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const SuperAdminHome = () => {
  const { t, i18n } = useTranslation();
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

  const revenueData = useMemo(() => {
    const raw = stats?.revenus?.par_mois || [];
    const byKey = new Map();
    raw.forEach((r) => {
      const key = String(r.mois || '').slice(0, 7);
      if (key) byKey.set(key, Number(r.total) || 0);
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
      months.push({
        mois: `${labels[m]} ${String(y).slice(2)}`,
        revenus: byKey.get(key) || 0,
      });
    }
    return months;
  }, [stats, i18n.language]);

  const subStatusData = useMemo(() => {
    if (!stats?.ecoles) return [];
    return [
      { name: t('superadmin.chartActive'), value: stats.ecoles.actives || 0, color: '#10b981' },
      { name: t('superadmin.chartGrace'), value: stats.ecoles.en_grace || 0, color: '#f59e0b' },
      { name: t('superadmin.chartExpired'), value: stats.ecoles.expirees || 0, color: '#ef4444' },
    ];
  }, [stats, t]);

  const totalSubCount = useMemo(
    () => Math.max(subStatusData.reduce((acc, item) => acc + item.value, 0), 1),
    [subStatusData],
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

  const ecoles = stats?.ecoles || {};
  const revenus = stats?.revenus || {};
  const eleves = stats?.eleves || {};
  const firstName = displayFirstName(user, t('nav.userFallback'));
  const greetingTitle = `${getDaypartGreeting(t)}, ${firstName}`;

  const quickOps = [
    { to: '/superadmin/schools', icon: Building2, label: t('nav.saSchools') },
    { to: '/superadmin/subscriptions', icon: CreditCard, label: t('nav.saSubscriptions') },
    { to: '/superadmin/password-resets', icon: KeyRound, label: t('nav.saPasswordResets') },
    { to: '/superadmin/backups', icon: Database, label: t('nav.saBackups') },
    { to: '/superadmin/tickets', icon: Ticket, label: t('nav.saTickets') },
  ];

  return (
    <div className="sa-dash space-y-6 w-full min-w-0">
      {/* ── Executive Mission Control Hero ── */}
      <section className="sa-cp-hero">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 font-mono text-[11px] font-bold uppercase tracking-[0.14em] text-amber-400">
              <Sparkles className="w-3.5 h-3.5" />
              <span>EDUCORE SAAS HQ · {formatDate(stats?.generated_at)}</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-100 tracking-tight">
              {greetingTitle}
            </h1>
            <p className="text-slate-400 text-sm max-w-xl">
              {t('superadmin.title')}
            </p>
          </div>

          {/* Live MRR / ARR Telemetry Readout */}
          <div className="flex flex-wrap items-stretch gap-3">
            <div className="rounded-xl bg-slate-950/70 border border-amber-500/25 px-4 py-3 min-w-[165px]">
              <p className="font-mono text-[10px] uppercase tracking-[0.12em] text-amber-400/90 font-bold">
                MRR LIVE
              </p>
              <p className="text-xl sm:text-2xl font-extrabold text-white tabular-nums mt-0.5">
                {formatCompactMoney(revenus.mrr)}
                <span className="text-xs font-semibold text-slate-400 ml-1">FCFA</span>
              </p>
            </div>
            <div className="rounded-xl bg-slate-950/70 border border-emerald-500/25 px-4 py-3 min-w-[165px]">
              <p className="font-mono text-[10px] uppercase tracking-[0.12em] text-emerald-400/90 font-bold">
                ARR PROJECTION
              </p>
              <p className="text-xl sm:text-2xl font-extrabold text-white tabular-nums mt-0.5">
                {formatCompactMoney(revenus.arr)}
                <span className="text-xs font-semibold text-slate-400 ml-1">FCFA</span>
              </p>
            </div>
          </div>
        </div>

        {/* Quick Ops Strip */}
        <div className="mt-5 pt-4 border-t border-slate-800/80 flex flex-wrap items-center gap-2">
          {quickOps.map((op) => {
            const Icon = op.icon;
            return (
              <Link
                key={op.to}
                to={op.to}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900/80 hover:bg-amber-500/15 border border-slate-800 hover:border-amber-500/40 text-xs font-semibold text-slate-200 hover:text-amber-200 transition-colors"
              >
                <Icon className="w-3.5 h-3.5 text-amber-400" />
                <span>{op.label}</span>
                <ArrowUpRight className="w-3 h-3 opacity-60" />
              </Link>
            );
          })}
        </div>
      </section>

      <SaError message={error} />

      {typeof stats?.parrainage?.slots_promo_restants === 'number' ? (
        <EarlySlotsBanner slotsLeft={stats.parrainage.slots_promo_restants} />
      ) : null}

      {/* ── 5-Column Precision Telemetry Tiles ── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4 w-full">
        <KPICard
          icon={Building2}
          label={t('superadmin.kpiSchools')}
          value={ecoles.total ?? '—'}
          sub={t('common.newThisMonth', { count: ecoles.nouvelles_mois || 0 })}
          color="bg-amber-500"
        />
        <KPICard
          icon={Users}
          label={t('common.students')}
          value={eleves.total ?? '—'}
          sub={`${eleves.moyenne_par_ecole ?? '—'} / ${t('common.school').toLowerCase()}`}
          color="bg-indigo-500"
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
          label={t('superadmin.totalRevenue')}
          value={formatCompactMoney(revenus.total)}
          sub={`${t('superadmin.kpiRevenue')} : ${formatCompactMoney(revenus.ce_mois)} FCFA`}
          color="bg-sky-500"
        />
        <KPICard
          icon={Activity}
          label="MRR"
          value={formatCompactMoney(revenus.mrr)}
          sub={`${t('superadmin.mrrHint')} · ARR ${formatCompactMoney(revenus.arr)}`}
          color="bg-violet-500"
        />
      </div>

      {/* ── Asymmetric 12-Col Analytics Bento ── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 w-full">
        {/* Revenue Trajectory (7 cols) */}
        <div className="sa-cp-panel p-6 lg:col-span-7 min-w-0">
          <div className="flex items-center justify-between mb-5">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-slate-400 font-bold">
                FINANCE TELEMETRY
              </p>
              <h2 className="text-slate-100 font-bold text-base mt-0.5">
                {t('superadmin.revenueChart')}
              </h2>
            </div>
            <span className="font-mono text-xs font-bold text-amber-400">
              {formatMoney(revenus.total || 0)}
            </span>
          </div>
          <ResponsiveContainer width="100%" height={235}>
            <BarChart data={revenueData} barSize={32} barCategoryGap="24%">
              <defs>
                <linearGradient id="saHomeRevBar" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#f59e0b" stopOpacity={1} />
                  <stop offset="100%" stopColor="#d97706" stopOpacity={0.55} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
              <XAxis dataKey="mois" stroke="#475569" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis stroke="#475569" tick={{ fill: '#94a3b8', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => formatCompactMoney(v)} />
              <Tooltip
                formatter={(v) => [formatMoney(v), t('superadmin.kpiRevenue')]}
                {...CHART_TOOLTIP}
              />
              <Bar dataKey="revenus" fill="url(#saHomeRevBar)" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Subscription Health Donut (5 cols) */}
        <div className="sa-cp-panel p-6 lg:col-span-5 min-w-0 flex flex-col justify-between">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-slate-400 font-bold">
              FLEET STATUS
            </p>
            <h2 className="text-slate-100 font-bold text-base mt-0.5 mb-3">
              {t('superadmin.subscriptionChart')}
            </h2>
          </div>

          <ResponsiveContainer width="100%" height={165}>
            <PieChart>
              <Pie
                data={subStatusData}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={74}
                paddingAngle={4}
                dataKey="value"
                strokeWidth={2}
                stroke="#0C1220"
              >
                {subStatusData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip formatter={(v, name) => [v, name]} {...CHART_TOOLTIP} />
            </PieChart>
          </ResponsiveContainer>

          <div className="mt-3 space-y-2.5">
            {subStatusData.map((item) => {
              const pct = Math.round((item.value / totalSubCount) * 100);
              return (
                <div key={item.name} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full" style={{ background: item.color }} />
                      <span className="text-slate-300 font-medium">{item.name}</span>
                    </div>
                    <span className="font-mono font-bold text-slate-100 tabular-nums">
                      {item.value} <span className="text-slate-500 font-normal">({pct}%)</span>
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-800/90 overflow-hidden">
                    <div
                      className="h-full rounded-full"
                      style={{ width: `${pct}%`, background: item.color }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* ── Bottom Split : Plan Distribution & System Alerts ── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 w-full">
        <div className="sa-cp-panel p-6 lg:col-span-7 min-w-0">
          <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-slate-400 font-bold">
            OFFER MIX
          </p>
          <h2 className="text-slate-100 font-bold text-base mt-0.5 mb-5">
            {t('superadmin.planDistribution')}
          </h2>
          {planData.length === 0 ? (
            <p className="text-slate-500 text-sm py-8 text-center">{t('common.noData')}</p>
          ) : (
            <ResponsiveContainer width="100%" height={190}>
              <BarChart data={planData} barSize={30} barCategoryGap="28%">
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.08)" vertical={false} />
                <XAxis dataKey="name" stroke="#475569" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis hide />
                <Tooltip
                  formatter={(v) => [v, t('superadmin.kpiSchools')]}
                  {...CHART_TOOLTIP}
                />
                <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                  {planData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="sa-cp-panel p-6 lg:col-span-5 min-w-0 flex flex-col justify-between">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-slate-400 font-bold">
              OPS FEED & ALERTS
            </p>
            <h2 className="text-slate-100 font-bold text-base mt-0.5 mb-4">
              {t('common.alerts') || 'Alertes plateforme'}
            </h2>
            {(stats?.alertes || []).length === 0 ? (
              <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/10 p-4 flex items-center gap-3 text-sm text-emerald-300">
                <CheckCircle className="w-5 h-5 shrink-0" />
                <span>Aucune alerte critique — tous les systèmes sont nominaux.</span>
              </div>
            ) : (
              <div className="space-y-2.5">
                {stats.alertes.map((a, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 flex items-start gap-2.5 text-sm text-amber-200"
                  >
                    <AlertCircle className="w-4 h-4 mt-0.5 shrink-0 text-amber-400" />
                    <span>{a.message || a.type}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="mt-5 pt-4 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400">
            <span className="font-mono">
              Early Adopters: <strong className="text-amber-300">{stats?.parrainage?.early_adopters ?? 0}</strong>
            </span>
            <Link
              to="/superadmin/revenues"
              className="inline-flex items-center gap-1 text-amber-400 hover:text-amber-300 font-semibold"
            >
              <span>{t('nav.saRevenues')}</span>
              <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminHome;
