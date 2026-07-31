import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, Calendar, Loader2 } from 'lucide-react';
import { fetchExamConflicts, fetchExamSessions } from '../../services/examsService';
import { dateLocaleFromI18n, formatDate } from '../../utils/format';

const sessionStatus = (session, t) => {
  if (session.is_closed) return { label: t('exams.statusClosed'), className: 'bg-gray-100 text-gray-700' };
  if (!session.is_active) return { label: t('exams.statusInactive'), className: 'bg-amber-100 text-amber-800' };
  const now = new Date();
  const start = new Date(session.date_debut);
  const end = new Date(session.date_fin);
  if (now < start) return { label: t('exams.statusUpcoming'), className: 'bg-blue-100 text-blue-800' };
  if (now > end) return { label: t('exams.statusFinished'), className: 'bg-gray-100 text-gray-700' };
  return { label: t('exams.statusOngoing'), className: 'bg-green-100 text-green-800' };
};

const ExamsDashboard = () => {
  const { t, i18n } = useTranslation();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const [sessions, setSessions] = useState([]);
  const [conflicts, setConflicts] = useState(null);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const sess = await fetchExamSessions();
        setSessions(Array.isArray(sess) ? sess : sess.results || []);
        try {
          setConflicts(await fetchExamConflicts());
        } catch {
          setConflicts(null); // teachers may get 403
        }
      } catch {
        setError(t('errors.loadExams'));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [t]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return sessions;
    return sessions.filter((s) => s.nom?.toLowerCase().includes(q) || s.type_display?.toLowerCase().includes(q));
  }, [sessions, search]);

  const conflictItems = useMemo(() => {
    if (!conflicts?.conflicts) return [];
    const items = [];
    (conflicts.conflicts.examens || []).forEach((row) => {
      (row.conflicts || []).forEach((c) => {
        items.push({
          key: `ex-${row.epreuve}-${c.epreuve_id || c.message}`,
          title: row.epreuve || t('exams.defaultExam'),
          message: c.message || c.type,
        });
      });
    });
    (conflicts.conflicts.emploi_du_temps || []).forEach((row) => {
      (row.conflicts || []).forEach((c) => {
        items.push({
          key: `edt-${row.creneau}-${c.message}`,
          title: row.creneau || t('exams.defaultTimetable'),
          message: c.message || c.type,
        });
      });
    });
    return items.slice(0, 10);
  }, [conflicts, t]);

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('exams.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('exams.title')}</h1>
          <p className="text-sm text-gray-500 mt-1">{t('exams.lede')}</p>
        </div>
        <Link
          to="/exams/timetable"
          className="inline-flex items-center px-4 py-2 rounded-lg border border-slate-200 bg-white text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 hover:border-slate-300 transition-colors"
        >
          <Calendar className="w-4 h-4 mr-2 text-slate-500" /> {t('exams.timetableLink')}
        </Link>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
        {t('exams.readOnlyNote')}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-light rounded-xl overflow-hidden">
          <div className="p-4 border-b border-slate-200/70 flex justify-between items-center gap-3">
            <h2 className="font-bold text-gray-900">{t('exams.sessions')}</h2>
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t('exams.searchPlaceholder')}
              className="px-3 py-2 border border-slate-200 rounded-lg text-sm w-48 bg-white text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15"
            />
          </div>
          <ul className="divide-y divide-slate-100">
            {filtered.map((session) => {
              const st = sessionStatus(session, t);
              return (
                <li key={session.id} className="p-4 flex justify-between gap-4">
                  <div>
                    <p className="font-semibold text-gray-900">{session.nom}</p>
                    <p className="text-sm text-gray-500">
                      {session.type_display} · {formatDate(session.date_debut, dateLocale)} → {formatDate(session.date_fin, dateLocale)}
                    </p>
                    <p className="text-xs text-gray-400 mt-1">
                      {t('common.examsCount', { count: session.nb_epreuves || 0 })}
                    </p>
                  </div>
                  <span className={`h-fit px-2 py-1 rounded-full text-xs font-semibold ${st.className}`}>{st.label}</span>
                </li>
              );
            })}
            {filtered.length === 0 && <li className="p-8 text-center text-sm text-gray-400">{t('exams.noSessions')}</li>}
          </ul>
        </div>

        <div className="glass-light rounded-xl p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-bold text-gray-900">{t('exams.conflicts')}</h2>
            <span className="bg-red-100 text-red-800 text-xs font-bold px-2 py-1 rounded-full">
              {conflicts?.total_conflicts ?? conflictItems.length}
            </span>
          </div>
          {conflicts === null ? (
            <p className="text-sm text-gray-400">{t('exams.conflictsAdminOnly')}</p>
          ) : conflictItems.length === 0 ? (
            <p className="text-sm text-gray-400">{t('exams.noConflicts')}</p>
          ) : (
            <ul className="space-y-3">
              {conflictItems.map((c) => (
                <li key={c.key} className="flex gap-2 text-sm">
                  <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                  <div>
                    <p className="font-medium text-gray-800">{c.title}</p>
                    <p className="text-gray-500">{c.message}</p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
};

export default ExamsDashboard;
