import Select from '../../components/Select';
import React, { useEffect, useMemo, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  AlertTriangle,
  Award,
  Calendar,
  CheckCircle2,
  Clock,
  DoorOpen,
  FileDown,
  GraduationCap,
  Layers,
  Loader2,
  Lock,
  MapPin,
  Pencil,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
  Users,
  X,
} from 'lucide-react';
import {
  createExamSession,
  createEpreuve,
  createSalle,
  deleteEpreuve,
  deleteSalle,
  downloadConvocationPdf,
  fetchEpreuves,
  fetchExamConflicts,
  fetchExamSessions,
  fetchSalles,
  updateEpreuve,
  updateExamSession,
} from '../../services/examsService';
import { fetchClassesList, fetchStudentsList } from '../../services/classesService';
import { fetchMatieres, fetchSchoolAcademicYears } from '../../services/academicService';
import { useAuth } from '../../context/AuthContext';
import { dateLocaleFromI18n, downloadBlob, formatDate } from '../../utils/format';
import { InlineLoader } from '../../components/Loading';

const SESSION_TYPES = [
  { value: 'composition', labelKey: 'exams.typeComposition' },
  { value: 'bepc', labelKey: 'exams.typeBepc' },
  { value: 'bac', labelKey: 'exams.typeBac' },
  { value: 'rattrapage', labelKey: 'exams.typeRattrapage' },
  { value: 'autre', labelKey: 'exams.typeOther' },
];

const EMPTY_SESSION = {
  nom: '',
  type_examen: 'composition',
  annee_scolaire: '',
  date_debut: '',
  date_fin: '',
  description: '',
};

const EMPTY_EPREUVE = {
  session: '',
  classe: '',
  matiere: '',
  date: '',
  heure_debut: '08:00',
  heure_fin: '10:00',
  coefficient: '1',
};

const sessionStatus = (session, t) => {
  if (session.is_closed) return { label: t('exams.statusClosed'), className: 'bg-slate-100 text-slate-700 border-slate-200' };
  if (!session.is_active) return { label: t('exams.statusInactive'), className: 'bg-amber-100 text-amber-800 border-amber-200' };
  const now = new Date();
  const start = new Date(session.date_debut);
  const end = new Date(session.date_fin);
  if (now < start) return { label: t('exams.statusUpcoming'), className: 'bg-blue-100 text-blue-800 border-blue-200' };
  if (now > end) return { label: t('exams.statusFinished'), className: 'bg-slate-100 text-slate-700 border-slate-200' };
  return { label: t('exams.statusOngoing'), className: 'bg-emerald-100 text-emerald-800 border-emerald-200' };
};

const EMPTY_SALLE = { nom: '', capacite: '30', type_salle: '' };

const ExamsDashboard = () => {
  const { t, i18n } = useTranslation();
  const { effectiveRole, activeSchool, patchActiveSchool } = useAuth();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const canWrite = effectiveRole === 'admin';

  const [sessions, setSessions] = useState([]);
  const [epreuves, setEpreuves] = useState([]);
  const [salles, setSalles] = useState([]);
  const [conflicts, setConflicts] = useState(null);
  const [classes, setClasses] = useState([]);
  const [matieres, setMatieres] = useState([]);
  const [schoolYear, setSchoolYear] = useState(activeSchool?.current_year || '');
  const [schoolYears, setSchoolYears] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [showSessionForm, setShowSessionForm] = useState(false);
  const [showEpreuveForm, setShowEpreuveForm] = useState(false);
  const [showSalleForm, setShowSalleForm] = useState(false);
  const [editingEpreuveId, setEditingEpreuveId] = useState(null);
  const [sessionForm, setSessionForm] = useState(EMPTY_SESSION);
  const [epreuveForm, setEpreuveForm] = useState(EMPTY_EPREUVE);
  const [salleForm, setSalleForm] = useState(EMPTY_SALLE);
  const [actionBusyId, setActionBusyId] = useState(null);
  const [formError, setFormError] = useState('');
  const [convocEpreuve, setConvocEpreuve] = useState(null);
  const [convocStudents, setConvocStudents] = useState([]);
  const [convocStudentId, setConvocStudentId] = useState('');
  const [convocBusy, setConvocBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [sess, ep, sal, conf, cls, mats, yearsData] = await Promise.all([
        fetchExamSessions(),
        fetchEpreuves({ page_size: 100 }),
        fetchSalles().catch(() => []),
        canWrite ? fetchExamConflicts().catch(() => null) : Promise.resolve(null),
        fetchClassesList({ active: true }),
        fetchMatieres().catch(() => []),
        fetchSchoolAcademicYears().catch(() => null),
      ]);
      setSessions(sess.results || (Array.isArray(sess) ? sess : []));
      setEpreuves(ep.results || (Array.isArray(ep) ? ep : []));
      setSalles(sal.results || (Array.isArray(sal) ? sal : []));
      setConflicts(conf);
      setClasses(Array.isArray(cls) ? cls : cls.results || []);
      setMatieres(Array.isArray(mats) ? mats : mats.results || []);
      if (yearsData?.current_year) {
        setSchoolYear(yearsData.current_year);
        if (activeSchool?.current_year !== yearsData.current_year) {
          patchActiveSchool?.({ current_year: yearsData.current_year });
        }
      }
      if (Array.isArray(yearsData?.years)) {
        setSchoolYears(yearsData.years);
      }
      setError('');
    } catch {
      setError(t('errors.loadExams'));
    } finally {
      setLoading(false);
    }
  }, [t, canWrite, patchActiveSchool, activeSchool?.current_year]);

  useEffect(() => {
    load();
  }, [load]);

  const filtered = useMemo(() => {
    if (!search.trim()) return sessions;
    const q = search.trim().toLowerCase();
    return sessions.filter((s) => s.nom.toLowerCase().includes(q));
  }, [sessions, search]);

  const conflictItems = useMemo(() => {
    if (!conflicts) return [];
    const items = [];
    (conflicts.class_conflicts || []).forEach((c) => {
      items.push({
        key: `class-${c.epreuve1_id}-${c.epreuve2_id}`,
        title: t('exams.conflictClass', { classe: c.classe_nom }),
        message: `${c.matiere1} & ${c.matiere2} (${c.date} ${c.heure_debut}–${c.heure_fin})`,
      });
    });
    (conflicts.room_conflicts || []).forEach((c) => {
      items.push({
        key: `room-${c.epreuve1_id}-${c.epreuve2_id}`,
        title: t('exams.conflictRoom', { salle: c.salle_nom }),
        message: `${c.matiere1} (${c.classe1}) & ${c.matiere2} (${c.classe2})`,
      });
    });
    return items;
  }, [conflicts, t]);

  const openSessionForm = () => {
    setSessionForm({
      ...EMPTY_SESSION,
      annee_scolaire: schoolYear || activeSchool?.current_year || '',
    });
    setFormError('');
    setShowSessionForm(true);
  };

  const openEpreuveForm = (sessionId = '') => {
    setEditingEpreuveId(null);
    setEpreuveForm({
      ...EMPTY_EPREUVE,
      session: sessionId ? String(sessionId) : (sessions[0]?.id ? String(sessions[0].id) : ''),
      classe: classes[0]?.id ? String(classes[0].id) : '',
    });
    setFormError('');
    setShowEpreuveForm(true);
  };

  const openEditEpreuve = (ep) => {
    setEditingEpreuveId(ep.id);
    setEpreuveForm({
      session: String(ep.session),
      classe: String(ep.classe),
      matiere: String(ep.matiere),
      date: ep.date || '',
      heure_debut: ep.heure_debut ? String(ep.heure_debut).slice(0, 5) : '08:00',
      heure_fin: ep.heure_fin ? String(ep.heure_fin).slice(0, 5) : '10:00',
      coefficient: String(ep.coefficient ?? 1),
    });
    setFormError('');
    setShowEpreuveForm(true);
  };

  const matieresForClasse = useMemo(() => {
    if (!epreuveForm.classe) return matieres;
    return matieres.filter(
      (m) => String(m.classe) === String(epreuveForm.classe) || String(m.classe_id) === String(epreuveForm.classe),
    );
  }, [matieres, epreuveForm.classe]);

  const handleCloseSession = async (session) => {
    if (!window.confirm(t('exams.closeSessionConfirm', { name: session.nom }))) return;
    setActionBusyId(`sess-${session.id}`);
    try {
      await updateExamSession(session.id, { is_closed: true });
      await load();
    } catch {
      setError(t('errors.saveFailed'));
    } finally {
      setActionBusyId(null);
    }
  };

  const handleDeleteEpreuve = async (ep) => {
    if (!window.confirm(t('exams.deleteExamConfirm', { name: ep.matiere_nom || ep.id }))) return;
    setActionBusyId(`ep-${ep.id}`);
    try {
      await deleteEpreuve(ep.id);
      await load();
    } catch {
      setError(t('errors.saveFailed'));
    } finally {
      setActionBusyId(null);
    }
  };

  const handleCreateSession = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFormError('');
    try {
      await createExamSession({
        nom: sessionForm.nom.trim(),
        type_examen: sessionForm.type_examen,
        annee_scolaire: sessionForm.annee_scolaire.trim(),
        date_debut: sessionForm.date_debut,
        date_fin: sessionForm.date_fin,
        description: sessionForm.description.trim(),
        is_active: true,
      });
      setShowSessionForm(false);
      await load();
    } catch (err) {
      const data = err?.response?.data;
      setFormError(
        data?.nom?.[0]
        || data?.non_field_errors?.[0]
        || data?.detail
        || data?.error
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const handleCreateEpreuve = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFormError('');
    const payload = {
      session: Number(epreuveForm.session),
      classe: Number(epreuveForm.classe),
      matiere: Number(epreuveForm.matiere),
      date: epreuveForm.date,
      heure_debut: epreuveForm.heure_debut.length === 5 ? `${epreuveForm.heure_debut}:00` : epreuveForm.heure_debut,
      heure_fin: epreuveForm.heure_fin.length === 5 ? `${epreuveForm.heure_fin}:00` : epreuveForm.heure_fin,
      coefficient: Number(epreuveForm.coefficient) || 1,
    };
    try {
      if (editingEpreuveId) {
        await updateEpreuve(editingEpreuveId, payload);
      } else {
        await createEpreuve(payload);
      }
      setShowEpreuveForm(false);
      setEditingEpreuveId(null);
      await load();
    } catch (err) {
      const data = err?.response?.data;
      const conflictsMsg = data?.non_field_errors?.[0] || data?.conflicts?.[0]?.message;
      setFormError(
        conflictsMsg
        || data?.detail
        || data?.error
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const handleCreateSalle = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFormError('');
    try {
      await createSalle({
        nom: salleForm.nom.trim(),
        capacite: Number(salleForm.capacite) || 30,
        type_salle: salleForm.type_salle.trim(),
        is_active: true,
      });
      setShowSalleForm(false);
      setSalleForm(EMPTY_SALLE);
      await load();
    } catch (err) {
      const data = err?.response?.data;
      setFormError(data?.nom?.[0] || data?.detail || data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteSalle = async (id) => {
    if (!window.confirm(t('exams.deleteRoomConfirm'))) return;
    try {
      await deleteSalle(id);
      await load();
    } catch {
      setError(t('errors.saveFailed'));
    }
  };

  const openConvocation = async (epreuve) => {
    setConvocEpreuve(epreuve);
    setConvocStudentId('');
    setConvocStudents([]);
    setFormError('');
    try {
      const data = await fetchStudentsList({
        classe: epreuve.classe,
        page_size: 200,
        active: true,
      });
      setConvocStudents(data.results || (Array.isArray(data) ? data : []));
    } catch {
      setConvocStudents([]);
    }
  };

  const handleDownloadConvocation = async (e) => {
    e.preventDefault();
    if (!convocEpreuve || !convocStudentId) return;
    setConvocBusy(true);
    try {
      const blob = await downloadConvocationPdf(convocEpreuve.id, Number(convocStudentId));
      const student = convocStudents.find((s) => String(s.id) === String(convocStudentId));
      downloadBlob(
        blob,
        `convocation_${student?.matricule || convocStudentId}_${convocEpreuve.matiere_nom || 'epreuve'}.pdf`,
      );
      setConvocEpreuve(null);
    } catch {
      setFormError(t('exams.convocationFailed'));
    } finally {
      setConvocBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <InlineLoader label={t('exams.loading')} />
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* ── En-tête Pro SaaS ─────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-50 border border-blue-200/60 text-[11px] font-semibold text-blue-700 tracking-wide uppercase mb-1">
            <Award className="w-3 h-3" />
            {t('exams.dashboardBadge', { defaultValue: 'Organisation des Évaluations & Examens' })}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('exams.title')}
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">{t('exams.lede')}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {canWrite ? (
            <>
              <button
                type="button"
                onClick={openSessionForm}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary-hover shadow-sm shadow-primary/20 transition-all"
              >
                <Plus className="w-4 h-4" /> {t('exams.createSession')}
              </button>
              <button
                type="button"
                onClick={() => openEpreuveForm()}
                disabled={sessions.length === 0}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 bg-white text-sm font-semibold text-slate-700 shadow-2xs hover:bg-slate-50 disabled:opacity-50 transition-all"
              >
                <Plus className="w-4 h-4" /> {t('exams.createExam')}
              </button>
            </>
          ) : null}
          <Link
            to="/exams/timetable"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 bg-white text-sm font-semibold text-slate-700 shadow-2xs hover:bg-slate-50 hover:border-slate-300 transition-colors"
          >
            <Calendar className="w-4 h-4 text-primary" /> {t('exams.examTimetableLink')}
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      )}

      {/* ── 4 Cartes Métriques Examens SaaS ─────────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-blue-100 bg-white p-4 shadow-2xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{t('exams.sessions')}</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
              <Calendar className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold text-slate-900">{sessions.length}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('exams.sessionsSub', { defaultValue: 'Compositions & diplômes' })}</p>
        </div>

        <div className="rounded-2xl border border-emerald-100 bg-white p-4 shadow-2xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{t('exams.epreuves', { defaultValue: 'Épreuves' })}</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <GraduationCap className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold text-emerald-700">{epreuves.length}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('exams.epreuvesSub', { defaultValue: 'Épreuves programmées' })}</p>
        </div>

        <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-2xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{t('exams.rooms')}</span>
            <div className="w-8 h-8 rounded-lg bg-slate-100 text-slate-600 flex items-center justify-center">
              <DoorOpen className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold text-slate-900">{salles.length}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('exams.roomsSub', { defaultValue: "Salles d'examen actives" })}</p>
        </div>

        <div className={`rounded-2xl border p-4 shadow-2xs ${
          conflictItems.length > 0 ? 'border-amber-200 bg-amber-50/50' : 'border-slate-200/90 bg-white'
        }`}>
          <div className="flex items-center justify-between mb-2">
            <span className={`text-[11px] font-semibold uppercase tracking-wider ${
              conflictItems.length > 0 ? 'text-amber-800' : 'text-slate-400'
            }`}>{t('exams.conflicts')}</span>
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
              conflictItems.length > 0 ? 'bg-amber-100 text-amber-700' : 'bg-slate-100 text-slate-400'
            }`}>
              <AlertTriangle className="w-4 h-4" />
            </div>
          </div>
          <p className={`text-2xl font-extrabold ${conflictItems.length > 0 ? 'text-amber-700' : 'text-slate-900'}`}>
            {conflicts?.total_conflicts ?? conflictItems.length}
          </p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('exams.conflictsSub', { defaultValue: "Superpositions d'horaires" })}</p>
        </div>
      </div>

      {/* ── Sessions d'examen & Radar de conflits ────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200/90 rounded-2xl shadow-sm overflow-hidden">
          <div className="p-4 border-b border-slate-100 flex flex-wrap justify-between items-center gap-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Calendar size={16} className="text-primary" />
              {t('exams.sessions')}
            </h2>
            <div className="relative">
              <Search className="absolute left-2.5 top-2.5 text-slate-400" size={14} />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={t('exams.searchPlaceholder')}
                className="pl-8 pr-3 py-1.5 border border-slate-200 rounded-xl text-xs bg-slate-50 text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20 w-44"
              />
            </div>
          </div>

          <div className="divide-y divide-slate-100">
            {filtered.map((session) => {
              const st = sessionStatus(session, t);
              return (
                <div key={session.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/60 transition-colors">
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-bold text-slate-900">{session.nom}</p>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${st.className}`}>
                        {st.label}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {session.type_display} · {formatDate(session.date_debut, dateLocale)} → {formatDate(session.date_fin, dateLocale)}
                    </p>
                    <p className="text-[11px] text-slate-400 mt-1">
                      {t('common.examsCount', { count: session.nb_epreuves || 0 })}
                    </p>

                    {canWrite && !session.is_closed ? (
                      <div className="mt-2 flex flex-wrap gap-3">
                        <button
                          type="button"
                          onClick={() => openEpreuveForm(session.id)}
                          className="text-xs font-semibold text-primary hover:underline"
                        >
                          + {t('exams.addExamToSession')}
                        </button>
                        <button
                          type="button"
                          disabled={actionBusyId === `sess-${session.id}`}
                          onClick={() => handleCloseSession(session)}
                          className="inline-flex items-center gap-1 text-xs font-semibold text-amber-700 hover:underline disabled:opacity-50"
                        >
                          {actionBusyId === `sess-${session.id}`
                            ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            : <Lock className="w-3.5 h-3.5" />}
                          {t('exams.closeSession')}
                        </button>
                      </div>
                    ) : null}
                  </div>
                </div>
              );
            })}
            {filtered.length === 0 && (
              <div className="p-12 text-center text-xs text-slate-400">
                {t('exams.noSessions')}
              </div>
            )}
          </div>
        </div>

        {/* Panneau de détection des conflits */}
        <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-sm">
          <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-100">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <AlertTriangle size={16} className="text-amber-500" />
              {t('exams.conflicts')}
            </h2>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
              conflictItems.length > 0 ? 'bg-rose-100 text-rose-800' : 'bg-slate-100 text-slate-600'
            }`}>
              {conflicts?.total_conflicts ?? conflictItems.length}
            </span>
          </div>

          {conflicts === null ? (
            <p className="text-xs text-slate-400">{t('exams.conflictsAdminOnly')}</p>
          ) : conflictItems.length === 0 ? (
            <div className="py-8 text-center text-xs text-slate-400 flex flex-col items-center">
              <CheckCircle2 size={24} className="text-emerald-500 mb-2" />
              {t('exams.noConflictsFound', { defaultValue: 'Aucun conflit d’horaires détecté.' })}
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[300px] overflow-y-auto pr-1 custom-scrollbar">
              {conflictItems.map((c) => (
                <div key={c.key} className="p-2.5 rounded-xl border border-amber-200 bg-amber-50/50 text-xs">
                  <p className="font-bold text-amber-900">{c.title}</p>
                  <p className="text-amber-800 text-[11px] mt-0.5">{c.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* ── Épreuves programmées & Salles ────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200/90 rounded-2xl shadow-sm overflow-hidden">
          <div className="p-4 border-b border-slate-100 font-bold text-sm text-slate-900 flex items-center justify-between">
            <span>{t('exams.papers')}</span>
            <span className="text-xs text-slate-400 font-normal">
              {epreuves.length} {t('exams.papersCount', { defaultValue: 'épreuve(s)' })}
            </span>
          </div>
          <div className="divide-y divide-slate-100 max-h-[360px] overflow-y-auto custom-scrollbar">
            {epreuves.slice(0, 30).map((ep) => {
              const sessionClosed = sessions.find((s) => String(s.id) === String(ep.session))?.is_closed;
              return (
                <div key={ep.id} className="px-4 py-3 text-xs flex items-center justify-between gap-3 hover:bg-slate-50 transition-colors">
                  <div>
                    <p className="font-bold text-slate-900">
                      {ep.matiere_nom || t('exams.defaultExam')}
                      {ep.classe_nom ? ` · ${ep.classe_nom}` : ''}
                    </p>
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      {formatDate(ep.date, dateLocale)}
                      {ep.heure_debut ? ` · ${String(ep.heure_debut).slice(0, 5)}` : ''}
                      {ep.coefficient ? ` · Coef ${ep.coefficient}` : ''}
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      type="button"
                      onClick={() => openConvocation(ep)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold text-primary hover:bg-primary/10 transition-colors"
                    >
                      <FileDown className="w-3.5 h-3.5" />
                      {t('exams.convocation')}
                    </button>
                    {canWrite && !sessionClosed ? (
                      <>
                        <button
                          type="button"
                          onClick={() => openEditEpreuve(ep)}
                          className="p-1 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
                          title={t('common.edit')}
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          disabled={actionBusyId === `ep-${ep.id}`}
                          onClick={() => handleDeleteEpreuve(ep)}
                          className="p-1 rounded-lg text-rose-500 hover:bg-rose-50 disabled:opacity-50"
                          title={t('common.delete')}
                        >
                          {actionBusyId === `ep-${ep.id}`
                            ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            : <Trash2 className="w-3.5 h-3.5" />}
                        </button>
                      </>
                    ) : null}
                  </div>
                </div>
              );
            })}
            {epreuves.length === 0 && (
              <div className="px-4 py-12 text-center text-xs text-slate-400">{t('exams.noPapers')}</div>
            )}
          </div>
        </div>

        {/* Gestion des salles */}
        {canWrite ? (
          <div className="bg-white border border-slate-200/90 rounded-2xl shadow-sm overflow-hidden">
            <div className="p-4 border-b border-slate-100 flex items-center justify-between gap-3">
              <h2 className="font-bold text-sm text-slate-900 flex items-center gap-2">
                <DoorOpen size={16} className="text-blue-600" />
                {t('exams.rooms')}
              </h2>
              <button
                type="button"
                onClick={() => { setSalleForm(EMPTY_SALLE); setFormError(''); setShowSalleForm(true); }}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl border border-primary/20 bg-primary/5 hover:bg-primary/10 text-xs font-bold text-primary transition-all"
              >
                <Plus className="w-3.5 h-3.5" />
                {t('exams.addRoom')}
              </button>
            </div>
            <div className="divide-y divide-slate-100 max-h-[360px] overflow-y-auto custom-scrollbar">
              {salles.map((s) => (
                <div key={s.id} className="px-4 py-3 text-xs flex items-center justify-between gap-3 hover:bg-slate-50 transition-colors">
                  <div>
                    <p className="font-bold text-slate-900">{s.nom}</p>
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      {t('exams.roomCapacity', { count: s.capacite })}
                      {s.type_salle ? ` · ${s.type_salle}` : ''}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteSalle(s.id)}
                    className="p-1.5 rounded-lg text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    title={t('common.delete')}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
              {salles.length === 0 && (
                <div className="px-4 py-12 text-center text-xs text-slate-400">{t('exams.noRooms')}</div>
              )}
            </div>
          </div>
        ) : null}
      </div>

      {/* ── Modals Créer Session ─────────────────────────────────────── */}
      {showSessionForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs" onClick={() => setShowSessionForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-6" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100">
              <h2 className="text-base font-bold text-slate-900">{t('exams.createSession')}</h2>
              <button type="button" onClick={() => setShowSessionForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreateSession} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.name')}</label>
                <input required value={sessionForm.nom} onChange={(e) => setSessionForm((f) => ({ ...f, nom: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" placeholder={t('exams.sessionNamePlaceholder')} />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('exams.sessionType')}</label>
                <Select value={sessionForm.type_examen} onChange={(e) => setSessionForm((f) => ({ ...f, type_examen: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  {SESSION_TYPES.map((o) => (
                    <option key={o.value} value={o.value}>{t(o.labelKey)}</option>
                  ))}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('settings.currentYearLabel')}</label>
                {schoolYears.length > 0 ? (
                  <Select
                    required
                    value={sessionForm.annee_scolaire}
                    onChange={(e) => setSessionForm((f) => ({ ...f, annee_scolaire: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                  >
                    {!sessionForm.annee_scolaire ? (
                      <option value="">{t('common.select')}</option>
                    ) : null}
                    {schoolYears.map((y) => (
                      <option key={y.id || y.label} value={y.label}>
                        {y.label}{y.is_current ? ' ★' : ''}
                      </option>
                    ))}
                  </Select>
                ) : (
                  <input
                    required
                    value={sessionForm.annee_scolaire}
                    onChange={(e) => setSessionForm((f) => ({ ...f, annee_scolaire: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    placeholder={schoolYear || '2026-2027'}
                  />
                )}
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.startDate')}</label>
                  <input required type="date" value={sessionForm.date_debut} onChange={(e) => setSessionForm((f) => ({ ...f, date_debut: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.endDate')}</label>
                  <input required type="date" value={sessionForm.date_fin} onChange={(e) => setSessionForm((f) => ({ ...f, date_fin: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button type="button" onClick={() => setShowSessionForm(false)} className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50">
                  {t('common.cancel')}
                </button>
                <button type="submit" disabled={busy} className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm disabled:opacity-50">
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : t('common.save')}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* ── Modal Créer/Modifier Épreuve ─────────────────────────────── */}
      {showEpreuveForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs" onClick={() => setShowEpreuveForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-6" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100">
              <h2 className="text-base font-bold text-slate-900">
                {editingEpreuveId ? t('exams.editExam') : t('exams.createExam')}
              </h2>
              <button type="button" onClick={() => setShowEpreuveForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreateEpreuve} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.session')}</label>
                <Select required value={epreuveForm.session} onChange={(e) => setEpreuveForm((f) => ({ ...f, session: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  <option value="">{t('common.select')}</option>
                  {sessions.map((s) => <option key={s.id} value={s.id}>{s.nom}</option>)}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.class')}</label>
                <Select required value={epreuveForm.classe} onChange={(e) => setEpreuveForm((f) => ({ ...f, classe: e.target.value, matiere: '' }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  <option value="">{t('common.select')}</option>
                  {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.subject')}</label>
                <Select required value={epreuveForm.matiere} onChange={(e) => setEpreuveForm((f) => ({ ...f, matiere: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  <option value="">{t('common.select')}</option>
                  {matieresForClasse.map((m) => <option key={m.id} value={m.id}>{m.nom}</option>)}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.date')}</label>
                <input required type="date" value={epreuveForm.date} onChange={(e) => setEpreuveForm((f) => ({ ...f, date: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.startTime')}</label>
                  <input required type="time" value={epreuveForm.heure_debut} onChange={(e) => setEpreuveForm((f) => ({ ...f, heure_debut: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.endTime')}</label>
                  <input required type="time" value={epreuveForm.heure_fin} onChange={(e) => setEpreuveForm((f) => ({ ...f, heure_fin: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button type="button" onClick={() => setShowEpreuveForm(false)} className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50">
                  {t('common.cancel')}
                </button>
                <button type="submit" disabled={busy} className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm disabled:opacity-50">
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : t('common.save')}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* ── Modal Ajouter Salle ──────────────────────────────────────── */}
      {showSalleForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs" onClick={() => setShowSalleForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-6" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100">
              <h2 className="text-base font-bold text-slate-900">{t('exams.addRoom')}</h2>
              <button type="button" onClick={() => setShowSalleForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreateSalle} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.name')}</label>
                <input required value={salleForm.nom} onChange={(e) => setSalleForm((f) => ({ ...f, nom: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" placeholder="Ex: Salle Polyvalente B" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('exams.capacity')}</label>
                  <input type="number" min="1" value={salleForm.capacite} onChange={(e) => setSalleForm((f) => ({ ...f, capacite: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('exams.roomType')}</label>
                  <input value={salleForm.type_salle} onChange={(e) => setSalleForm((f) => ({ ...f, type_salle: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm" placeholder={t('exams.roomTypePlaceholder')} />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button type="button" onClick={() => setShowSalleForm(false)} className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50">
                  {t('common.cancel')}
                </button>
                <button type="submit" disabled={busy} className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm disabled:opacity-50">
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : t('common.save')}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* ── Modal Convocations ───────────────────────────────────────── */}
      {convocEpreuve ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs" onClick={() => setConvocEpreuve(null)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-6" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100">
              <div>
                <h2 className="text-base font-bold text-slate-900">{t('exams.convocation')}</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  {convocEpreuve.matiere_nom} · {convocEpreuve.classe_nom}
                </p>
              </div>
              <button type="button" onClick={() => setConvocEpreuve(null)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-700">{formError}</div> : null}
            <form onSubmit={handleDownloadConvocation} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.student')}</label>
                <Select required value={convocStudentId} onChange={(e) => setConvocStudentId(e.target.value)} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  <option value="">{t('common.select')}</option>
                  {convocStudents.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.nom_complet || `${s.nom || ''} ${s.prenom || ''}`.trim()} ({s.matricule})
                    </option>
                  ))}
                </Select>
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button type="button" onClick={() => setConvocEpreuve(null)} className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50">
                  {t('common.cancel')}
                </button>
                <button type="submit" disabled={convocBusy || !convocStudentId} className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm disabled:opacity-50 inline-flex items-center gap-1.5">
                  {convocBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileDown className="w-4 h-4" />}
                  {t('exams.downloadConvocation')}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default ExamsDashboard;
