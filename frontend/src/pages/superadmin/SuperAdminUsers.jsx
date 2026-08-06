import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { fetchSuperAdminUsers } from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import { SaError, SaLoading, SaPageHeader } from './saShared';

const roleChip = (role) => {
  const map = {
    admin: 'bg-red-50 text-red-800 border-red-200',
    accountant: 'bg-amber-50 text-amber-900 border-amber-200',
    teacher: 'bg-sky-50 text-sky-800 border-sky-200',
    surveillant: 'bg-violet-50 text-violet-800 border-violet-200',
    readonly: 'bg-slate-100 text-slate-700 border-slate-200',
  };
  return map[role] || 'bg-slate-100 text-slate-700 border-slate-200';
};

const SuperAdminUsers = () => {
  const { t } = useTranslation();
  const [users, setUsers] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async (term = search) => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchSuperAdminUsers({
        page_size: 50,
        search: term || undefined,
      });
      setUsers(data.results || []);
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

  const roleLabel = (role) => {
    if (!role) return '—';
    const key = `roles.${role}`;
    const translated = t(key);
    return translated === key ? role : translated;
  };

  if (loading && users.length === 0) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saUsers')}
        subtitle={t('superadmin.usersLede')}
      />
      <SaError message={error} />

      <div className="glass-panel overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex flex-col sm:flex-row justify-between gap-3">
          <p className="text-slate-600 text-sm self-center">{total} {t('superadmin.accounts')}</p>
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
              placeholder={t('superadmin.searchUser')}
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
                <th className="px-4 py-3 font-medium">{t('common.user')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colPlatformRole')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.colSchoolRoles')}</th>
                <th className="px-4 py-3 font-medium">{t('common.date')}</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-slate-100 text-slate-700 align-top">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-slate-900">
                      {u.first_name || u.last_name
                        ? `${u.first_name} ${u.last_name}`.trim()
                        : u.username}
                    </p>
                    <p className="text-xs text-slate-500">@{u.username} · {u.email || '—'}</p>
                    {!u.is_active ? (
                      <span className="mt-1 inline-block text-[10px] font-semibold uppercase tracking-wide text-slate-500 bg-slate-100 border border-slate-200 px-1.5 py-0.5 rounded">
                        {t('common.inactive')}
                      </span>
                    ) : null}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      <span className="inline-flex px-2 py-0.5 rounded-md text-xs font-medium border bg-slate-100 text-slate-800 border-slate-200">
                        {roleLabel(u.role)}
                      </span>
                      {u.is_platform_admin ? (
                        <span className="inline-flex px-2 py-0.5 rounded-md text-xs font-semibold border bg-amber-50 text-amber-900 border-amber-200">
                          {t('nav.saBadge')}
                        </span>
                      ) : null}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    {(u.memberships || []).length === 0 ? (
                      <span className="text-slate-500">—</span>
                    ) : (
                      <ul className="space-y-2">
                        {u.memberships.map((m) => (
                          <li
                            key={`${m.school_id}-${m.role}`}
                            className="flex flex-wrap items-center gap-2"
                          >
                            <span className="font-medium text-slate-800">{m.school_name}</span>
                            <span className={`inline-flex px-2 py-0.5 rounded-md text-xs font-medium border ${roleChip(m.role)}`}>
                              {roleLabel(m.role)}
                            </span>
                            {m.is_active === false ? (
                              <span className="text-[10px] uppercase tracking-wide text-slate-500">
                                {t('common.inactive')}
                              </span>
                            ) : null}
                          </li>
                        ))}
                      </ul>
                    )}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">{formatDate(u.date_joined)}</td>
                </tr>
              ))}
              {users.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-10 text-center text-slate-500">{t('common.noData')}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminUsers;
