import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Plus, RefreshCw, Ticket } from 'lucide-react';
import {
  createSuperAdminTicket,
  fetchSuperAdminTickets,
  updateSuperAdminTicket,
} from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import { SaError, SaLoading, SaMsg, SaPageHeader } from './saShared';

const STATUS_FILTERS = ['all', 'open', 'closed'];

const SuperAdminTickets = () => {
  const { t } = useTranslation();
  const [tickets, setTickets] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [msg, setMsg] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ subject: '', message: '', school: '' });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = filter === 'all' ? {} : { status: filter };
      const data = await fetchSuperAdminTickets(params);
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

  const handleCreate = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setMsg('');
    try {
      const payload = {
        subject: form.subject.trim(),
        message: form.message.trim(),
      };
      if (form.school) payload.school = Number(form.school);
      const created = await createSuperAdminTicket(payload);
      setTickets((prev) => [created, ...prev]);
      setForm({ subject: '', message: '', school: '' });
      setShowForm(false);
      setMsg(t('superadmin.ticketCreated'));
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const toggleStatus = async (ticket) => {
    const next = ticket.status === 'open' ? 'closed' : 'open';
    setBusy(true);
    setError('');
    try {
      const updated = await updateSuperAdminTicket(ticket.id, { status: next });
      setTickets((prev) => prev.map((tk) => (tk.id === ticket.id ? updated : tk)));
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
        title={t('nav.saTickets')}
        subtitle={t('superadmin.ticketsLede')}
        actions={(
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={load}
              disabled={loading || busy}
              className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium border border-slate-200 text-slate-700 hover:bg-slate-50"
            >
              <RefreshCw size={16} aria-hidden="true" />
              {t('common.refresh')}
            </button>
            <button
              type="button"
              onClick={() => setShowForm((v) => !v)}
              className="flex items-center gap-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium shadow-md shadow-primary/25"
            >
              <Plus size={16} aria-hidden="true" />
              {t('superadmin.ticketNew')}
            </button>
          </div>
        )}
      />

      <p className="text-sm text-slate-600 bg-slate-50 border border-slate-200 rounded-xl px-4 py-3">
        {t('superadmin.ticketsHelp')}
      </p>

      <SaError message={error} />
      <SaMsg message={msg} />

      <div className="flex flex-wrap gap-2">
        {STATUS_FILTERS.map((id) => (
          <button
            key={id}
            type="button"
            onClick={() => setFilter(id)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium ${
              filter === id
                ? 'bg-primary text-white'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {t(`superadmin.ticketFilter_${id}`)}
          </button>
        ))}
      </div>

      {showForm ? (
        <form onSubmit={handleCreate} className="glass-panel p-5 space-y-4">
          <h2 className="text-slate-900 font-bold">{t('superadmin.ticketNew')}</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input
              required
              placeholder={t('superadmin.ticketSubject')}
              value={form.subject}
              onChange={(e) => setForm((f) => ({ ...f, subject: e.target.value }))}
              className="px-3 py-2 border border-slate-200 rounded-lg text-sm"
            />
            <input
              type="number"
              min="1"
              placeholder={t('superadmin.ticketSchoolId')}
              value={form.school}
              onChange={(e) => setForm((f) => ({ ...f, school: e.target.value }))}
              className="px-3 py-2 border border-slate-200 rounded-lg text-sm"
            />
          </div>
          <textarea
            required
            rows={4}
            placeholder={t('superadmin.ticketMessage')}
            value={form.message}
            onChange={(e) => setForm((f) => ({ ...f, message: e.target.value }))}
            className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
          />
          <div className="flex gap-2 justify-end">
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="px-4 py-2 rounded-lg text-sm border border-slate-200 text-slate-600"
            >
              {t('common.cancel')}
            </button>
            <button
              type="submit"
              disabled={busy}
              className="px-4 py-2 rounded-lg text-sm font-medium bg-primary text-white"
            >
              {busy ? t('common.loading') : t('common.save')}
            </button>
          </div>
        </form>
      ) : null}

      {tickets.length === 0 ? (
        <div className="glass-panel p-10 text-center">
          <Ticket className="w-10 h-10 text-slate-500 mx-auto mb-4" aria-hidden="true" />
          <p className="text-slate-600 font-medium">{t('superadmin.ticketsEmpty')}</p>
        </div>
      ) : (
        <div className="glass-panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-left text-slate-500">
                  <th className="px-4 py-3 font-medium">{t('superadmin.ticketSubject')}</th>
                  <th className="px-4 py-3 font-medium">{t('common.school')}</th>
                  <th className="px-4 py-3 font-medium">{t('common.status')}</th>
                  <th className="px-4 py-3 font-medium">{t('common.date')}</th>
                  <th className="px-4 py-3 font-medium">{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody>
                {tickets.map((ticket) => (
                  <tr key={ticket.id} className="border-b border-slate-50 hover:bg-slate-50/60">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{ticket.subject}</p>
                      <p className="text-slate-500 text-xs mt-1 line-clamp-2">{ticket.message}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {ticket.school_name || '—'}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium ${
                          ticket.status === 'open'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : 'bg-slate-100 text-slate-600 border border-slate-200'
                        }`}
                      >
                        {ticket.status === 'open'
                          ? t('superadmin.ticketOpen')
                          : t('superadmin.ticketClosed')}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                      {formatDate(ticket.created_at)}
                    </td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => toggleStatus(ticket)}
                        className="text-primary text-sm font-medium hover:underline"
                      >
                        {ticket.status === 'open'
                          ? t('superadmin.ticketClose')
                          : t('superadmin.ticketReopen')}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default SuperAdminTickets;
