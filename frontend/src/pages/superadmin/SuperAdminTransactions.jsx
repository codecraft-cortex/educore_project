import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { fetchSuperAdminSchools } from '../../services/superadminService';
import { formatDate, formatMoney } from '../../utils/format';
import { SaError, SaLoading, SaPageHeader, usePlanLabel } from './saShared';

/** Paiements d’abonnement plateforme (montant payé par école). */
const SuperAdminTransactions = () => {
  const { t } = useTranslation();
  const planLabel = usePlanLabel();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError('');
      try {
        const data = await fetchSuperAdminSchools({ page_size: 100 });
        if (cancelled) return;
        const list = (data.results || [])
          .filter((s) => s.subscription && Number(s.subscription.amount_paid) > 0)
          .map((s) => ({
            id: s.id,
            school: s.name,
            plan: s.subscription.plan,
            amount: s.subscription.amount_paid,
            renewals: s.subscription.renewal_count,
            end_date: s.subscription.end_date,
          }))
          .sort((a, b) => Number(b.amount) - Number(a.amount));
        setRows(list);
      } catch (err) {
        if (!cancelled) setError(err.response?.data?.error || t('errors.loadSuperadmin'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  if (loading) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saTransactions')}
        subtitle={t('superadmin.txLede')}
      />
      <SaError message={error} />

      <div className="glass-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-slate-400 border-b border-white/5">
                <th className="px-4 py-3 font-medium">{t('superadmin.colSchool')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colPlan')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.amountPaid')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.renewals')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colExpiry')}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className="border-b border-white/5 text-slate-200">
                  <td className="px-4 py-3 font-semibold text-white">{r.school}</td>
                  <td className="px-4 py-3">{planLabel(r.plan)}</td>
                  <td className="px-4 py-3">{formatMoney(r.amount)}</td>
                  <td className="px-4 py-3">{r.renewals ?? 0}</td>
                  <td className="px-4 py-3">{formatDate(r.end_date)}</td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-slate-500">{t('common.noData')}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminTransactions;
