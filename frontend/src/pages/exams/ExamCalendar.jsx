import Select from '../../components/Select';
import React, { useEffect, useMemo, useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Calendar,
  Clock,
  Download,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  Loader2,
  MapPin,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
  User,
  Users,
  X,
} from 'lucide-react';
import { fetchClassesList } from '../../services/classesService';
import { fetchMatieres, fetchSchoolAcademicYears } from '../../services/academicService';
import { fetchSchoolUsers } from '../../services/authService';
import {
  createEmploiDuTemps,
  deleteEmploiDuTemps,
  exportEmploiDuTemps,
  fetchEmploiDuTemps,
  updateEmploiDuTemps,
} from '../../services/examsService';
import { useAuth } from '../../context/AuthContext';
import { downloadBlob } from '../../utils/format';
import ExportMenu from '../../components/ExportMenu';
import { InlineLoader } from '../../components/Loading';

const DAY_KEYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat'];

const EXPORT_META = {
  excel: { ext: 'xlsx', mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
  pdf: { ext: 'pdf', mime: 'application/pdf' },
  word: { ext: 'docx', mime: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' },
};

const EMPTY_SLOT = {
  id: null,
  classe: '',
  matiere: '',
  enseignant: '',
  jour: '0',
  heure_debut: '08:00',
  heure_fin: '09:00',
};

const toTimeInput = (value) => {
  if (!value) return '08:00';
  const s = String(value);
  return s.length >= 5 ? s.slice(0, 5) : s;
};

const SUBJECT_COLORS = [
  'border-blue-200 bg-blue-50/60 text-blue-900',
  'border-emerald-200 bg-emerald-50/60 text-emerald-900',
  'border-purple-200 bg-purple-50/60 text-purple-900',
  'border-amber-200 bg-amber-50/60 text-amber-900',
  'border-indigo-200 bg-indigo-50/60 text-indigo-900',
  'border-rose-200 bg-rose-50/60 text-rose-900',
  'border-teal-200 bg-teal-50/60 text-teal-900',
];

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
  const [dayDetail, setDayDetail] = useState(null);
  const [form, setForm] = useState(EMPTY_SLOT);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState('');
  const [exportBusy, setExportBusy] = useState(false);

  const selectedClassName = useMemo(
    () => classes.find((c) => String(c.id) === String(classeId || form.classe))?.nom || '',
    [classes, classeId, form.classe],
  );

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
  }, [t, canWrite, classeId, patchActiveSchool, activeSchool?.current_year]);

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

  const openForm = (jour = 0, slot = null) => {
    if (slot) {
      setForm({
        id: slot.id,
        classe: String(slot.classe || classeId || ''),
        matiere: String(slot.matiere || ''),
        enseignant: slot.enseignant ? String(slot.enseignant) : '',
        jour: String(slot.jour ?? jour),
        heure_debut: toTimeInput(slot.heure_debut),
        heure_fin: toTimeInput(slot.heure_fin),
      });
    } else {
      setForm({
        ...EMPTY_SLOT,
        classe: classeId || '',
        jour: String(jour),
      });
    }
    setFormError('');
    setShowForm(true);
  };

  const openDayDetail = (idx) => {
    setDayDetail(idx);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFormError('');
    const payload = {
      classe: Number(form.classe),
      matiere: Number(form.matiere),
      enseignant: form.enseignant ? Number(form.enseignant) : null,
      salle: null,
      jour: Number(form.jour),
      heure_debut: form.heure_debut.length === 5 ? `${form.heure_debut}:00` : form.heure_debut,
      heure_fin: form.heure_fin.length === 5 ? `${form.heure_fin}:00` : form.heure_fin,
      annee_scolaire: schoolYear || activeSchool?.current_year || '',
      is_active: true,
    };
    try {
      if (form.id) {
        await updateEmploiDuTemps(form.id, payload);
      } else {
        await createEmploiDuTemps(payload);
      }
      setShowForm(false);
      if (String(form.classe) !== String(classeId)) {
        setClasseId(String(form.classe));
      } else {
        await loadSlots();
      }
    } catch (err) {
      const data = err?.response?.data;
      const conflicts = Array.isArray(data?.conflicts) ? data.conflicts : [];
      let localizedMsg = null;
      if (conflicts.length > 0) {
        const c = conflicts[0];
        if (c.code === 'CLASS_BUSY' || c.type === 'classe') {
          const cName = c.classe || classes.find((cl) => String(cl.id) === String(form.classe))?.nom || '';
          localizedMsg = t('exams.conflictClassBusy', { className: cName, defaultValue: c.message });
        } else if (c.code === 'TEACHER_BUSY' || c.type === 'enseignant') {
          localizedMsg = t('exams.conflictTeacherBusy', {
            className: c.classe || '',
            subject: c.matiere || '',
            defaultValue: c.message,
          });
        }
      }
      setFormError(
        localizedMsg
        || data?.non_field_errors?.[0]
        || data?.detail
        || data?.error
        || (typeof data === 'object' ? Object.values(data).flat?.()?.[0] : null)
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
        <InlineLoader label={t('common.loading')} />
      </div>
    );
  }

  const renderSlotCard = (s, compact = false) => {
    const colorIdx = (s.matiere || s.id || 0) % SUBJECT_COLORS.length;
    const colorClass = SUBJECT_COLORS[colorIdx];

    return (
      <div
        key={s.id}
        className={`rounded-xl border p-2.5 text-xs group relative shadow-2xs transition-all ${colorClass} ${
          canWrite ? 'cursor-pointer hover:shadow-md hover:scale-[1.01]' : ''
        }`}
        onClick={() => canWrite && openForm(s.jour, s)}
        onKeyDown={(e) => {
          if (canWrite && (e.key === 'Enter' || e.key === ' ')) openForm(s.jour, s);
        }}
        role={canWrite ? 'button' : undefined}
        tabIndex={canWrite ? 0 : undefined}
      >
        <p className="font-bold text-slate-900 line-clamp-1">{s.matiere_nom}</p>
        <div className="flex items-center gap-1.5 text-slate-600 font-medium mt-1">
          <Clock size={11} className="shrink-0 text-slate-400" />
          <span>{toTimeInput(s.heure_debut)} – {toTimeInput(s.heure_fin)}</span>
        </div>
        <p className="text-[11px] text-slate-500 mt-1 line-clamp-1">
          {s.enseignant_nom || t('common.notAssigned')}
        </p>

        {canWrite && !compact ? (
          <div className="absolute top-1.5 right-1.5 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity bg-white/90 rounded-lg p-0.5 shadow-sm">
            <button
              type="button"
              onClick={(e) => { e.stopPropagation(); openForm(s.jour, s); }}
              className="p-1 text-primary hover:bg-primary/10 rounded"
              aria-label={t('common.edit')}
            >
              <Pencil className="w-3 h-3" />
            </button>
            <button
              type="button"
              onClick={(e) => { e.stopPropagation(); handleDelete(s.id); }}
              className="p-1 text-rose-500 hover:bg-rose-50 rounded"
              aria-label={t('common.delete')}
            >
              <Trash2 className="w-3 h-3" />
            </button>
          </div>
        ) : null}
      </div>
    );
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* ── En-tête Pro SaaS ─────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-50 border border-blue-200/60 text-[11px] font-semibold text-blue-700 tracking-wide uppercase mb-1">
            <Calendar className="w-3 h-3" />
            {t('exams.timetableBadge', { defaultValue: 'Planification Académique & Grille Hebdomadaire' })}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('exams.timetableTitle')}
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">{t('exams.timetableLede')}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {canWrite ? (
            <button
              type="button"
              onClick={() => openForm(0)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary-hover shadow-sm shadow-primary/20 transition-all"
            >
              <Plus className="w-4 h-4" /> {t('exams.addSlot')}
            </button>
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

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      )}

      {/* ── Sélecteur de classe & Salle de rattachement ──────────────── */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-sm flex flex-wrap gap-4 items-center justify-between">
        <div className="flex flex-wrap items-center gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
              {t('common.class')}
            </label>
            <Select
              value={classeId}
              onChange={(e) => setClasseId(e.target.value)}
              className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-800 min-w-[12rem] focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              {classes.length === 0 ? <option value="">{t('exams.noClasses')}</option> : null}
              {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
            </Select>
          </div>
          {selectedClassName && (
            <div className="pt-4 text-xs text-slate-500 flex items-center gap-1.5">
              <MapPin size={14} className="text-primary" />
              <span>{t('exams.roomIsClass', { name: selectedClassName })}</span>
            </div>
          )}
        </div>

        <div className="text-xs text-slate-400 font-medium">
          {slots.length} {t('exams.slotsScheduled', { defaultValue: 'créneau(x) programmé(s)' })}
        </div>
      </div>

      {/* ── Grille de la semaine (Lundi - Samedi) ─────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3.5">
        {DAY_KEYS.map((key, idx) => {
          const daySlots = byDay[idx] || [];
          return (
            <div
              key={key}
              className="bg-white border border-slate-200/90 rounded-2xl p-3.5 min-h-[220px] shadow-sm flex flex-col justify-between hover:border-slate-300 transition-colors"
            >
              <div>
                <div className="flex items-center justify-between pb-2 mb-3 border-b border-slate-100">
                  <p className="text-xs font-extrabold uppercase tracking-wider text-slate-700">
                    {t(`exams.days.${key}`)}
                  </p>
                  <div className="flex items-center gap-1">
                    <span className="text-[10px] font-bold text-slate-400 bg-slate-100 px-1.5 py-0.5 rounded-full">
                      {daySlots.length}
                    </span>
                    {canWrite && classeId ? (
                      <button
                        type="button"
                        onClick={() => openForm(idx)}
                        className="text-primary hover:bg-primary/10 rounded-lg p-1 transition-colors"
                        title={t('exams.addSlot')}
                        aria-label={t('exams.addSlot')}
                      >
                        <Plus className="w-3.5 h-3.5" />
                      </button>
                    ) : null}
                  </div>
                </div>

                <div className="space-y-2">
                  {daySlots.map((s) => renderSlotCard(s))}
                  {daySlots.length === 0 && (
                    <div className="py-8 text-center text-[11px] text-slate-300">
                      {t('exams.noSlots')}
                    </div>
                  )}
                </div>
              </div>

              {daySlots.length > 3 && (
                <button
                  type="button"
                  onClick={() => openDayDetail(idx)}
                  className="mt-2 text-[11px] font-semibold text-primary hover:underline text-center w-full"
                >
                  Voir tous ({daySlots.length})
                </button>
              )}
            </div>
          );
        })}
      </div>

      {/* ── Modal détail journée ─────────────────────────────────────── */}
      {dayDetail !== null ? (
        <div className="fixed inset-0 z-[10035] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs" onClick={() => setDayDetail(null)}>
          <div className="w-full max-w-lg rounded-2xl bg-white shadow-xl border border-slate-200 p-6 max-h-[85vh] overflow-y-auto" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100">
              <div>
                <h2 className="text-base font-bold text-slate-900">{t(`exams.days.${DAY_KEYS[dayDetail]}`)}</h2>
                <p className="text-xs text-slate-500">{selectedClassName}</p>
              </div>
              <button type="button" onClick={() => setDayDetail(null)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-2.5 mb-4">
              {(byDay[dayDetail] || []).length === 0 ? (
                <p className="text-sm text-slate-400 py-6 text-center">{t('exams.noSlots')}</p>
              ) : (
                (byDay[dayDetail] || []).map((s) => renderSlotCard(s, true))
              )}
            </div>
            {canWrite ? (
              <button
                type="button"
                onClick={() => { setDayDetail(null); openForm(dayDetail); }}
                className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-semibold hover:bg-primary-hover shadow-sm transition-all"
              >
                <Plus className="w-4 h-4" /> {t('exams.addSlot')}
              </button>
            ) : null}
          </div>
        </div>
      ) : null}

      {/* ── Modal Ajouter / Modifier un créneau ──────────────────────── */}
      {showForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs" onClick={() => setShowForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-6" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100">
              <h2 className="text-base font-bold text-slate-900">
                {form.id ? t('exams.editSlot') : t('exams.addSlot')}
              </h2>
              <button type="button" onClick={() => setShowForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-700">{formError}</div> : null}
            <form onSubmit={handleSave} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.class')}</label>
                <Select required value={form.classe} onChange={(e) => setForm((f) => ({ ...f, classe: e.target.value, matiere: '' }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  <option value="">{t('common.select')}</option>
                  {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
                </Select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.subject')}</label>
                <Select required value={form.matiere} onChange={(e) => setForm((f) => ({ ...f, matiere: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  <option value="">{t('common.select')}</option>
                  {matieresForClasse.map((m) => (
                    <option key={m.id} value={m.id}>{m.nom} {m.code ? `(${m.code})` : ''}</option>
                  ))}
                </Select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.teacher')}</label>
                <Select value={form.enseignant} onChange={(e) => setForm((f) => ({ ...f, enseignant: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  <option value="">{t('common.notAssigned')}</option>
                  {teachers.map((u) => (
                    <option key={u.id} value={u.id}>{teacherLabel(u)}</option>
                  ))}
                </Select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.day', 'Day')}</label>
                <Select value={form.jour} onChange={(e) => setForm((f) => ({ ...f, jour: e.target.value }))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
                  {DAY_KEYS.map((k, i) => (
                    <option key={k} value={String(i)}>{t(`exams.days.${k}`)}</option>
                  ))}
                </Select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.startTime')}</label>
                  <input
                    required
                    type="time"
                    value={form.heure_debut}
                    onChange={(e) => setForm((f) => ({ ...f, heure_debut: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.endTime')}</label>
                  <input
                    required
                    type="time"
                    value={form.heure_fin}
                    onChange={(e) => setForm((f) => ({ ...f, heure_fin: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  {t('common.cancel')}
                </button>
                <button
                  type="submit"
                  disabled={busy}
                  className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm disabled:opacity-50"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : t('common.save')}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default ExamCalendar;
