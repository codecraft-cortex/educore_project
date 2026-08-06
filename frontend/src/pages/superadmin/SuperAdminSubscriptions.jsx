import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { CheckCircle, Clock, XCircle, Sparkles } from 'lucide-react';
import {
  fetchEarlyAdopters,
  fetchSuperAdminSchools,
  fetchSuperAdminStats,
} from '../../services/superadminService';
import { formatDate, formatMoney } from '../../utils/format';
import {
  KPICard, SaError, SaLoading, SaPageHeader, StatusBadge, usePlanLabel,
} from './saShared';

const SuperAdminSubscriptions = () => {
  const { t } = useTranslation();
  const planLabel = usePlanLabel();
  const [status, setStatus] = useState('active');
  const [schools, setSchools] = useState([]);
  const [stats, setStats] = useState(null);
  const [early, setEarly] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError('');
      try {
        const [sch, s, ea] = await Promise.all([
          fetchSuperAdminSchools({ status, page_size: 50 }),
          fetchSuperAdminStats(),
          fetchEarlyAdopters(),
        ]);
        if (cancelled) return;
        setSchools(sch.results || []);
        setStats(s);
        setEarly(ea);
      } catch (err) {
        if (!cancelled) setError(err.response?.data?.error || t('errors.loadSuperadmin'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [status, t]);

  if (loading && !stats) return <SaLoading />;

  const ecoles = stats?.ecoles || {};

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saSubscriptions')}
        subtitle={t('superadmin.subsLede')}
      />
      <SaError message={error} />

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KPICard icon={CheckCircle} label={t('superadmin.chartActive')} value={ecoles.actives ?? '—'} color="bg-green-600" />
        <KPICard icon={Clock} label={t('superadmin.chartGrace')} value={ecoles.en_grace ?? '—'} color="bg-amber-600" />
        <KPICard icon={XCircle} label={t('superadmin.chartExpired')} value={ecoles.expirees ?? '—'} color="bg-red-600" />
        <KPICard
          icon={Sparkles}
          label={t('superadmin.earlySlots')}
          value={early ? `${early.remaining_slots}/${early.total_slots}` : '—'}
          sub={t('superadmin.earlyUsed', { count: early?.used_slots || 0 })}
          color="bg-violet-600"
        />
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          { id: 'active', label: t('superadmin.chartActive') },
          { id: 'grace', label: t('superadmin.chartGrace') },
          { id: 'expired', label: t('superadmin.chartExpired') },
          { id: 'no_sub', label: t('superadmin.noSubscription') },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setStatus(tab.id)}
            className={`px-3 py-1.5 rounded-lg text-sm ${
              status === tab.id ? 'bg-primary text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="glass-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-100">
                <th className="px-4 py-3 font-medium">{t('superadmin.colSchool')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colPlan')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colExpiry')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colStatus')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.amountPaid')}</th>
              </tr>
            </thead>
            <tbody>
              {schools.map((school) => (
                <tr key={school.id} className="border-b border-slate-100 text-slate-700">
                  <td className="px-4 py-3 font-semibold text-slate-900">{school.name}</td>
                  <td className="px-4 py-3">{planLabel(school.subscription?.plan)}</td>
                  <td className="px-4 py-3">{formatDate(school.subscription?.end_date)}</td>
                  <td className="px-4 py-3"><StatusBadge school={school} /></td>
                  <td className="px-4 py-3">{formatMoney(school.subscription?.amount_paid || 0)}</td>
                </tr>
              ))}
              {schools.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-slate-500">{t('common.noData')}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {early?.early_adopters?.length > 0 && (
        <div className="glass-panel p-5">
          <h2 className="text-slate-900 font-bold mb-4">{t('superadmin.earlyList')}</h2>
          <ul className="space-y-2 text-sm text-slate-600">
            {early.early_adopters.map((s) => (
              <li key={s.id} className="flex justify-between border-b border-slate-100 pb-2">
                <span>#{s.order} {s.name}</span>
                <span className="text-slate-500">{s.date}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export default SuperAdminSubscriptions;
