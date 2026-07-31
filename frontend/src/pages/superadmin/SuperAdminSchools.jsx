import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  activateSchoolSubscription,
  fetchSuperAdminSchools,
} from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import {
  PLAN_OPTIONS, SaError, SaLoading, SaMsg, SaPageHeader, StatusBadge, usePlanLabel,
} from './saShared';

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
  const [plan, setPlan] = useState('monthly_classic');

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
    const opt = PLAN_OPTIONS.find((p) => p.plan === plan) || PLAN_OPTIONS[0];
    setMsg('');
    setError('');
    try {
      const result = await activateSchoolSubscription(schoolId, {
        plan: opt.plan,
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

  if (loading && schools.length === 0) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saSchools')}
        subtitle={t('superadmin.schoolsTitle')}
      />
      <SaError message={error} />
      <SaMsg message={msg} />

      <div className="glass-panel overflow-hidden">
        <div className="p-4 border-b border-white/10 flex flex-col sm:flex-row justify-between gap-3">
          <p className="text-slate-300 text-sm self-center">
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
              className="bg-white/5 border border-white/10 text-gray-200 text-sm rounded-lg px-3 py-2"
            />
            <button type="submit" className="px-3 py-2 rounded-lg bg-white/10 text-sm text-white">
              {t('common.searchAction')}
            </button>
          </form>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-slate-400 border-b border-white/5">
                <th className="px-4 py-3 font-medium">{t('superadmin.colSchool')}</th>
                <th className="px-4 py-3 font-medium">{t('settings.city')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colPlan')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colStatus')}</th>
                <th className="px-4 py-3 font-medium">{t('common.date')}</th>
                <th className="px-4 py-3 font-medium">{t('common.actions')}</th>
              </tr>
            </thead>
            <tbody>
              {schools.map((school) => (
                <tr key={school.id} className="border-b border-white/5 text-slate-200">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-white">{school.name}</p>
                    <p className="text-xs text-slate-500">{school.subdomain}</p>
                  </td>
                  <td className="px-4 py-3">{school.city || '—'}</td>
                  <td className="px-4 py-3">{planLabel(school.subscription?.plan)}</td>
                  <td className="px-4 py-3"><StatusBadge school={school} /></td>
                  <td className="px-4 py-3">{formatDate(school.created_at)}</td>
                  <td className="px-4 py-3">
                    {activatingId === school.id ? (
                      <div className="flex flex-col gap-2 min-w-[180px]">
                        <select
                          value={plan}
                          onChange={(e) => setPlan(e.target.value)}
                          className="bg-white/5 border border-white/10 text-gray-200 text-xs rounded-lg px-2 py-1.5"
                        >
                          {PLAN_OPTIONS.map((p) => (
                            <option key={p.plan} value={p.plan}>{planLabel(p.plan)}</option>
                          ))}
                        </select>
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => handleActivate(school.id)}
                            className="px-2 py-1 rounded bg-primary text-white text-xs"
                          >
                            {t('superadmin.confirmActivate')}
                          </button>
                          <button
                            type="button"
                            onClick={() => setActivatingId(null)}
                            className="px-2 py-1 rounded bg-white/10 text-slate-300 text-xs"
                          >
                            {t('common.cancel')}
                          </button>
                        </div>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setActivatingId(school.id)}
                        className="px-2 py-1 rounded bg-white/10 text-xs text-white hover:bg-white/15"
                      >
                        {t('superadmin.activateSub')}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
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
