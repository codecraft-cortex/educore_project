import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { fetchSuperAdminUsers } from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import { SaError, SaLoading, SaPageHeader } from './saShared';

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

  if (loading && users.length === 0) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saUsers')}
        subtitle={t('superadmin.usersLede')}
      />
      <SaError message={error} />

      <div className="glass-panel overflow-hidden">
        <div className="p-4 border-b border-white/10 flex flex-col sm:flex-row justify-between gap-3">
          <p className="text-slate-300 text-sm self-center">{total} {t('superadmin.accounts')}</p>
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
                <th className="px-4 py-3 font-medium">{t('common.user')}</th>
                <th className="px-4 py-3 font-medium">{t('common.role')}</th>
                <th className="px-4 py-3 font-medium">{t('nav.saSchools')}</th>
                <th className="px-4 py-3 font-medium">{t('common.date')}</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-white/5 text-slate-200">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-white">
                      {u.first_name || u.last_name
                        ? `${u.first_name} ${u.last_name}`.trim()
                        : u.username}
                    </p>
                    <p className="text-xs text-slate-500">@{u.username} · {u.email || '—'}</p>
                  </td>
                  <td className="px-4 py-3">
                    <span className="text-slate-200">{u.role}</span>
                    {u.is_platform_admin ? (
                      <span className="ml-2 text-xs text-amber-300">{t('nav.saBadge')}</span>
                    ) : null}
                  </td>
                  <td className="px-4 py-3">
                    {(u.memberships || []).length === 0 ? (
                      <span className="text-slate-500">—</span>
                    ) : (
                      <ul className="space-y-1">
                        {u.memberships.map((m) => (
                          <li key={`${m.school_id}-${m.role}`} className="text-xs text-slate-300">
                            {m.school_name} <span className="text-slate-500">({m.role})</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </td>
                  <td className="px-4 py-3">{formatDate(u.date_joined)}</td>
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
