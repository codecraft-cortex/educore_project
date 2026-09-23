import React from 'react';
import { useTranslation } from 'react-i18next';
import { Loader2 } from 'lucide-react';

export const PLAN_KEYS = {
  classic: 'planClassic',
  loyalty: 'planClassic',
  monthly_classic: 'planClassic',
  monthly_loyalty: 'planClassic',
  annual_standard: 'planAnnual',
  annual_promo: 'planAnnual',
  sandbox: 'planSandbox',
};

export const PLAN_COLORS = ['#ef4444', '#f59e0b', '#10b981', '#3b82f6', '#8b5cf6'];

export const PLAN_OPTIONS = [
  { plan: 'classic', duration_months: 1, duration_days: 30 },
  { plan: 'classic', duration_months: 3, duration_days: 90 },
  { plan: 'classic', duration_months: 6, duration_days: 180 },
  { plan: 'classic', duration_months: 9, duration_days: 270 },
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
  <div className="glass-card p-5 flex flex-col justify-between hover:-translate-y-1 transition-all duration-300 relative overflow-hidden">
    <div className="flex items-center justify-between mb-4 z-10">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color} shadow-md shadow-black/10`}>
        <Icon className="w-5 h-5 text-white" />
      </div>
    </div>
    <div className="z-10">
      <p className="text-slate-500 text-xs font-medium mb-1">{label}</p>
      <p className="text-slate-900 text-2xl font-black tracking-tight">{value}</p>
      {sub ? <p className="text-slate-500 text-xs mt-1 font-medium">{sub}</p> : null}
    </div>
  </div>
);

export const StatusBadge = ({ school }) => {
  const { t } = useTranslation();
  const sub = school?.subscription;
  let status = t('superadmin.noSubscription');
  let className = 'bg-slate-100 text-slate-600 border border-slate-200';
  if (sub?.is_expired) {
    status = t('superadmin.statusExpired');
    className = 'bg-red-50 text-red-700 border border-red-200';
  } else if (sub?.is_in_grace) {
    status = t('superadmin.statusGrace');
    className = 'bg-amber-50 text-amber-800 border border-amber-200';
  } else if (sub?.is_active) {
    status = t('superadmin.statusActive');
    className = 'bg-emerald-50 text-emerald-800 border border-emerald-200';
  }
  return <span className={`px-2 py-0.5 rounded text-xs font-bold ${className}`}>{status}</span>;
};

export const CHART_TOOLTIP = {
  contentStyle: {
    background: '#ffffff',
    border: '1px solid #e2e8f0',
    borderRadius: 14,
    color: '#0f172a',
    boxShadow: '0 12px 32px rgba(15, 23, 42, 0.08)',
    padding: '10px 12px',
    fontSize: 12,
  },
  labelStyle: { color: '#64748B', fontWeight: 600, marginBottom: 4 },
  itemStyle: { color: '#334155', fontWeight: 500 },
  wrapperStyle: { outline: 'none', zIndex: 20 },
  cursor: { fill: 'rgba(15, 23, 42, 0.04)' },
};

export const SaLoading = () => {
  const { t } = useTranslation();
  return (
    <div className="flex justify-center py-24 text-slate-500">
      <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('superadmin.loading')}
    </div>
  );
};

export const SaPageHeader = ({ title, subtitle, actions }) => (
  <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
    <div>
      <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
      {subtitle ? <p className="text-slate-500 text-sm mt-1">{subtitle}</p> : null}
    </div>
    {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
  </div>
);

export const SaError = ({ message }) =>
  message ? (
    <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      {message}
    </div>
  ) : null;

export const SaMsg = ({ message }) =>
  message ? (
    <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
      {message}
    </div>
  ) : null;
