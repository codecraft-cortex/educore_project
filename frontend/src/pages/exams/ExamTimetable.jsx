import Select from '../../components/Select';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Loader2, Plus, Trash2, X } from 'lucide-react';
import {
  createEpreuve,
  deleteEpreuve,
  fetchEpreuves,
  fetchExamSessions,
} from '../../services/examsService';
import { fetchClassesList } from '../../services/classesService';
import { fetchMatieres } from '../../services/academicService';
import { useAuth } from '../../context/AuthContext';
import { dateLocaleFromI18n, formatDate } from '../../utils/format';
import { InlineLoader } from '../../components/Loading';

const EMPTY = {
  session: '',
  classe: '',
  matiere: '',
  date: '',
  heure_debut: '08:00',
  heure_fin: '10:00',
  coefficient: '1',
};

/**
 * Planning des épreuves d'examen (par session / date).
 * Distinct de l'emploi du temps hebdomadaire des cours (`/timetable`).
 */
const ExamTimetable = () => {
  const { t, i18n } = useTranslation();
  const { effectiveRole } = useAuth();
  const canWrite = effectiveRole === 'admin';
  const dateLocale = dateLocaleFromI18n(i18n.language);

  const [sessions, setSessions] = useState([]);
  const [sessionId, setSessionId] = useState('');
  const [epreuves, setEpreuves] = useState([]);
  const [classes, setClasses] = useState([]);
  const [matieres, setMatieres] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState('');

  const loadMeta = useCallback(async () => {
    setLoading(true);
    try {
      const [sess, cls, mats] = await Promise.all([
        fetchExamSessions(),
        fetchClassesList({ active: true }).catch(() => []),
        fetchMatieres().catch(() => []),
      ]);
      const sessionList = Array.isArray(sess) ? sess : sess?.results || [];
      setSessions(sessionList);
      setClasses(Array.isArray(cls) ? cls : cls?.results || []);
      setMatieres(Array.isArray(mats) ? mats : mats?.results || []);
      if (!sessionId && sessionList[0]) setSessionId(String(sessionList[0].id));
      setError('');
    } catch {
      setError(t('errors.loadExams'));
    } finally {
      setLoading(false);
    }
  }, [t, sessionId]);

  useEffect(() => {
    loadMeta();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadEpreuves = useCallback(async () => {
    if (!sessionId) {
      setEpreuves([]);
      return;
    }
    try {
      const data = await fetchEpreuves({ session: sessionId, page_size: 200 });
      setEpreuves(Array.isArray(data) ? data : data?.results || []);
    } catch {
      setEpreuves([]);
    }
  }, [sessionId]);

  useEffect(() => {
    loadEpreuves();
  }, [loadEpreuves]);

  const byDate = useMemo(() => {
    const map = {};
    epreuves.forEach((ep) => {
      const key = ep.date || '—';
      if (!map[key]) map[key] = [];
      map[key].push(ep);
    });
    Object.values(map).forEach((list) => {
      list.sort((a, b) => String(a.heure_debut).localeCompare(String(b.heure_debut)));
    });
    return Object.entries(map).sort(([a], [b]) => a.localeCompare(b));
  }, [epreuves]);

  const matieresForClasse = useMemo(() => {
    if (!form.classe) return [];
    return matieres.filter((m) => String(m.classe) === String(form.classe) || String(m.classe_id) === String(form.classe));
  }, [matieres, form.classe]);

  const openForm = (dateHint = '') => {
    setForm({
      ...EMPTY,
      session: sessionId,
      date: dateHint || '',
    });
    setFormError('');
    setShowForm(true);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFormError('');
    const payload = {
      session: Number(form.session),
      classe: Number(form.classe),
      matiere: Number(form.matiere),
      date: form.date,
      heure_debut: form.heure_debut.length === 5 ? `${form.heure_debut}:00` : form.heure_debut,
      heure_fin: form.heure_fin.length === 5 ? `${form.heure_fin}:00` : form.heure_fin,
      coefficient: Number(form.coefficient) || 1,
    };
    try {
      await createEpreuve(payload);
      setShowForm(false);
      await loadEpreuves();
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

  const handleDelete = async (ep) => {
    if (!canWrite) return;
    if (!window.confirm(t('exams.deleteExamConfirm', { name: ep.matiere_nom || t('exams.defaultExam') }))) return;
    try {
      await deleteEpreuve(ep.id);
      await loadEpreuves();
    } catch {
      setError(t('errors.saveFailed'));
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <InlineLoader label={t('common.loading')} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/exams" className="p-2 bg-white rounded-full shadow-sm text-gray-500" aria-label={t('nav.exams')}>
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{t('exams.calendarTitle')}</h1>
            <p className="text-sm text-gray-500">{t('exams.calendarLede')}</p>
          </div>
        </div>
        {canWrite ? (
          <button
            type="button"
            onClick={() => openForm()}
            disabled={!sessionId}
            className="inline-flex items-center px-4 py-2 rounded-lg bg-primary text-white text-sm font-medium shadow-sm hover:bg-primary-hover disabled:opacity-50"
          >
            <Plus className="w-4 h-4 mr-2" /> {t('exams.createExam')}
          </button>
        ) : null}
      </div>

      {error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      ) : null}

      <div className="glass-light p-4 rounded-xl flex flex-wrap gap-4 items-end">
        <div>
          <label className="block text-sm font-medium mb-1">{t('exams.sessions')}</label>
          <Select
            value={sessionId}
            onChange={(e) => setSessionId(e.target.value)}
            className="px-3 py-2 border rounded-lg text-sm bg-white min-w-[14rem]"
          >
            {sessions.length === 0 ? <option value="">{t('exams.noSessions')}</option> : null}
            {sessions.map((s) => (
              <option key={s.id} value={s.id}>{s.nom}</option>
            ))}
          </Select>
        </div>
      </div>

      {byDate.length === 0 ? (
        <div className="glass-light rounded-xl p-10 text-center text-sm text-gray-500">
          {t('exams.noPapers')}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {byDate.map(([day, list]) => (
            <div key={day} className="glass-light rounded-xl p-4 min-h-[160px]">
              <div className="flex items-center justify-between mb-3">
                <p className="text-sm font-bold text-gray-800">
                  {day === '—' ? t('common.notAssigned') : formatDate(day, dateLocale)}
                </p>
                {canWrite ? (
                  <button
                    type="button"
                    onClick={() => openForm(day === '—' ? '' : day)}
                    className="text-primary hover:bg-primary/10 rounded p-0.5"
                    title={t('exams.createExam')}
                    aria-label={t('exams.createExam')}
                  >
                    <Plus className="w-3.5 h-3.5" />
                  </button>
                ) : null}
              </div>
              <div className="space-y-2">
                {list.map((ep) => (
                  <div key={ep.id} className="rounded-lg border border-amber-200/80 bg-amber-50/50 p-2.5 text-xs group relative">
                    <p className="font-semibold text-gray-900">{ep.matiere_nom || t('exams.defaultExam')}</p>
                    <p className="text-gray-600">{ep.classe_nom}</p>
                    <p className="text-gray-500">
                      {String(ep.heure_debut || '').slice(0, 5)}–{String(ep.heure_fin || '').slice(0, 5)}
                    </p>
                    {canWrite ? (
                      <button
                        type="button"
                        onClick={() => handleDelete(ep)}
                        className="absolute top-1 right-1 opacity-0 group-hover:opacity-100 p-0.5 text-rose-500 hover:bg-rose-50 rounded"
                        aria-label={t('common.delete')}
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    ) : null}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {showForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowForm(false)}>
          <div
            className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('exams.createExam')}</h2>
              <button type="button" onClick={() => setShowForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            {formError ? <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div> : null}
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('exams.sessions')}</label>
                <Select required value={form.session} onChange={(e) => setForm((f) => ({ ...f, session: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {sessions.map((s) => <option key={s.id} value={s.id}>{s.nom}</option>)}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.class')}</label>
                <Select required value={form.classe} onChange={(e) => setForm((f) => ({ ...f, classe: e.target.value, matiere: '' }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.subject')}</label>
                <Select required value={form.matiere} onChange={(e) => setForm((f) => ({ ...f, matiere: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                  <option value="">{t('common.select')}</option>
                  {matieresForClasse.map((m) => <option key={m.id} value={m.id}>{m.nom}</option>)}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.date')}</label>
                <input required type="date" value={form.date} onChange={(e) => setForm((f) => ({ ...f, date: e.target.value }))} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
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

export default ExamTimetable;
