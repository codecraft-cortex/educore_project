import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Bell, Eye, Power, RefreshCw, X } from 'lucide-react';
import {
  activateSchoolSubscription,
  fetchSchoolPayments,
  fetchSuperAdminSchools,
  remindSchoolRenewal,
  updateSuperAdminSchool,
} from '../../services/superadminService';
import { formatDate, formatMoney } from '../../utils/format';
import {
  PLAN_OPTIONS, SaError, SaLoading, SaMsg, SaPageHeader, StatusBadge, usePlanLabel,
} from './saShared';

const actionBtn =
  'inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs font-medium border transition-colors disabled:opacity-50';

const statusTone = (status) => {
  switch (status) {
    case 'complete':
      return 'bg-emerald-50 text-emerald-800 border-emerald-200';
    case 'pending':
      return 'bg-amber-50 text-amber-900 border-amber-200';
    case 'failed':
    case 'canceled':
    case 'expired':
      return 'bg-red-50 text-red-800 border-red-200';
    default:
      return 'bg-slate-50 text-slate-700 border-slate-200';
  }
};

const SuperAdminTransactions = () => {
  const { t } = useTranslation();
  const planLabel = usePlanLabel();
  const [schools, setSchools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [msg, setMsg] = useState('');
  const [search, setSearch] = useState('');
  const [activatingId, setActivatingId] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [plan, setPlan] = useState('classic-1');
  const [detailSchool, setDetailSchool] = useState(null);
  const [payments, setPayments] = useState([]);
  const [paymentsLoading, setPaymentsLoading] = useState(false);
  const [paymentsError, setPaymentsError] = useState('');

  const load = async (term = search) => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchSuperAdminSchools({
        page_size: 100,
        search: term || undefined,
      });
      const list = (data.results || [])
        .filter((s) => s.subscription)
        .sort((a, b) => Number(b.subscription?.amount_paid || 0) - Number(a.subscription?.amount_paid || 0));
      setSchools(list);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadSuperadmin'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load('');
  }, []);

  const openPayments = async (school) => {
    setDetailSchool(school);
    setPayments([]);
    setPaymentsError('');
    setPaymentsLoading(true);
    try {
      const data = await fetchSchoolPayments(school.id, { page_size: 100 });
      setPayments(data.results || []);
    } catch (err) {
      setPaymentsError(err.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setPaymentsLoading(false);
    }
  };

  const handleActivate = async (schoolId) => {
    const opt =
      PLAN_OPTIONS.find((p) => `${p.plan}-${p.duration_months}` === plan)
      || PLAN_OPTIONS[0];
    setMsg('');
    setError('');
    try {
      const result = await activateSchoolSubscription(schoolId, {
        plan: opt.plan,
        duration_months: opt.duration_months,
        duration_days: opt.duration_days,
        notes: 'Activation manuelle console SA (transactions)',
      });
      setMsg(result.message || t('superadmin.activateSuccess'));
      setActivatingId(null);
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadFailed'));
    }
  };

  const handleRemind = async (school) => {
    setBusyId(school.id);
    setMsg('');
    setError('');
    try {
      const result = await remindSchoolRenewal(school.id, { force: true });
      setMsg(result.message || t('superadmin.remindSuccess'));
      await load();
    } catch (err) {
      setError(
        err.response?.data?.message
        || err.response?.data?.error
        || t('errors.loadFailed'),
      );
    } finally {
      setBusyId(null);
    }
  };

  const handleToggleActive = async (school) => {
    setBusyId(school.id);
    setMsg('');
    setError('');
    try {
      await updateSuperAdminSchool(school.id, { is_active: !school.is_active });
      setMsg(
        school.is_active
          ? t('superadmin.schoolDeactivated', { name: school.name })
          : t('superadmin.schoolActivated', { name: school.name }),
      );
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setBusyId(null);
    }
  };

  const needsReminder = (sub) => {
    if (!sub?.end_date) return false;
    if (sub.is_expired || sub.is_in_grace) return true;
    return typeof sub.days_remaining === 'number' && sub.days_remaining <= 7;
  };

  if (loading && schools.length === 0) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saTransactions')}
        subtitle={t('superadmin.txLede')}
      />
      <SaError message={error} />
      <SaMsg message={msg} />

      <div className="glass-panel overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex flex-col sm:flex-row justify-between gap-3">
          <p className="text-slate-600 text-sm self-center">
            {schools.length} {t('common.school', { count: schools.length }).toLowerCase()}
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              load(search);
            }}
            className="flex gap-2"
          >
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t('superadmin.searchSchool')}
              className="bg-white border border-slate-200 text-slate-800 text-sm rounded-lg px-3 py-2"
            />
            <button type="submit" className="px-3 py-2 rounded-lg bg-slate-100 text-sm text-slate-700 border border-slate-200">
              {t('common.searchAction')}
            </button>
          </form>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-100">
                <th className="px-4 py-3 font-medium">{t('superadmin.colSchool')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colPlan')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.amountPaid')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.renewals')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colExpiry')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colStatus')}</th>
                <th className="px-4 py-3 font-medium">{t('common.actions')}</th>
              </tr>
            </thead>
            <tbody>
              {schools.map((school) => {
                const sub = school.subscription;
                const busy = busyId === school.id;
                return (
                  <tr key={school.id} className="border-b border-slate-100 text-slate-700 align-top">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-slate-900">{school.name}</p>
                      <p className="text-xs text-slate-500">{school.subdomain}</p>
                      {!school.is_active ? (
                        <span className="mt-1 inline-block text-[10px] font-semibold uppercase tracking-wide text-slate-500 bg-slate-100 border border-slate-200 px-1.5 py-0.5 rounded">
                          {t('common.inactive')}
                        </span>
                      ) : null}
                    </td>
                    <td className="px-4 py-3">{planLabel(sub?.plan)}</td>
                    <td className="px-4 py-3 font-medium">{formatMoney(sub?.amount_paid)}</td>
                    <td className="px-4 py-3">{sub?.renewal_count ?? 0}</td>
                    <td className="px-4 py-3">{formatDate(sub?.end_date)}</td>
                    <td className="px-4 py-3"><StatusBadge school={school} /></td>
                    <td className="px-4 py-3">
                      {activatingId === school.id ? (
                        <div className="flex flex-col gap-2 min-w-[200px]">
                          <Select
                            value={plan}
                            onChange={(e) => setPlan(e.target.value)}
                            className="bg-white border border-slate-200 text-slate-800 text-xs rounded-lg px-2 py-1.5"
                          >
                            {PLAN_OPTIONS.map((p) => (
                              <option
                                key={`${p.plan}-${p.duration_months}`}
                                value={`${p.plan}-${p.duration_months}`}
                              >
                                {planLabel(p.plan)} — {p.duration_months}m
                              </option>
                            ))}
                          </Select>
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => handleActivate(school.id)}
                              className={`${actionBtn} bg-red-600 text-white border-red-600 hover:bg-red-700`}
                            >
                              {t('superadmin.confirmActivate')}
                            </button>
                            <button
                              type="button"
                              onClick={() => setActivatingId(null)}
                              className={`${actionBtn} bg-white text-slate-600 border-slate-200 hover:bg-slate-50`}
                            >
                              {t('common.cancel')}
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="flex flex-col gap-1.5 min-w-[170px]">
                          <button
                            type="button"
                            onClick={() => openPayments(school)}
                            className={`${actionBtn} bg-slate-900 text-white border-slate-900 hover:bg-slate-800`}
                          >
                            <Eye className="w-3 h-3" />
                            {t('superadmin.viewPayments')}
                          </button>
                          <button
                            type="button"
                            onClick={() => setActivatingId(school.id)}
                            className={`${actionBtn} bg-white text-slate-800 border-slate-200 hover:bg-slate-50`}
                          >
                            <RefreshCw className="w-3 h-3" />
                            {t('superadmin.activateSub')}
                          </button>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => handleRemind(school)}
                            className={`${actionBtn} ${
                              needsReminder(sub)
                                ? 'bg-amber-50 text-amber-900 border-amber-200 hover:bg-amber-100'
                                : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                            }`}
                            title={t('superadmin.remindHint')}
                          >
                            <Bell className="w-3 h-3" />
                            {t('superadmin.remindRenewal')}
                          </button>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => handleToggleActive(school)}
                            className={`${actionBtn} ${
                              school.is_active
                                ? 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                                : 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100'
                            }`}
                          >
                            <Power className="w-3 h-3" />
                            {school.is_active
                              ? t('superadmin.deactivateSchool')
                              : t('superadmin.reactivateSchool')}
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
              {schools.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-500">{t('common.noData')}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {detailSchool ? (
        <div
          className="fixed inset-0 z-[80] flex justify-end bg-slate-950/75 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-labelledby="sa-tx-detail-title"
          onClick={() => setDetailSchool(null)}
        >
          <div
            className="h-full w-full max-w-lg bg-[#0B1120] shadow-2xl border-l border-slate-800 flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3 px-6 py-5 border-b border-slate-800 bg-[#080D18]">
              <div>
                <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-amber-400 mb-1">
                  PAYMENT LEDGER
                </p>
                <h2 id="sa-tx-detail-title" className="text-lg font-extrabold text-slate-100">
                  {t('superadmin.paymentDetails')}
                </h2>
                <p className="text-xs text-slate-400 mt-0.5 font-mono">
                  {detailSchool.name}
                  {detailSchool.subdomain ? ` · ${detailSchool.subdomain}` : ''}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDetailSchool(null)}
                className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 border border-slate-800 transition-colors cursor-pointer"
                aria-label={t('common.close')}
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-6 space-y-3">
              {paymentsLoading ? (
                <p className="text-sm text-slate-400">{t('superadmin.loading')}</p>
              ) : null}
              <SaError message={paymentsError} />
              {!paymentsLoading && payments.length === 0 && !paymentsError ? (
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-8 text-center space-y-2">
                  <p className="text-sm font-semibold text-slate-200">{t('superadmin.noPayments')}</p>
                  <p className="text-xs text-slate-500">
                    Les transactions NotchPay / Mobile Money de cet établissement apparaîtront ici.
                  </p>
                </div>
              ) : null}
              {payments.map((p) => (
                <article
                  key={p.id}
                  className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 space-y-2"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold text-slate-900">
                        {formatMoney(p.amount)}
                        <span className="ml-2 text-xs font-medium text-slate-500">
                          {planLabel(p.plan)} · {p.duration_months}m
                        </span>
                      </p>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {p.purpose_display || t(`superadmin.purpose.${p.purpose}`, { defaultValue: p.purpose })}
                      </p>
                    </div>
                    <span className={`shrink-0 px-2 py-0.5 rounded text-[11px] font-semibold border ${statusTone(p.status)}`}>
                      {p.status_display || t(`superadmin.payStatus.${p.status}`, { defaultValue: p.status })}
                    </span>
                  </div>
                  <dl className="grid grid-cols-1 gap-1 text-xs text-slate-600">
                    <div className="flex justify-between gap-2">
                      <dt>{t('superadmin.colReference')}</dt>
                      <dd className="font-mono text-slate-800 break-all text-right">{p.reference}</dd>
                    </div>
                    {p.notch_transaction ? (
                      <div className="flex justify-between gap-2">
                        <dt>{t('superadmin.colNotchId')}</dt>
                        <dd className="font-mono text-slate-800 break-all text-right">{p.notch_transaction}</dd>
                      </div>
                    ) : null}
                    <div className="flex justify-between gap-2">
                      <dt>{t('superadmin.colCreated')}</dt>
                      <dd>{formatDate(p.created_at)}</dd>
                    </div>
                    {p.processed_at ? (
                      <div className="flex justify-between gap-2">
                        <dt>{t('superadmin.colProcessed')}</dt>
                        <dd>{formatDate(p.processed_at)}</dd>
                      </div>
                    ) : null}
                  </dl>
                </article>
              ))}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default SuperAdminTransactions;
