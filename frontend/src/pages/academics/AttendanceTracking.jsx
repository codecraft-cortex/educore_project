import React, { useEffect, useState } from 'react';
import { ArrowLeft, Download, Save, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { fetchClassesList, fetchStudentsList } from '../../services/classesService';
import {
  downloadAttendanceExport,
  fetchAttendanceDetail,
  fetchAttendanceSessions,
  saveBulkAttendance,
} from '../../services/academicService';
import {
  addOfflineAction,
  getClassesOffline,
  getClassRosterOffline,
} from '../../services/db';
import { downloadBlob, formatDate, readApiError, toLocalDateString } from '../../utils/format';
import posthog, { isPostHogConfigured } from '../../posthog';

const AttendanceTracking = () => {
  const { t } = useTranslation();

  const STATUS_OPTIONS = [
    { value: 'present', label: t('academics.attendancePresent'), className: 'bg-green-100 text-green-800 border-green-200' },
    { value: 'absent', label: t('academics.attendanceAbsent'), className: 'bg-red-100 text-red-800 border-red-200' },
    { value: 'late', label: t('academics.attendanceLate'), className: 'bg-yellow-100 text-yellow-800 border-yellow-200' },
    { value: 'excused', label: t('academics.attendanceExcused'), className: 'bg-blue-100 text-blue-800 border-blue-200' },
  ];

  const [classes, setClasses] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [date, setDate] = useState(() => toLocalDateString());
  const [rows, setRows] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportFrom, setExportFrom] = useState(() => {
    const d = new Date();
    return toLocalDateString(new Date(d.getFullYear(), d.getMonth(), 1));
  });
  const [exportTo, setExportTo] = useState(() => toLocalDateString());
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        if (!navigator.onLine) {
          const cached = await getClassesOffline();
          if (cancelled) return;
          setClasses(cached);
          if (cached[0]) setClasseId(String(cached[0].id));
          return;
        }
        const data = await fetchClassesList({ active: true });
        if (cancelled) return;
        const list = Array.isArray(data) ? data : data.results || [];
        setClasses(list);
        if (list[0]) setClasseId(String(list[0].id));
      } catch {
        try {
          const cached = await getClassesOffline();
          if (cancelled) return;
          setClasses(cached);
          if (cached[0]) setClasseId(String(cached[0].id));
        } catch {
          if (!cancelled) setError(t('errors.loadClasses'));
        }
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  const loadSessions = async () => {
    if (!navigator.onLine) {
      setSessions([]);
      return;
    }
    try {
      const data = await fetchAttendanceSessions({
        page_size: 20,
        ...(classeId ? { classe: classeId } : {}),
      });
      setSessions(Array.isArray(data) ? data : data.results || []);
    } catch {
      setSessions([]);
    }
  };

  useEffect(() => {
    loadSessions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId]);

  const loadGrid = async () => {
    if (!classeId || !date) return;
    setLoading(true);
    setError('');
    setMessage('');
    try {
      if (!navigator.onLine) {
        const roster = await getClassRosterOffline(classeId);
        if (roster.length === 0) {
          setError(t('academics.offlineRosterEmpty'));
          setRows([]);
        } else {
          setRows(roster);
        }
        return;
      }

      const detail = await fetchAttendanceDetail({ classe: classeId, date });
      const byStudent = new Map();
      (detail.attendances || []).forEach((a) => {
        byStudent.set(a.student, a.status);
      });

      let students = [];
      if ((detail.attendances || []).length || (detail.not_pointed || []).length) {
        const pointed = (detail.attendances || []).map((a) => ({
          id: a.student,
          name: a.student_nom,
          matricule: a.student_matricule,
          status: a.status,
        }));
        const notPointed = (detail.not_pointed || []).map((s) => ({
          id: s.id,
          name: s.nom_complet,
          matricule: s.matricule,
          status: 'present',
        }));
        students = [...pointed, ...notPointed];
      } else {
        const data = await fetchStudentsList({ classe: classeId, page_size: 200, active: true });
        students = (data.results || []).map((s) => ({
          id: s.id,
          name: s.nom_complet,
          matricule: s.matricule,
          status: byStudent.get(s.id) || 'present',
        }));
      }
      setRows(students);
    } catch (err) {
      try {
        const roster = await getClassRosterOffline(classeId);
        if (roster.length) {
          setRows(roster);
          setError('');
        } else {
          setError(err.response?.data?.error || t('academics.loadAttendanceFailed'));
          setRows([]);
        }
      } catch {
        setError(err.response?.data?.error || t('academics.loadAttendanceFailed'));
        setRows([]);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (classeId && date) loadGrid();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId, date]);

  const handleStatusChange = (id, status) => {
    setRows((prev) => prev.map((r) => (r.id === id ? { ...r, status } : r)));
  };

  const markAll = (status) => {
    setRows((prev) => prev.map((r) => ({ ...r, status })));
  };

  const handleSave = async () => {
    if (!classeId || rows.length === 0) return;
    setSaving(true);
    setError('');
    setMessage('');
    const payload = {
      classe_id: Number(classeId),
      date,
      attendances: rows.map((r) => ({
        student_id: r.id,
        status: r.status,
        offline_uuid: crypto.randomUUID(),
      })),
    };
    try {
      if (!navigator.onLine) {
        await addOfflineAction('BULK_ATTENDANCE', payload);
        if (isPostHogConfigured) posthog.capture('attendance_saved', {
          save_mode: 'queued_offline',
          student_count: rows.length,
        });
        setMessage(t('academics.attendanceQueued'));
      } else {
        const result = await saveBulkAttendance(payload);
        if (isPostHogConfigured) posthog.capture('attendance_saved', {
          save_mode: 'online',
          student_count: rows.length,
          saved_count: result.saved,
        });
        setMessage(result.message || t('academics.attendanceSaved', { count: result.saved }));
        await loadGrid();
        await loadSessions();
      }
    } catch (err) {
      if (!navigator.onLine) {
        try {
          await addOfflineAction('BULK_ATTENDANCE', payload);
          if (isPostHogConfigured) posthog.capture('attendance_saved', {
            save_mode: 'queued_after_network_failure',
            student_count: rows.length,
          });
          setMessage(t('academics.attendanceQueued'));
        } catch {
          setError(err.response?.data?.error || t('academics.saveAttendanceFailed'));
        }
      } else {
        setError(err.response?.data?.error || t('academics.saveAttendanceFailed'));
      }
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async () => {
    if (!navigator.onLine) {
      setError(t('academics.exportNeedsOnline'));
      return;
    }
    setExporting(true);
    setError('');
    setMessage('');
    try {
      // Inclure la date d'appel courante si hors de la plage export
      let from = exportFrom;
      let to = exportTo;
      if (date && (!from || date < from)) from = date;
      if (date && (!to || date > to)) to = date;
      const blob = await downloadAttendanceExport({
        ...(classeId ? { classe: classeId } : {}),
        date_from: from,
        date_to: to,
      });
      if (blob instanceof Blob && blob.type && blob.type.includes('application/json')) {
        const msg = await readApiError({ response: { data: blob } }, t('academics.exportFailed'));
        throw new Error(msg);
      }
      downloadBlob(blob, `presences_${from}_${to}.xlsx`);
      setMessage(t('academics.exportDone'));
    } catch (err) {
      setError(await readApiError(err, t('academics.exportFailed')));
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center space-x-4">
          <Link to="/academics" className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 text-gray-500">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">{t('academics.attendancePageTitle')}</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleSave}
            disabled={saving || rows.length === 0}
            className="bg-primary text-white px-5 py-2.5 rounded-lg font-medium hover:bg-primary-hover shadow-sm text-sm flex items-center disabled:opacity-60"
          >
            {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
            {t('academics.saveAttendance')}
          </button>
        </div>
      </div>

      {(error || message) && (
        <div className={`rounded-lg px-4 py-3 text-sm ${error ? 'bg-red-50 text-red-700 border border-red-200' : 'bg-green-50 text-green-700 border border-green-200'}`}>
          {error || message}
        </div>
      )}

      <div className="glass-light p-4 rounded-xl flex flex-wrap gap-4 items-end">
        <div className="flex-1 min-w-[200px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.class')}</label>
          <select
            value={classeId}
            onChange={(e) => setClasseId(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
          >
            {classes.map((c) => (
              <option key={c.id} value={c.id}>{c.nom}</option>
            ))}
          </select>
        </div>
        <div className="flex-1 min-w-[200px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.date')}</label>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
          />
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={() => markAll('present')} className="px-3 py-2 text-sm rounded-lg border bg-white">{t('academics.allPresent')}</button>
          <button type="button" onClick={() => markAll('absent')} className="px-3 py-2 text-sm rounded-lg border bg-white">{t('academics.allAbsent')}</button>
        </div>
      </div>

      <div className="glass-light rounded-xl overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-gray-500 flex items-center justify-center">
            <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('common.loading')}
          </div>
        ) : (
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.student')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('academics.colStatus')}</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {rows.map((row) => (
                <tr key={row.id}>
                  <td className="px-6 py-4 text-sm font-medium text-gray-900">
                    {row.name}
                    <span className="block text-xs text-gray-400">{row.matricule}</span>
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex flex-wrap gap-2">
                      {STATUS_OPTIONS.map((opt) => (
                        <button
                          key={opt.value}
                          type="button"
                          onClick={() => handleStatusChange(row.id, opt.value)}
                          className={`px-3 py-1 rounded-full text-xs font-semibold border ${
                            row.status === opt.value ? opt.className : 'bg-white text-gray-500 border-gray-200'
                          }`}
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={2} className="px-6 py-10 text-center text-sm text-gray-400">
                    {t('academics.noStudentsInClass')}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>

      <div className="glass-light p-4 rounded-xl flex flex-wrap gap-3 items-end">
        <div>
          <label className="block text-xs font-medium text-gray-600 mb-1">{t('academics.exportFrom')}</label>
          <input
            type="date"
            value={exportFrom}
            onChange={(e) => setExportFrom(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-600 mb-1">{t('academics.exportTo')}</label>
          <input
            type="date"
            value={exportTo}
            onChange={(e) => setExportTo(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          />
        </div>
        <button
          type="button"
          onClick={handleExport}
          disabled={exporting || !exportFrom}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-gray-300 bg-white text-sm font-medium disabled:opacity-60"
        >
          {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
          {t('academics.exportExcel')}
        </button>
        <p className="text-xs text-gray-500 w-full sm:w-auto sm:ml-auto">
          {t('academics.exportHint')}
        </p>
      </div>

      <div className="glass-light rounded-xl overflow-hidden">
        <div className="p-4 border-b border-gray-100 font-bold text-gray-900">
          {t('academics.attendanceHistory')}
        </div>
        <ul className="divide-y divide-gray-100 bg-white/60">
          {sessions.slice(0, 15).map((s) => (
            <li key={s.id} className="px-4 py-3 text-sm flex flex-wrap justify-between gap-2">
              <div>
                <p className="font-medium text-gray-900">
                  {s.classe_nom || t('common.class')} · {formatDate(s.date)}
                </p>
                <p className="text-gray-500">
                  {s.recorded_by_nom || '—'}
                  {s.is_complete ? ` · ${t('academics.sessionComplete')}` : ` · ${t('academics.sessionPartial')}`}
                </p>
              </div>
              <span className="text-xs font-semibold text-slate-600 tabular-nums">
                {s.taux_presence != null
                  ? t('academics.presenceRate', { rate: Math.round(Number(s.taux_presence)) })
                  : '—'}
              </span>
            </li>
          ))}
          {sessions.length === 0 && (
            <li className="px-4 py-8 text-center text-sm text-gray-400">
              {t('academics.noAttendanceSessions')}
            </li>
          )}
        </ul>
      </div>
    </div>
  );
};

export default AttendanceTracking;
