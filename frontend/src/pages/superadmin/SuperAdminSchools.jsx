import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Bell, Power, RefreshCw } from 'lucide-react';
import {
  activateSchoolSubscription,
  fetchSuperAdminSchools,
  remindSchoolRenewal,
  sendDueRenewalReminders,
  updateSuperAdminSchool,
} from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import {
  PLAN_OPTIONS, SaError, SaLoading, SaMsg, SaPageHeader, StatusBadge, usePlanLabel,
} from './saShared';

const actionBtn =
  'inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs font-semibold border transition-all disabled:opacity-50 shadow-2xs';

const SuperAdminSchools = () => {
  const { t } = useTranslation();
  const planLabel = usePlanLabel();
  const [schools, setSchools] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [msg, setMsg] = useState('');
  const [search, setSearch] = useState('');
  const [activatingId, setActivatingId] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [batchBusy, setBatchBusy] = useState(false);
  const [plan, setPlan] = useState('classic-1');

  const load = async (term = search) => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchSuperAdminSchools({
        page_size: 50,
        search: term || undefined,
      });
      setSchools(data.results || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadSuperadmin'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load('');
  }, []);

  const handleActivate = async (schoolId) => {
    const opt =
      PLAN_OPTIONS.find(
        (p) => `${p.plan}-${p.duration_months}` === plan,
      ) || PLAN_OPTIONS[0];
    setMsg('');
    setError('');
    try {
      const result = await activateSchoolSubscription(schoolId, {
        plan: opt.plan,
        duration_months: opt.duration_months,
        duration_days: opt.duration_days,
        notes: 'Activation manuelle console SA',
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

  const handleBatchReminders = async () => {
    setBatchBusy(true);
    setMsg('');
    setError('');
    try {
      const result = await sendDueRenewalReminders();
      setMsg(
        t('superadmin.batchRemindResult', {
          count: result.count_sent ?? 0,
        }),
      );
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setBatchBusy(false);
    }
  };

  const expiryLabel = (sub) => {
    if (!sub?.end_date) return '—';
    const days = sub.days_remaining;
    const date = formatDate(sub.end_date);
    if (sub.is_expired) return `${date} · ${t('superadmin.statusExpired')}`;
    if (typeof days === 'number') {
      return `${date} · ${t('common.daysRemaining', { count: days })}`;
    }
    return date;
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
        title={t('nav.saSchools')}
        subtitle={t('superadmin.schoolsTitle')}
        actions={(
          <button
            type="button"
            disabled={batchBusy}
            onClick={handleBatchReminders}
            className={`${actionBtn} bg-amber-50 text-amber-900 border-amber-200 hover:bg-amber-100`}
          >
            <Bell className="w-3.5 h-3.5" />
            {batchBusy ? t('superadmin.loading') : t('superadmin.sendDueReminders')}
          </button>
        )}
      />
      <SaError message={error} />
      <SaMsg message={msg} />

      <div className="glass-panel overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex flex-col sm:flex-row justify-between gap-3">
          <p className="text-slate-600 text-sm self-center">
            {total} {t('common.school', { count: total }).toLowerCase()}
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
                <th className="px-4 py-3 font-medium">{t('settings.city')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colEducationSystem')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colPlan')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colStatus')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colExpiry')}</th>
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
                    <td className="px-4 py-3">{school.city || '—'}</td>
                    <td className="px-4 py-3">
                      {school.education_system_display
                        || school.education_system
                        || '—'}
                    </td>
                    <td className="px-4 py-3">{planLabel(sub?.plan)}</td>
                    <td className="px-4 py-3"><StatusBadge school={school} /></td>
                    <td className="px-4 py-3">
                      <p className={needsReminder(sub) ? 'text-amber-800 font-medium' : ''}>
                        {expiryLabel(sub)}
                      </p>
                      {sub?.last_renewal_reminder_at ? (
                        <p className="text-[11px] text-slate-500 mt-0.5">
                          {t('superadmin.lastReminder', {
                            date: formatDate(sub.last_renewal_reminder_at),
                          })}
                        </p>
                      ) : null}
                    </td>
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
                        <div className="flex flex-col gap-1.5 min-w-[160px]">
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
                  <td colSpan={6} className="px-4 py-10 text-center text-slate-500">{t('common.noData')}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminSchools;
