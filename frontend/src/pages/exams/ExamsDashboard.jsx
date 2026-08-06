import React, { useEffect, useMemo, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, Calendar, FileDown, Loader2, Lock, Pencil, Plus, Trash2, X } from 'lucide-react';
import {
  createExamSession,
  createEpreuve,
  createSalle,
  deleteEpreuve,
  deleteSalle,
  downloadConvocationPdf,
  downloadEpreuvesTemplate,
  downloadSallesTemplate,
  downloadSessionsTemplate,
  fetchEpreuves,
  fetchExamConflicts,
  fetchExamSessions,
  fetchSalles,
  importEpreuvesFile,
  importSallesFile,
  importSessionsFile,
  updateEpreuve,
  updateExamSession,
} from '../../services/examsService';
import { fetchClassesList, fetchStudentsList } from '../../services/classesService';
import { fetchMatieres, fetchSchoolAcademicYears } from '../../services/academicService';
import { useAuth } from '../../context/AuthContext';
import ImportExcelButton from '../../components/ImportExcelButton';
import { formatImportResultMessage } from '../../services/excelImportService';
import { dateLocaleFromI18n, downloadBlob, formatDate } from '../../utils/format';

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
  if (session.is_closed) return { label: t('exams.statusClosed'), className: 'bg-gray-100 text-gray-700' };
  if (!session.is_active) return { label: t('exams.statusInactive'), className: 'bg-amber-100 text-amber-800' };
  const now = new Date();
  const start = new Date(session.date_debut);
  const end = new Date(session.date_fin);
  if (now < start) return { label: t('exams.statusUpcoming'), className: 'bg-blue-100 text-blue-800' };
  if (now > end) return { label: t('exams.statusFinished'), className: 'bg-gray-100 text-gray-700' };
  return { label: t('exams.statusOngoing'), className: 'bg-green-100 text-green-800' };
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
      const [sess, cls, mats, epr, yearsData] = await Promise.all([
        fetchExamSessions(),
        fetchClassesList({ active: true }).catch(() => []),
        fetchMatieres().catch(() => []),
        fetchEpreuves({ page_size: 50 }).catch(() => []),
        fetchSchoolAcademicYears().catch(() => null),
      ]);
      setSessions(Array.isArray(sess) ? sess : sess.results || []);
      setClasses(Array.isArray(cls) ? cls : cls.results || []);
      setMatieres(Array.isArray(mats) ? mats : mats.results || []);
      setEpreuves(Array.isArray(epr) ? epr : epr.results || []);
      if (yearsData?.current_year) {
        setSchoolYear(yearsData.current_year);
        setSchoolYears(yearsData.years || []);
        if (activeSchool?.current_year !== yearsData.current_year) {
          patchActiveSchool?.({ current_year: yearsData.current_year });
        }
      } else if (activeSchool?.current_year) {
        setSchoolYear(activeSchool.current_year);
      }
      if (canWrite) {
        try {
          const rooms = await fetchSalles();
          setSalles(Array.isArray(rooms) ? rooms : rooms.results || []);
        } catch {
          setSalles([]);
        }
        try {
          setConflicts(await fetchExamConflicts());
        } catch {
          setConflicts(null);
        }
      } else {
        setConflicts(null);
      }
      setError('');
    } catch {
      setError(t('errors.loadExams'));
    } finally {
      setLoading(false);
    }
  }, [t, canWrite, patchActiveSchool]);

  useEffect(() => {
    load();
  }, [load]);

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

  const matieresForClasse = useMemo(() => {
    if (!epreuveForm.classe) return matieres;
    return matieres.filter((m) => String(m.classe) === String(epreuveForm.classe) || String(m.classe_id) === String(epreuveForm.classe));
  }, [matieres, epreuveForm.classe]);

  const openSessionForm = () => {
    const year = schoolYear || activeSchool?.current_year || '';
    setSessionForm({
      ...EMPTY_SESSION,
      annee_scolaire: year,
    });
    setFormError('');
    setShowSessionForm(true);
  };

  const openEpreuveForm = (sessionId = '') => {
    setEditingEpreuveId(null);
    setEpreuveForm({ ...EMPTY_EPREUVE, session: sessionId ? String(sessionId) : (sessions[0] ? String(sessions[0].id) : '') });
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
      heure_debut: String(ep.heure_debut || '08:00').slice(0, 5),
      heure_fin: String(ep.heure_fin || '10:00').slice(0, 5),
      coefficient: String(ep.coefficient ?? '1'),
    });
    setFormError('');
    setShowEpreuveForm(true);
  };

  const handleCloseSession = async (session) => {
    if (!canWrite || session.is_closed) return;
    if (!window.confirm(t('exams.closeSessionConfirm', { name: session.nom }))) return;
    setActionBusyId(`sess-${session.id}`);
    setError('');
    try {
      await updateExamSession(session.id, { is_closed: true });
      await load();
    } catch (err) {
      setError(err?.response?.data?.detail || err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setActionBusyId(null);
    }
  };

  const handleDeleteEpreuve = async (ep) => {
    if (!canWrite) return;
    if (!window.confirm(t('exams.deleteExamConfirm', { name: ep.matiere_nom || t('exams.defaultExam') }))) return;
    setActionBusyId(`ep-${ep.id}`);
    setError('');
    try {
      await deleteEpreuve(ep.id);
      await load();
    } catch (err) {
      setError(err?.response?.data?.detail || err?.response?.data?.error || t('errors.saveFailed'));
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
        <div className="flex flex-wrap items-center gap-2">
          {canWrite ? (
            <>
              <ImportExcelButton
                label={t('exams.importExcelSection')}
                importingLabel={t('common.importing')}
                templateLabel={t('exams.importSalles')}
                hint={t('exams.importExcelHint')}
                onImport={async (file) => {
                  try {
                    const result = await importSallesFile(file);
                    alert(formatImportResultMessage(result, t));
                    const s = await fetchSalles();
                    setSalles(Array.isArray(s) ? s : s?.results || []);
                  } catch (err) {
                    const data = err?.response?.data;
                    alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
                  }
                }}
                onDownloadTemplate={async () => {
                  const blob = await downloadSallesTemplate();
                  downloadBlob(blob, 'template_import_salles.xlsx');
                }}
              />
              <ImportExcelButton
                label={t('exams.importSessions')}
                importingLabel={t('common.importing')}
                templateLabel={t('common.importTemplate')}
                hint=""
                onImport={async (file) => {
                  try {
                    const result = await importSessionsFile(file);
                    alert(formatImportResultMessage(result, t));
                    const sess = await fetchExamSessions();
                    setSessions(Array.isArray(sess) ? sess : sess?.results || []);
                  } catch (err) {
                    const data = err?.response?.data;
                    alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
                  }
                }}
                onDownloadTemplate={async () => {
                  const blob = await downloadSessionsTemplate();
                  downloadBlob(blob, 'template_import_sessions_examen.xlsx');
                }}
              />
              <ImportExcelButton
                label={t('exams.importEpreuves')}
                importingLabel={t('common.importing')}
                templateLabel={t('common.importTemplate')}
                hint=""
                onImport={async (file) => {
                  try {
                    const result = await importEpreuvesFile(file);
                    alert(formatImportResultMessage(result, t));
                    const ep = await fetchEpreuves();
                    setEpreuves(Array.isArray(ep) ? ep : ep?.results || []);
                  } catch (err) {
                    const data = err?.response?.data;
                    alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
                  }
                }}
                onDownloadTemplate={async () => {
                  const blob = await downloadEpreuvesTemplate();
                  downloadBlob(blob, 'template_import_epreuves.xlsx');
                }}
              />
              <button
                type="button"
                onClick={openSessionForm}
                className="inline-flex items-center px-4 py-2 rounded-lg bg-primary text-white text-sm font-medium shadow-sm hover:bg-primary-hover"
              >
                <Plus className="w-4 h-4 mr-2" /> {t('exams.createSession')}
              </button>
              <button
                type="button"
                onClick={() => openEpreuveForm()}
                disabled={sessions.length === 0}
                className="inline-flex items-center px-4 py-2 rounded-lg border border-slate-200 bg-white text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
              >
                <Plus className="w-4 h-4 mr-2" /> {t('exams.createExam')}
              </button>
            </>
          ) : null}
          <Link
            to="/exams/timetable"
            className="inline-flex items-center px-4 py-2 rounded-lg border border-slate-200 bg-white text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 hover:border-slate-300 transition-colors"
          >
            <Calendar className="w-4 h-4 mr-2 text-slate-500" /> {t('exams.timetableLink')}
          </Link>
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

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
                    {canWrite && !session.is_closed ? (
                      <div className="mt-2 flex flex-wrap gap-3">
                        <button
                          type="button"
                          onClick={() => openEpreuveForm(session.id)}
                          className="text-xs font-medium text-primary hover:underline"
                        >
                          + {t('exams.addExamToSession')}
                        </button>
                        <button
                          type="button"
                          disabled={actionBusyId === `sess-${session.id}`}
                          onClick={() => handleCloseSession(session)}
                          className="inline-flex items-center gap-1 text-xs font-medium text-amber-700 hover:underline disabled:opacity-50"
                        >
                          {actionBusyId === `sess-${session.id}`
                            ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            : <Lock className="w-3.5 h-3.5" />}
                          {t('exams.closeSession')}
                        </button>
                      </div>
                    ) : null}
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-light rounded-xl overflow-hidden">
          <div className="p-4 border-b border-slate-200/70 font-bold text-gray-900">{t('exams.papers')}</div>
          <ul className="divide-y divide-slate-100 bg-white/60">
            {epreuves.slice(0, 15).map((ep) => {
              const sessionClosed = sessions.find((s) => String(s.id) === String(ep.session))?.is_closed;
              return (
              <li key={ep.id} className="px-4 py-3 text-sm flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium text-gray-900">
                    {ep.matiere_nom || t('exams.defaultExam')}
                    {ep.classe_nom ? ` · ${ep.classe_nom}` : ''}
                  </p>
                  <p className="text-slate-500">
                    {formatDate(ep.date, dateLocale)}
                    {ep.heure_debut ? ` · ${String(ep.heure_debut).slice(0, 5)}` : ''}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-1">
                  <button
                    type="button"
                    onClick={() => openConvocation(ep)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-primary hover:bg-primary/10"
                  >
                    <FileDown className="w-3.5 h-3.5" />
                    {t('exams.convocation')}
                  </button>
                  {canWrite && !sessionClosed ? (
                    <>
                      <button
                        type="button"
                        onClick={() => openEditEpreuve(ep)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-700 hover:bg-slate-100"
                        title={t('common.edit')}
                      >
                        <Pencil className="w-3.5 h-3.5" />
                        {t('common.edit')}
                      </button>
                      <button
                        type="button"
                        disabled={actionBusyId === `ep-${ep.id}`}
                        onClick={() => handleDeleteEpreuve(ep)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
                        title={t('common.delete')}
                      >
                        {actionBusyId === `ep-${ep.id}`
                          ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          : <Trash2 className="w-3.5 h-3.5" />}
                      </button>
                    </>
                  ) : null}
                </div>
              </li>
              );
            })}
            {epreuves.length === 0 && (
              <li className="px-4 py-8 text-center text-sm text-slate-400">{t('exams.noPapers')}</li>
            )}
          </ul>
        </div>

        {canWrite ? (
          <div className="glass-light rounded-xl overflow-hidden">
            <div className="p-4 border-b border-slate-200/70 flex items-center justify-between gap-3">
              <h2 className="font-bold text-gray-900">{t('exams.rooms')}</h2>
              <button
                type="button"
                onClick={() => { setSalleForm(EMPTY_SALLE); setFormError(''); setShowSalleForm(true); }}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-primary hover:bg-primary/10"
              >
                <Plus className="w-3.5 h-3.5" />
                {t('exams.addRoom')}
              </button>
            </div>
            <ul className="divide-y divide-slate-100 bg-white/60">
              {salles.map((s) => (
                <li key={s.id} className="px-4 py-3 text-sm flex items-center justify-between gap-3">
                  <div>
                    <p className="font-medium text-gray-900">{s.nom}</p>
                    <p className="text-slate-500">
                      {t('exams.roomCapacity', { count: s.capacite })}
                      {s.type_salle ? ` · ${s.type_salle}` : ''}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteSalle(s.id)}
                    className="p-1.5 rounded-lg text-slate-400 hover:bg-red-50 hover:text-red-600"
                    title={t('common.delete')}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </li>
              ))}
              {salles.length === 0 && (
                <li className="px-4 py-8 text-center text-sm text-slate-400">{t('exams.noRooms')}</li>
              )}
            </ul>
          </div>
        ) : null}
      </div>

      {showSessionForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowSessionForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('exams.createSession')}</h2>
              <button type="button" onClick={() => setShowSessionForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreateSession} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.name')}</label>
                <input required value={sessionForm.nom} onChange={(e) => setSessionForm((f) => ({ ...f, nom: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" placeholder={t('exams.sessionNamePlaceholder')} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('exams.sessionType')}</label>
                <select value={sessionForm.type_examen} onChange={(e) => setSessionForm((f) => ({ ...f, type_examen: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  {SESSION_TYPES.map((o) => (
                    <option key={o.value} value={o.value}>{t(o.labelKey)}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('settings.currentYearLabel')}</label>
                {schoolYears.length > 0 ? (
                  <select
                    required
                    value={sessionForm.annee_scolaire}
                    onChange={(e) => setSessionForm((f) => ({ ...f, annee_scolaire: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                  >
                    {!sessionForm.annee_scolaire ? (
                      <option value="">{t('common.select')}</option>
                    ) : null}
                    {schoolYears.map((y) => (
                      <option key={y.id || y.label} value={y.label}>
                        {y.label}{y.is_current ? ' ★' : ''}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    required
                    value={sessionForm.annee_scolaire}
                    onChange={(e) => setSessionForm((f) => ({ ...f, annee_scolaire: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    placeholder={schoolYear || '2026-2027'}
                  />
                )}
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.startDate')}</label>
                  <input required type="date" value={sessionForm.date_debut} onChange={(e) => setSessionForm((f) => ({ ...f, date_debut: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.endDate')}</label>
                  <input required type="date" value={sessionForm.date_fin} onChange={(e) => setSessionForm((f) => ({ ...f, date_fin: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
              </div>
              <button type="submit" disabled={busy} className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60">
                {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                {t('common.save')}
              </button>
            </form>
          </div>
        </div>
      ) : null}

      {showEpreuveForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowEpreuveForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">
                {editingEpreuveId ? t('exams.editExam') : t('exams.createExam')}
              </h2>
              <button type="button" onClick={() => setShowEpreuveForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreateEpreuve} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.session')}</label>
                <select required value={epreuveForm.session} onChange={(e) => setEpreuveForm((f) => ({ ...f, session: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {sessions.map((s) => <option key={s.id} value={s.id}>{s.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.class')}</label>
                <select required value={epreuveForm.classe} onChange={(e) => setEpreuveForm((f) => ({ ...f, classe: e.target.value, matiere: '' }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.subject')}</label>
                <select required value={epreuveForm.matiere} onChange={(e) => setEpreuveForm((f) => ({ ...f, matiere: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {matieresForClasse.map((m) => <option key={m.id} value={m.id}>{m.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.date')}</label>
                <input required type="date" value={epreuveForm.date} onChange={(e) => setEpreuveForm((f) => ({ ...f, date: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.startTime')}</label>
                  <input required type="time" value={epreuveForm.heure_debut} onChange={(e) => setEpreuveForm((f) => ({ ...f, heure_debut: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.endTime')}</label>
                  <input required type="time" value={epreuveForm.heure_fin} onChange={(e) => setEpreuveForm((f) => ({ ...f, heure_fin: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
              </div>
              <button type="submit" disabled={busy} className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60">
                {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                {t('common.save')}
              </button>
            </form>
          </div>
        </div>
      ) : null}

      {showSalleForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowSalleForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('exams.addRoom')}</h2>
              <button type="button" onClick={() => setShowSalleForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreateSalle} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.name')}</label>
                <input required value={salleForm.nom} onChange={(e) => setSalleForm((f) => ({ ...f, nom: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('exams.capacity')}</label>
                  <input type="number" min="1" value={salleForm.capacite} onChange={(e) => setSalleForm((f) => ({ ...f, capacite: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('exams.roomType')}</label>
                  <input value={salleForm.type_salle} onChange={(e) => setSalleForm((f) => ({ ...f, type_salle: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" placeholder={t('exams.roomTypePlaceholder')} />
                </div>
              </div>
              <button type="submit" disabled={busy} className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60">
                {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                {t('common.save')}
              </button>
            </form>
          </div>
        </div>
      ) : null}

      {convocEpreuve ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setConvocEpreuve(null)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('exams.convocation')}</h2>
              <button type="button" onClick={() => setConvocEpreuve(null)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-sm text-slate-500 mb-3">
              {convocEpreuve.matiere_nom} · {convocEpreuve.classe_nom}
            </p>
            {formError ? <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div> : null}
            <form onSubmit={handleDownloadConvocation} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.student')}</label>
                <select required value={convocStudentId} onChange={(e) => setConvocStudentId(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {convocStudents.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.nom_complet || `${s.nom || ''} ${s.prenom || ''}`.trim()} ({s.matricule})
                    </option>
                  ))}
                </select>
              </div>
              <button type="submit" disabled={convocBusy || !convocStudentId} className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60">
                {convocBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileDown className="w-4 h-4" />}
                {t('exams.downloadConvocation')}
              </button>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default ExamsDashboard;
