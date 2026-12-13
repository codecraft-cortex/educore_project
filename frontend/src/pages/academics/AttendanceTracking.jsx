import Select from '../../components/Select';
import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowLeft,
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Download,
  FileSpreadsheet,
  History,
  Loader2,
  Save,
  Search,
  ShieldAlert,
  Users,
  X,
  XCircle,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { fetchClassesList, fetchStudentsList } from '../../services/classesService';
import {
  downloadAttendanceExport,
  fetchAttendanceDetail,
  fetchAttendanceSessions,
  fetchMatieres,
  saveBulkAttendance,
} from '../../services/academicService';
import {
  addOfflineAction,
  getClassesOffline,
  getClassRosterOffline,
} from '../../services/db';
import { downloadBlob, formatDate, readApiError, toLocalDateString } from '../../utils/format';
import { InlineLoader } from '../../components/Loading';

const AttendanceTracking = () => {
  const { t } = useTranslation();

  const STATUS_CONFIG = {
    present: {
      label: t('academics.attendancePresent') || 'Présent',
      icon: CheckCircle2,
      activeClass: 'bg-emerald-600 text-white border-emerald-600 shadow-sm',
      chipClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    },
    absent: {
      label: t('academics.attendanceAbsent') || 'Absent',
      icon: XCircle,
      activeClass: 'bg-rose-600 text-white border-rose-600 shadow-sm',
      chipClass: 'bg-rose-50 text-rose-700 border-rose-200',
    },
    late: {
      label: t('academics.attendanceLate') || 'Retard',
      icon: Clock,
      activeClass: 'bg-amber-500 text-white border-amber-500 shadow-sm',
      chipClass: 'bg-amber-50 text-amber-700 border-amber-200',
    },
    excused: {
      label: t('academics.attendanceExcused') || 'Excusé',
      icon: ShieldAlert,
      activeClass: 'bg-blue-600 text-white border-blue-600 shadow-sm',
      chipClass: 'bg-blue-50 text-blue-700 border-blue-200',
    },
  };

  const [classes, setClasses] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [matieres, setMatieres] = useState([]);
  const [matiereId, setMatiereId] = useState('');
  const [heures, setHeures] = useState(1);
  const [date, setDate] = useState(() => toLocalDateString());
  const [rows, setRows] = useState([]);
  const [search, setSearch] = useState('');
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
    // Charger les matières de la classe sélectionnée
    let cancelled = false;
    if (!classeId || !navigator.onLine) {
      setMatieres([]);
      setMatiereId('');
      return undefined;
    }
    (async () => {
      try {
        const data = await fetchMatieres({ classe: classeId });
        if (cancelled) return;
        const list = Array.isArray(data) ? data : data?.results || [];
        setMatieres(list);
        setMatiereId(list[0] ? String(list[0].id) : '');
      } catch {
        if (!cancelled) {
          setMatieres([]);
          setMatiereId('');
        }
      }
    })();
    return () => { cancelled = true; };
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

      const detail = await fetchAttendanceDetail({
        classe: classeId,
        date,
        ...(matiereId ? { matiere: matiereId } : {}),
      });
      if (detail.heures) setHeures(Number(detail.heures));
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
  }, [classeId, matiereId, date]);

  const handleStatusChange = (id, status) => {
    setRows((prev) => prev.map((r) => (r.id === id ? { ...r, status } : r)));
  };

  const markAll = (status) => {
    setRows((prev) => prev.map((r) => ({ ...r, status })));
  };

  const invertStatus = () => {
    setRows((prev) =>
      prev.map((r) => ({
        ...r,
        status: r.status === 'present' ? 'absent' : r.status === 'absent' ? 'present' : r.status,
      }))
    );
  };

  const handleSave = async () => {
    if (!classeId || rows.length === 0) return;
    setSaving(true);
    setError('');
    setMessage('');
    const payload = {
      classe_id: Number(classeId),
      matiere_id: matiereId ? Number(matiereId) : null,
      date,
      heures: Number(heures) || 1,
      attendances: rows.map((r) => ({
        student_id: r.id,
        status: r.status,
        offline_uuid: crypto.randomUUID(),
      })),
    };
    try {
      if (!navigator.onLine) {
        await addOfflineAction('BULK_ATTENDANCE', payload);
        setMessage(t('academics.attendanceQueued'));
      } else {
        const result = await saveBulkAttendance(payload);
        setMessage(result.message || t('academics.attendanceSaved', { count: result.saved }));
        await loadGrid();
        await loadSessions();
      }
    } catch (err) {
      if (!navigator.onLine) {
        try {
          await addOfflineAction('BULK_ATTENDANCE', payload);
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

  // Métriques en direct pour la session affichée
  const stats = useMemo(() => {
    const total = rows.length;
    const counts = { present: 0, absent: 0, late: 0, excused: 0 };
    rows.forEach((r) => {
      if (counts[r.status] !== undefined) counts[r.status] += 1;
      else counts.present += 1;
    });
    const rate = total > 0 ? Math.round((counts.present / total) * 100) : 0;
    return { total, ...counts, rate };
  }, [rows]);

  const filteredRows = useMemo(() => {
    if (!search.trim()) return rows;
    const q = search.trim().toLowerCase();
    return rows.filter((r) => `${r.name} ${r.matricule}`.toLowerCase().includes(q));
  }, [rows, search]);

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {/* ── En-tête Pro SaaS ─────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div className="flex items-center gap-3.5">
          <Link
            to="/academics"
            className="w-10 h-10 rounded-xl bg-white border border-slate-200 flex items-center justify-center text-slate-500 hover:text-slate-800 hover:border-slate-300 shadow-2xs transition-all"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-50 border border-emerald-200/60 text-[11px] font-semibold text-emerald-700 tracking-wide uppercase mb-1">
              <Users className="w-3 h-3" />
              {t('academics.badgeDailyRoll', "Feuille d'Appel Quotidienne")}
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              {t('academics.attendancePageTitle')}
            </h1>
          </div>
        </div>

        {/* Bouton d'enregistrement principal */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleSave}
            disabled={saving || rows.length === 0}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary-hover shadow-sm shadow-primary/20 transition-all disabled:opacity-50"
          >
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            {t('academics.saveAttendance')}
          </button>
        </div>
      </div>

      {error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      ) : null}

      {message ? (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50/90 px-4 py-3 text-sm text-emerald-800 flex items-center gap-2">
          <Check className="w-4 h-4 text-emerald-600 shrink-0" />
          {message}
        </div>
      ) : null}

      {/* ── 4 Cartes de statistiques instantanées ────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3.5">
        <div className="rounded-2xl border border-slate-200/90 bg-white p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{t('academics.totalEnrolled', 'Total Inscrits')}</p>
          <p className="text-2xl font-extrabold text-slate-900 mt-0.5">{stats.total}</p>
        </div>
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50/40 p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
            {t('attendance.status.present', 'Présents')}
          </p>
          <p className="text-2xl font-extrabold text-emerald-700 mt-0.5">{stats.present}</p>
        </div>
        <div className="rounded-2xl border border-rose-200 bg-rose-50/40 p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-rose-700 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-rose-500" />
            {t('attendance.status.absent', 'Absents')}
          </p>
          <p className="text-2xl font-extrabold text-rose-700 mt-0.5">{stats.absent}</p>
        </div>
        <div className="rounded-2xl border border-amber-200 bg-amber-50/40 p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-amber-700 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
            {t('attendance.status.late', 'Retards')}
          </p>
          <p className="text-2xl font-extrabold text-amber-700 mt-0.5">{stats.late}</p>
        </div>
        <div className="rounded-2xl border border-blue-200 bg-blue-50/40 p-3.5 shadow-2xs col-span-2 sm:col-span-1">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-blue-700 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
            {t('attendance.stats.rate', 'Taux de Présence')}
          </p>
          <p className="text-2xl font-extrabold text-blue-700 mt-0.5">{stats.rate}%</p>
        </div>
      </div>

      {/* ── Barre de Contrôle & Actions Rapides ───────────────────────── */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-3 items-end">
          <div className="lg:col-span-3">
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
              {t('common.class')}
            </label>
            <Select
              value={classeId}
              onChange={(e) => setClasseId(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              {classes.map((c) => (
                <option key={c.id} value={c.id}>{c.nom}</option>
              ))}
            </Select>
          </div>

          <div className="lg:col-span-3">
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
              {t('common.subject', 'Matière / Cours')}
            </label>
            <Select
              value={matiereId}
              onChange={(e) => setMatiereId(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              <option value="">{t('academics.generalRollCall', 'Appel général (Journée)')}</option>
              {matieres.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.nom}{m.code ? ` (${m.code})` : ''}
                </option>
              ))}
            </Select>
          </div>

          <div className="lg:col-span-3">
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
              {t('common.date')}
            </label>
            <div className="flex items-center gap-2">
              <input
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
              />
              <button
                type="button"
                onClick={() => setDate(toLocalDateString())}
                className="px-2.5 py-2 text-xs font-semibold border border-slate-200 rounded-xl bg-white hover:bg-slate-50 text-slate-700 shrink-0"
              >
                {t('common.today', "Aujourd'hui")}
              </button>
            </div>
          </div>

          <div className="lg:col-span-3">
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
              {t('academics.sessionDuration', 'Durée du cours')}
            </label>
            <div className="flex items-center gap-1.5">
              {[1, 2, 3, 4].map((h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => setHeures(h)}
                  className={`flex-1 py-2 text-xs font-bold rounded-xl border transition-all ${
                    Number(heures) === h
                      ? 'bg-primary text-white border-primary shadow-2xs'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                  }`}
                >
                  {h}h
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
          <span className="text-[11px] text-slate-500">
            {t('academics.hoursBulletinHint', {
              hours: heures,
              defaultValue: `Chaque élève marqué absent comptera pour ${heures}h d’absence cumulées sur son bulletin.`,
            })}
          </span>
          <div className="flex items-center gap-1.5 flex-wrap">
            <button
              type="button"
              onClick={() => markAll('present')}
              className="px-3 py-1.5 text-xs font-bold rounded-xl border border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100 transition-colors"
            >
              {t('academics.markAllPresent', 'Tous présents')}
            </button>
            <button
              type="button"
              onClick={() => markAll('absent')}
              className="px-3 py-1.5 text-xs font-bold rounded-xl border border-rose-200 bg-rose-50 text-rose-800 hover:bg-rose-100 transition-colors"
            >
              {t('academics.markAllAbsent', 'Tous absents')}
            </button>
            <button
              type="button"
              onClick={invertStatus}
              className="px-2.5 py-1.5 text-xs font-semibold rounded-xl border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            >
              {t('academics.invertAttendance', 'Inverser')}
            </button>
          </div>
        </div>

        {/* Barre de recherche d'élève */}
        <div className="relative pt-1 border-t border-slate-100">
          <Search className="absolute left-3 top-3.5 text-slate-400" size={15} />
          <input
            className="w-full pl-9 pr-8 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-primary/20"
            placeholder={t('academics.searchStudentPlaceholder', 'Rechercher un élève par nom, prénom ou matricule dans cette classe...')}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {search && (
            <button
              type="button"
              onClick={() => setSearch('')}
              className="absolute right-3 top-3.5 text-slate-400 hover:text-slate-600"
            >
              <X size={14} />
            </button>
          )}
        </div>
      </div>

      {/* ── Liste d'appel des élèves ─────────────────────────────────── */}
      <div className="bg-white border border-slate-200/90 rounded-2xl overflow-hidden shadow-sm">
        {loading ? (
          <div className="py-20 flex justify-center items-center">
            <InlineLoader label={t('common.loading')} />
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {filteredRows.map((row, idx) => (
              <div
                key={row.id}
                className="p-3.5 sm:px-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/70 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <span className="text-xs font-mono text-slate-300 w-6 text-right shrink-0">
                    {idx + 1}
                  </span>
                  <div className="w-9 h-9 rounded-full bg-slate-100 text-slate-700 font-bold text-xs flex items-center justify-center shrink-0">
                    {(row.name?.[0] || 'E').toUpperCase()}
                  </div>
                  <div>
                    <p className="text-sm font-bold text-slate-900 leading-tight">{row.name}</p>
                    <p className="text-[11px] text-slate-400 font-mono mt-0.5">{row.matricule}</p>
                  </div>
                </div>

                {/* Sélecteur de statut segmenté moderne */}
                <div className="flex items-center gap-1.5 self-end sm:self-center bg-slate-100 p-1 rounded-xl">
                  {Object.entries(STATUS_CONFIG).map(([key, cfg]) => {
                    const isCurrent = row.status === key;
                    const Icon = cfg.icon;
                    return (
                      <button
                        key={key}
                        type="button"
                        onClick={() => handleStatusChange(row.id, key)}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                          isCurrent
                            ? cfg.activeClass
                            : 'text-slate-500 hover:text-slate-900 hover:bg-white/60'
                        }`}
                      >
                        <Icon size={13} />
                        {cfg.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}

            {filteredRows.length === 0 && (
              <div className="py-16 text-center text-slate-400 text-sm">
                Aucun élève trouvé dans cette classe.
              </div>
            )}
          </div>
        )}
      </div>

      {/* ── Panneau Export et Historique des Appels ─────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5 items-start">
        {/* Export Excel */}
        <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <FileSpreadsheet className="w-4 h-4 text-emerald-600" />
              {t('academics.exportRollCallTitle', { defaultValue: "Exporter le Registre d'Appel" })}
            </h3>
            <span className="text-[11px] text-slate-400 font-medium">{t('academics.excelFormat', { defaultValue: 'Format Excel (.xlsx)' })}</span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('common.from', { defaultValue: 'Du' })}</label>
              <input
                type="date"
                value={exportFrom}
                onChange={(e) => setExportFrom(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('common.to', { defaultValue: 'Au' })}</label>
              <input
                type="date"
                value={exportTo}
                onChange={(e) => setExportTo(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800"
              />
            </div>
          </div>

          <button
            type="button"
            disabled={exporting}
            onClick={handleExport}
            className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border border-emerald-300 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 text-xs font-bold transition-all disabled:opacity-50"
          >
            {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            {t('academics.downloadClassExcel', { defaultValue: 'Télécharger le rapport Excel de la classe' })}
          </button>
        </div>

        {/* Historique des appels récents */}
        <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <History className="w-4 h-4 text-blue-600" />
              {t('academics.recentRollCalls', { defaultValue: 'Historique des Appels Récents' })}
            </h3>
            <span className="text-[11px] text-slate-400 font-medium">
              {sessions.length} {t('academics.sessionsCount', { defaultValue: 'session(s)' })}
            </span>
          </div>

          <div className="max-h-[160px] overflow-y-auto space-y-2 pr-1 custom-scrollbar">
            {sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => {
                  if (s.date) setDate(s.date);
                  setMatiereId(s.matiere ? String(s.matiere) : '');
                  if (s.heures) setHeures(Number(s.heures));
                }}
                className="p-2.5 rounded-xl border border-slate-100 bg-slate-50/60 hover:bg-blue-50/40 hover:border-blue-200/70 cursor-pointer flex items-center justify-between text-xs transition-colors"
              >
                <div>
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <p className="font-bold text-slate-800">{s.date_display || s.date}</p>
                    <span className="px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200/60 text-[10px] font-bold">
                      {s.matiere_nom || t('academics.generalRollCallShort', 'Général')}
                    </span>
                    <span className="text-[10px] font-bold text-slate-500">
                      {s.heures || 1}h
                    </span>
                  </div>
                  <p className="text-[10px] text-slate-400 mt-0.5">{s.classe_nom || t('common.class')}</p>
                </div>
                <div className="text-right shrink-0">
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-50 text-blue-700 border border-blue-200">
                    {s.present_count ?? '—'} {t('academics.presShort', { defaultValue: 'prés.' })} / {s.total_count ?? '—'}
                  </span>
                </div>
              </div>
            ))}

            {sessions.length === 0 && (
              <div className="py-6 text-center text-slate-400 text-xs">
                {t('academics.noSessionsYet', { defaultValue: "Aucune session d'appel enregistrée pour le moment." })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AttendanceTracking;
