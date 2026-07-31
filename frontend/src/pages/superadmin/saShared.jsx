import React from 'react';
import { useTranslation } from 'react-i18next';
import { Loader2 } from 'lucide-react';

export const PLAN_KEYS = {
  monthly_classic: 'planMonthly',
  monthly_loyalty: 'planLoyalty',
  annual_standard: 'planAnnual',
  annual_promo: 'planPromo',
};

export const PLAN_COLORS = ['#6366f1', '#3b82f6', '#10b981', '#f59e0b'];

export const PLAN_OPTIONS = [
  { plan: 'monthly_classic', duration_days: 30 },
  { plan: 'monthly_loyalty', duration_days: 30 },
  { plan: 'annual_standard', duration_days: 365 },
  { plan: 'annual_promo', duration_days: 365 },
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
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color} shadow-lg shadow-black/20`}>
        <Icon className="w-5 h-5 text-white" />
      </div>
    </div>
    <div className="z-10">
      <p className="text-slate-400 text-xs font-medium mb-1">{label}</p>
      <p className="text-slate-50 text-2xl font-black tracking-tight">{value}</p>
      {sub ? <p className="text-slate-400 text-xs mt-1 font-medium">{sub}</p> : null}
    </div>
  </div>
);

export const StatusBadge = ({ school }) => {
  const { t } = useTranslation();
  const sub = school?.subscription;
  let status = t('superadmin.noSubscription');
  let className = 'bg-gray-500/10 text-gray-400 border border-gray-500/20';
  if (sub?.is_expired) {
    status = t('superadmin.statusExpired');
    className = 'bg-red-500/10 text-red-400 border border-red-500/20';
  } else if (sub?.is_in_grace) {
    status = t('superadmin.statusGrace');
    className = 'bg-amber-500/10 text-amber-400 border border-amber-500/20';
  } else if (sub?.is_active) {
    status = t('superadmin.statusActive');
    className = 'bg-green-500/10 text-green-400 border border-green-500/20';
  }
  return <span className={`px-2 py-0.5 rounded text-xs font-bold ${className}`}>{status}</span>;
};

export const SaLoading = () => {
  const { t } = useTranslation();
  return (
    <div className="flex justify-center py-24 text-slate-400">
      <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('superadmin.loading')}
    </div>
  );
};

export const SaPageHeader = ({ title, subtitle, actions }) => (
  <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
    <div>
      <h1 className="text-2xl font-bold text-white">{title}</h1>
      {subtitle ? <p className="text-gray-400 text-sm mt-1">{subtitle}</p> : null}
    </div>
    {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
  </div>
);

export const SaError = ({ message }) =>
  message ? (
    <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
      {message}
    </div>
  ) : null;

export const SaMsg = ({ message }) =>
  message ? (
    <div className="rounded-lg border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-200">
      {message}
    </div>
  ) : null;
