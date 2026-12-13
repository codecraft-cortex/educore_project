import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { KeyRound, RefreshCw } from 'lucide-react';
import {
  fetchPasswordResetTickets,
  updatePasswordResetTicket,
} from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import { SaError, SaLoading, SaMsg, SaPageHeader } from './saShared';

const STATUS_FILTERS = ['all', 'pending', 'resolved', 'rejected'];

const SuperAdminPasswordResets = () => {
  const { t } = useTranslation();
  const [tickets, setTickets] = useState([]);
  const [filter, setFilter] = useState('pending');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [msg, setMsg] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = filter === 'all' ? {} : { status: filter };
      const data = await fetchPasswordResetTickets(params);
      setTickets(data || []);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadSuperadmin'));
    } finally {
      setLoading(false);
    }
  }, [filter, t]);

  useEffect(() => {
    load();
  }, [load]);

  const setStatus = async (ticket, status, notifyUser = false) => {
    setBusy(true);
    setError('');
    setMsg('');
    try {
      const updated = await updatePasswordResetTicket(ticket.id, {
        status,
        notify_user: notifyUser,
      });
      setTickets((prev) => prev.map((tk) => (tk.id === ticket.id ? updated : tk)));
      setMsg(t('superadmin.passwordResetUpdated'));
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && tickets.length === 0) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saPasswordResets')}
        subtitle={t('superadmin.passwordResetsLede')}
        actions={(
          <button
            type="button"
            onClick={load}
            disabled={loading || busy}
            className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium border border-slate-200 text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw size={16} aria-hidden="true" />
            {t('common.refresh')}
          </button>
        )}
      />

      <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
        {t('superadmin.passwordResetsAdminHint')}
      </div>

      {error ? <SaError message={error} /> : null}
      {msg ? <SaMsg message={msg} /> : null}

      <div className="flex flex-wrap gap-2">
        {STATUS_FILTERS.map((key) => (
          <button
            key={key}
            type="button"
            onClick={() => setFilter(key)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium border ${
              filter === key
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {t(`superadmin.passwordResetFilter.${key}`)}
          </button>
        ))}
      </div>

      <ul className="glass-card divide-y divide-slate-100 overflow-hidden">
        {tickets.length === 0 ? (
          <li className="px-4 py-10 text-center text-sm text-slate-400">
            {t('superadmin.passwordResetsEmpty')}
          </li>
        ) : (
          tickets.map((ticket) => (
            <li key={ticket.id} className="px-4 py-4 space-y-2">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3 min-w-0">
                  <div className="w-9 h-9 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center shrink-0">
                    <KeyRound size={18} aria-hidden="true" />
                  </div>
                  <div className="min-w-0">
                    <p className="font-semibold text-slate-800 break-words">
                      {ticket.identifier}
                      {ticket.user_username ? (
                        <span className="ml-2 text-sm font-normal text-slate-500">
                          → {ticket.user_username}
                        </span>
                      ) : (
                        <span className="ml-2 text-sm font-normal text-amber-700">
                          ({t('superadmin.passwordResetNoUser')})
                        </span>
                      )}
                    </p>
                    <p className="text-xs text-slate-500">
                      {ticket.email || '—'} · {formatDate(ticket.created_at)} · {ticket.status}
                    </p>
                  </div>
                </div>
                {ticket.status === 'pending' ? (
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => setStatus(ticket, 'resolved', true)}
                      className="px-3 py-1.5 rounded-lg text-xs font-medium bg-emerald-600 text-white hover:bg-emerald-700"
                    >
                      {t('superadmin.passwordResetMarkResolved')}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => setStatus(ticket, 'rejected')}
                      className="px-3 py-1.5 rounded-lg text-xs font-medium border border-slate-200 text-slate-600 hover:bg-slate-50"
                    >
                      {t('superadmin.passwordResetReject')}
                    </button>
                  </div>
                ) : null}
              </div>
              <p className="text-sm text-slate-700 whitespace-pre-wrap pl-12">
                {ticket.reason}
              </p>
            </li>
          ))
        )}
      </ul>
    </div>
  );
};

export default SuperAdminPasswordResets;
