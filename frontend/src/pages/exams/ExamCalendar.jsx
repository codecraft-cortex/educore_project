import React, { useEffect, useMemo, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Loader2, Plus, Trash2, X } from 'lucide-react';
import { fetchClassesList } from '../../services/classesService';
import { fetchMatieres, fetchSchoolAcademicYears } from '../../services/academicService';
import { fetchSchoolUsers } from '../../services/authService';
import {
  createEmploiDuTemps,
  deleteEmploiDuTemps,
  downloadEdtTemplate,
  exportEmploiDuTemps,
  fetchEmploiDuTemps,
  importEdtFile,
} from '../../services/examsService';
import { useAuth } from '../../context/AuthContext';
import { downloadBlob } from '../../utils/format';
import ExportMenu from '../../components/ExportMenu';
import ImportExcelButton from '../../components/ImportExcelButton';
import { formatImportResultMessage } from '../../services/excelImportService';

const DAY_KEYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat'];

const EXPORT_META = {
  excel: { ext: 'xlsx', mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
  pdf: { ext: 'pdf', mime: 'application/pdf' },
  word: { ext: 'docx', mime: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' },
};

const EMPTY_SLOT = {
  classe: '',
  matiere: '',
  enseignant: '',
  jour: '0',
  heure_debut: '08:00',
  heure_fin: '09:00',
};

const ExamCalendar = () => {
  const { t } = useTranslation();
  const { effectiveRole, activeSchool, patchActiveSchool } = useAuth();
  const canWrite = effectiveRole === 'admin';

  const [classes, setClasses] = useState([]);
  const [matieres, setMatieres] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [slots, setSlots] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [schoolYear, setSchoolYear] = useState(activeSchool?.current_year || '');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_SLOT);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState('');
  const [exportBusy, setExportBusy] = useState(false);

  const loadMeta = useCallback(async () => {
    setLoading(true);
    try {
      const [cls, mats, users, yearsData] = await Promise.all([
        fetchClassesList({ active: true }),
        fetchMatieres().catch(() => []),
        canWrite ? fetchSchoolUsers().catch(() => []) : Promise.resolve([]),
        fetchSchoolAcademicYears().catch(() => null),
      ]);
      const classList = Array.isArray(cls) ? cls : cls.results || [];
      setClasses(classList);
      setMatieres(Array.isArray(mats) ? mats : mats.results || []);
      const userList = Array.isArray(users) ? users : users?.results || [];
      setTeachers(userList.filter((u) => ['teacher', 'admin'].includes(u.school_role || u.role)));
      if (yearsData?.current_year) {
        setSchoolYear(yearsData.current_year);
        if (activeSchool?.current_year !== yearsData.current_year) {
          patchActiveSchool?.({ current_year: yearsData.current_year });
        }
      }
      if (!classeId && classList[0]) setClasseId(String(classList[0].id));
      setError('');
    } catch {
      setError(t('errors.loadCalendar'));
    } finally {
      setLoading(false);
    }
  }, [t, canWrite, classeId, patchActiveSchool]);

  useEffect(() => {
    loadMeta();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadSlots = useCallback(async () => {
    if (!classeId) {
      setSlots([]);
      return;
    }
    try {
      const data = await fetchEmploiDuTemps({ classe: classeId, active: true });
      setSlots(Array.isArray(data) ? data : data.results || []);
    } catch {
      setSlots([]);
    }
  }, [classeId]);

  useEffect(() => {
    loadSlots();
  }, [loadSlots]);

  const byDay = useMemo(() => {
    const map = { 0: [], 1: [], 2: [], 3: [], 4: [], 5: [] };
    slots.forEach((s) => {
      const day = Number(s.jour);
      if (day >= 0 && day <= 5) map[day].push(s);
    });
    Object.values(map).forEach((list) => {
      list.sort((a, b) => String(a.heure_debut).localeCompare(String(b.heure_debut)));
    });
    return map;
  }, [slots]);

  const matieresForClasse = useMemo(() => {
    if (!form.classe) return matieres;
    return matieres.filter(
      (m) => String(m.classe) === String(form.classe) || String(m.classe_id) === String(form.classe),
    );
  }, [matieres, form.classe]);

  const teacherLabel = (u) =>
    u.full_name || u.nom_complet
    || [u.first_name, u.last_name].filter(Boolean).join(' ')
    || u.username
    || `#${u.id}`;

  const openForm = (jour = 0) => {
    setForm({
      ...EMPTY_SLOT,
      classe: classeId || '',
      jour: String(jour),
    });
    setFormError('');
    setShowForm(true);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFormError('');
    try {
      await createEmploiDuTemps({
        classe: Number(form.classe),
        matiere: Number(form.matiere),
        enseignant: form.enseignant ? Number(form.enseignant) : null,
        jour: Number(form.jour),
        heure_debut: form.heure_debut,
        heure_fin: form.heure_fin,
        annee_scolaire: schoolYear || activeSchool?.current_year || '',
        is_active: true,
      });
      setShowForm(false);
      if (String(form.classe) !== String(classeId)) {
        setClasseId(String(form.classe));
      } else {
        await loadSlots();
      }
    } catch (err) {
      const data = err?.response?.data;
      setFormError(
        data?.non_field_errors?.[0]
        || data?.conflicts?.[0]?.message
        || data?.detail
        || data?.error
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id) => {
    if (!canWrite) return;
    if (!window.confirm(t('exams.deleteSlotConfirm'))) return;
    try {
      await deleteEmploiDuTemps(id);
      await loadSlots();
    } catch {
      setError(t('errors.saveFailed'));
    }
  };

  const handleExport = async (format = 'excel') => {
    setExportBusy(true);
    setError('');
    try {
      const year = schoolYear || activeSchool?.current_year || 'edt';
      const blob = await exportEmploiDuTemps({
        ...(classeId ? { classe: classeId } : {}),
        annee: year,
        format,
      });
      const meta = EXPORT_META[format] || EXPORT_META.excel;
      downloadBlob(
        new Blob([blob], { type: meta.mime }),
        `emploi_du_temps_${year}.${meta.ext}`,
      );
    } catch {
      setError(t('exams.exportFailed'));
    } finally {
      setExportBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('common.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/exams" className="p-2 bg-white rounded-full shadow-sm text-gray-500">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{t('exams.timetableTitle')}</h1>
            <p className="text-sm text-gray-500">{t('exams.timetableLede')}</p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {canWrite ? (
            <>
              <ImportExcelButton
                label={t('common.importExcel')}
                importingLabel={t('common.importing')}
                templateLabel={t('common.importTemplate')}
                onImport={async (file) => {
                  try {
                    const result = await importEdtFile(file);
                    alert(formatImportResultMessage(result, t));
                    if (classeId) {
                      const data = await fetchEmploiDuTemps({
                        classe: classeId,
                        annee: schoolYear,
                      });
                      setSlots(Array.isArray(data) ? data : data?.results || []);
                    }
                  } catch (err) {
                    const data = err?.response?.data;
                    alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
                  }
                }}
                onDownloadTemplate={async () => {
                  const blob = await downloadEdtTemplate();
                  downloadBlob(blob, 'template_import_edt.xlsx');
                }}
              />
              <button
                type="button"
                onClick={() => openForm(0)}
                className="inline-flex items-center px-4 py-2 rounded-lg bg-primary text-white text-sm font-medium shadow-sm hover:bg-primary-hover"
              >
                <Plus className="w-4 h-4 mr-2" /> {t('exams.addSlot')}
              </button>
            </>
          ) : null}
          <ExportMenu
            label={exportBusy ? t('exams.exporting') : t('exams.exportTimetable')}
            exporting={exportBusy}
            onExport={handleExport}
            options={[
              { id: 'excel', label: t('students.exportExcel') },
              { id: 'pdf', label: t('students.exportPdf') },
              { id: 'word', label: t('students.exportWord') },
            ]}
          />
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="glass-light p-4 rounded-xl flex flex-wrap gap-4 items-end">
        <div>
          <label className="block text-sm font-medium mb-1">{t('common.class')}</label>
          <select
            value={classeId}
            onChange={(e) => setClasseId(e.target.value)}
            className="px-3 py-2 border rounded-lg text-sm bg-white min-w-[10rem]"
          >
            {classes.length === 0 ? <option value="">{t('exams.noClasses')}</option> : null}
            {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {DAY_KEYS.map((key, idx) => (
          <div key={key} className="glass-light rounded-xl p-3 min-h-[180px]">
            <div className="flex items-center justify-between mb-3">
              <p className="text-xs font-bold uppercase text-gray-500">{t(`exams.days.${key}`)}</p>
              {canWrite && classeId ? (
                <button
                  type="button"
                  onClick={() => openForm(idx)}
                  className="text-primary hover:bg-primary/10 rounded p-0.5"
                  title={t('exams.addSlot')}
                  aria-label={t('exams.addSlot')}
                >
                  <Plus className="w-3.5 h-3.5" />
                </button>
              ) : null}
            </div>
            <div className="space-y-2">
              {(byDay[idx] || []).map((s) => (
                <div key={s.id} className="rounded-lg border border-primary/20 bg-primary/5 p-2 text-xs group relative">
                  <p className="font-semibold text-gray-900">{s.matiere_nom}</p>
                  <p className="text-gray-500">{s.enseignant_nom || t('common.notAssigned')}</p>
                  <p className="text-gray-500">
                    {String(s.heure_debut).slice(0, 5)}–{String(s.heure_fin).slice(0, 5)}
                    {s.salle_nom ? ` · ${s.salle_nom}` : ''}
                  </p>
                  {canWrite ? (
                    <button
                      type="button"
                      onClick={() => handleDelete(s.id)}
                      className="absolute top-1 right-1 opacity-0 group-hover:opacity-100 p-0.5 text-rose-500 hover:bg-rose-50 rounded"
                      aria-label={t('common.delete')}
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  ) : null}
                </div>
              ))}
              {(byDay[idx] || []).length === 0 && (
                <p className="text-xs text-gray-400">{t('exams.noSlots')}</p>
              )}
            </div>
          </div>
        ))}
      </div>

      {showForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('exams.addSlot')}</h2>
              <button type="button" onClick={() => setShowForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.class')}</label>
                <select required value={form.classe} onChange={(e) => setForm((f) => ({ ...f, classe: e.target.value, matiere: '' }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.subject')}</label>
                <select required value={form.matiere} onChange={(e) => setForm((f) => ({ ...f, matiere: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {matieresForClasse.map((m) => <option key={m.id} value={m.id}>{m.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.teacher')}</label>
                <select value={form.enseignant} onChange={(e) => setForm((f) => ({ ...f, enseignant: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.notAssigned')}</option>
                  {teachers.map((u) => <option key={u.id} value={u.id}>{teacherLabel(u)}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('exams.day')}</label>
                <select value={form.jour} onChange={(e) => setForm((f) => ({ ...f, jour: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  {DAY_KEYS.map((k, i) => (
                    <option key={k} value={i}>{t(`exams.days.${k}`)}</option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.startTime')}</label>
                  <input required type="time" value={form.heure_debut} onChange={(e) => setForm((f) => ({ ...f, heure_debut: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.endTime')}</label>
                  <input required type="time" value={form.heure_fin} onChange={(e) => setForm((f) => ({ ...f, heure_fin: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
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
    </div>
  );
};

export default ExamCalendar;
