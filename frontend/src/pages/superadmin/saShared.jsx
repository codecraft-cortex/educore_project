import React from 'react';
import { useTranslation } from 'react-i18next';
import { InlineLoader } from '../../components/Loading';

export const PLAN_KEYS = {
  classic: 'planClassic',
  loyalty: 'planClassic',
  monthly_classic: 'planClassic',
  monthly_loyalty: 'planClassic',
  annual_standard: 'planAnnual',
  annual_promo: 'planAnnual',
  sandbox: 'planSandbox',
};

export const PLAN_COLORS = ['#f59e0b', '#10b981', '#6366f1', '#38bdf8', '#f43f5e'];

export const PLAN_OPTIONS = [
  { plan: 'classic', duration_months: 1, duration_days: 30 },
  { plan: 'classic', duration_months: 3, duration_days: 90 },
  { plan: 'classic', duration_months: 6, duration_days: 180 },
  { plan: 'classic', duration_months: 12, duration_days: 365 },
];

export function usePlanLabel() {
  const { t } = useTranslation();
  return (plan) => {
    const key = PLAN_KEYS[plan];
    return key ? t(`superadmin.${key}`) : plan || '—';
  };
}

export const KPICard = ({ icon: Icon, label, value, sub, color }) => (
  <div className="sa-cp-kpi-tile">
    <div className={`absolute top-0 left-0 right-0 h-[2px] ${color || 'bg-amber-500'} opacity-80`} />
    <div className="flex items-center justify-between mb-3">
      <span className="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-slate-400">
        {label}
      </span>
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${color || 'bg-amber-500'} text-white shadow-sm`}>
        <Icon className="w-4 h-4 text-white" />
      </div>
    </div>
    <p className="text-slate-100 text-2xl sm:text-[28px] font-extrabold tracking-tight tabular-nums leading-none">
      {value}
    </p>
    {sub ? (
      <p className="text-slate-400 text-xs mt-2 font-medium truncate">{sub}</p>
    ) : null}
  </div>
);

export const StatusBadge = ({ school }) => {
  const { t } = useTranslation();
  const sub = school?.subscription;
  let status = t('superadmin.noSubscription');
  let className = 'bg-slate-800/80 text-slate-300 border border-slate-700';
  if (sub?.is_expired) {
    status = t('superadmin.statusExpired');
    className = 'bg-rose-500/15 text-rose-300 border border-rose-500/35';
  } else if (sub?.is_in_grace) {
    status = t('superadmin.statusGrace');
    className = 'bg-amber-500/15 text-amber-300 border border-amber-500/35';
  } else if (sub?.is_active) {
    status = t('superadmin.statusActive');
    className = 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/35';
  }
  return <span className={`px-2.5 py-0.5 rounded-md text-[11px] font-bold font-mono ${className}`}>{status}</span>;
};

export const CHART_TOOLTIP = {
  contentStyle: {
    background: '#0D1424',
    border: '1px solid rgba(245, 158, 11, 0.32)',
    borderRadius: 12,
    color: '#F8FAFC',
    boxShadow: '0 16px 40px rgba(0, 0, 0, 0.65)',
    padding: '10px 14px',
    fontSize: 12,
  },
  labelStyle: { color: '#94A3B8', fontWeight: 700, marginBottom: 4, fontFamily: 'monospace' },
  itemStyle: { color: '#FDE68A', fontWeight: 600 },
  wrapperStyle: { outline: 'none', zIndex: 20 },
  cursor: { fill: 'rgba(245, 158, 11, 0.08)' },
};

export const SaLoading = () => {
  const { t } = useTranslation();
  return (
    <div className="flex justify-center py-24">
      <InlineLoader label={t('superadmin.loading')} size={20} />
    </div>
  );
};

export const SaPageHeader = ({ title, subtitle, actions }) => (
  <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end gap-4 pb-4 border-b border-slate-800/80">
    <div>
      <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-amber-400/90 mb-1">
        EDUCORE // CONTROL PLANE
      </p>
      <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-100 tracking-tight">{title}</h1>
      {subtitle ? <p className="text-slate-400 text-xs sm:text-sm mt-1">{subtitle}</p> : null}
    </div>
    {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
  </div>
);

export const SaError = ({ message }) =>
  message ? (
    <div className="rounded-xl border border-red-500/35 bg-red-500/12 px-4 py-3 text-sm text-red-200">
      {message}
    </div>
  ) : null;

export const SaMsg = ({ message }) =>
  message ? (
    <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/12 px-4 py-3 text-sm text-emerald-200">
      {message}
    </div>
  ) : null;
