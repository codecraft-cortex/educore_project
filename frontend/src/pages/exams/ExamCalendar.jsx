import React, { useEffect, useMemo, useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { Loader2, Plus, Trash2, X, Pencil } from 'lucide-react';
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
      const conflictMsg = Array.isArray(data?.conflicts)
        ? data.conflicts[0]?.message
        : null;
      setFormError(
        data?.non_field_errors?.[0]
        || conflictMsg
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
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('common.loading')}
      </div>
    );
  }

  const renderSlotCard = (s, compact = false) => (
    <div
      key={s.id}
      className={`rounded-lg border border-primary/20 bg-primary/5 p-2 text-xs group relative ${canWrite ? 'cursor-pointer hover:border-primary/40' : ''}`}
      onClick={() => canWrite && openForm(s.jour, s)}
      onKeyDown={(e) => {
        if (canWrite && (e.key === 'Enter' || e.key === ' ')) openForm(s.jour, s);
      }}
      role={canWrite ? 'button' : undefined}
      tabIndex={canWrite ? 0 : undefined}
    >
      <p className="font-semibold text-gray-900">{s.matiere_nom}</p>
      <p className="text-gray-500">{s.enseignant_nom || t('common.notAssigned')}</p>
      <p className="text-gray-500">
        {toTimeInput(s.heure_debut)}–{toTimeInput(s.heure_fin)}
        {' · '}
        {s.salle_nom || selectedClassName || s.classe_nom}
      </p>
      {canWrite && !compact ? (
        <div className="absolute top-1 right-1 flex gap-0.5 opacity-0 group-hover:opacity-100">
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); openForm(s.jour, s); }}
            className="p-0.5 text-primary hover:bg-primary/10 rounded"
            aria-label={t('common.edit')}
          >
            <Pencil className="w-3 h-3" />
          </button>
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); handleDelete(s.id); }}
            className="p-0.5 text-rose-500 hover:bg-rose-50 rounded"
            aria-label={t('common.delete')}
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      ) : null}
    </div>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('exams.timetableTitle')}</h1>
          <p className="text-sm text-gray-500">{t('exams.timetableLede')}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {canWrite ? (
            <button
              type="button"
              onClick={() => openForm(0)}
              className="inline-flex items-center px-4 py-2 rounded-lg bg-primary text-white text-sm font-medium shadow-sm hover:bg-primary-hover"
            >
              <Plus className="w-4 h-4 mr-2" /> {t('exams.addSlot')}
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
        {selectedClassName ? (
          <p className="text-sm text-gray-500 pb-2">
            {t('exams.roomIsClass', { name: selectedClassName })}
          </p>
        ) : null}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {DAY_KEYS.map((key, idx) => (
          <div
            key={key}
            className="glass-light rounded-xl p-3 min-h-[180px] cursor-pointer hover:ring-1 hover:ring-primary/30 transition"
            onClick={() => openDayDetail(idx)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') openDayDetail(idx);
            }}
            role="button"
            tabIndex={0}
          >
            <div className="flex items-center justify-between mb-3">
              <p className="text-xs font-bold uppercase text-gray-500">{t(`exams.days.${key}`)}</p>
              {canWrite && classeId ? (
                <button
                  type="button"
                  onClick={(e) => { e.stopPropagation(); openForm(idx); }}
                  className="text-primary hover:bg-primary/10 rounded p-0.5"
                  title={t('exams.addSlot')}
                  aria-label={t('exams.addSlot')}
                >
                  <Plus className="w-3.5 h-3.5" />
                </button>
              ) : null}
            </div>
            <div className="space-y-2" onClick={(e) => e.stopPropagation()}>
              {(byDay[idx] || []).map((s) => renderSlotCard(s))}
              {(byDay[idx] || []).length === 0 && (
                <p className="text-xs text-gray-400">{t('exams.noSlots')}</p>
              )}
            </div>
          </div>
        ))}
      </div>

      {dayDetail !== null ? (
        <div className="fixed inset-0 z-[10035] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setDayDetail(null)}>
          <div className="w-full max-w-lg rounded-2xl bg-white shadow-xl border border-slate-200 p-5 max-h-[80vh] overflow-y-auto" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-lg font-bold text-gray-900">{t(`exams.days.${DAY_KEYS[dayDetail]}`)}</h2>
                <p className="text-sm text-gray-500">{selectedClassName}</p>
              </div>
              <button type="button" onClick={() => setDayDetail(null)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-2 mb-4">
              {(byDay[dayDetail] || []).length === 0 ? (
                <p className="text-sm text-gray-400">{t('exams.noSlots')}</p>
              ) : (
                (byDay[dayDetail] || []).map((s) => renderSlotCard(s, true))
              )}
            </div>
            {canWrite ? (
              <button
                type="button"
                onClick={() => { setDayDetail(null); openForm(dayDetail); }}
                className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium"
              >
                <Plus className="w-4 h-4" /> {t('exams.addSlot')}
              </button>
            ) : null}
          </div>
        </div>
      ) : null}

      {showForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowForm(false)}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">
                {form.id ? t('exams.editSlot') : t('exams.addSlot')}
              </h2>
              <button type="button" onClick={() => setShowForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div> : null}
            <form onSubmit={handleSave} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.class')}</label>
                <select required value={form.classe} onChange={(e) => setForm((f) => ({ ...f, classe: e.target.value, matiere: '' }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('exams.roomLabel')}</label>
                <input
                  type="text"
                  readOnly
                  value={classes.find((c) => String(c.id) === String(form.classe))?.nom || selectedClassName || '—'}
                  className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-gray-700"
                />
                <p className="mt-1 text-[11px] text-slate-400">{t('exams.roomHint')}</p>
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
                  <input required type="time" step="60" value={form.heure_debut} onChange={(e) => setForm((f) => ({ ...f, heure_debut: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.endTime')}</label>
                  <input required type="time" step="60" value={form.heure_fin} onChange={(e) => setForm((f) => ({ ...f, heure_fin: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
                </div>
              </div>
              <p className="text-[11px] text-slate-400">{t('exams.adjacentSlotsHint')}</p>
              <div className="flex gap-2">
                {form.id && canWrite ? (
                  <button
                    type="button"
                    onClick={() => { handleDelete(form.id); setShowForm(false); }}
                    className="flex-1 inline-flex justify-center items-center gap-2 rounded-xl border border-rose-200 text-rose-600 py-2.5 text-sm font-medium hover:bg-rose-50"
                  >
                    <Trash2 className="w-4 h-4" /> {t('common.delete')}
                  </button>
                ) : null}
                <button type="submit" disabled={busy} className="flex-1 inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60">
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  {t('common.save')}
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
