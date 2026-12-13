import Select from '../../components/Select';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  Award,
  Check,
  CheckCircle2,
  FileCheck,
  FileSpreadsheet,
  GraduationCap,
  HelpCircle,
  Loader2,
  Save,
  Search,
  Sparkles,
  TrendingUp,
  X,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { fetchClassesList, fetchStudentsList } from '../../services/classesService';
import {
  bulkSaveNotes,
  fetchMatieres,
  fetchNotes,
  fetchPeriodes,
} from '../../services/academicService';
import { localizedMatiereName } from '../../utils/localizedLabel';
import { InlineLoader } from '../../components/Loading';

const GradesEntry = () => {
  const { t, i18n } = useTranslation();
  const [classes, setClasses] = useState([]);
  const [matieres, setMatieres] = useState([]);
  const [periodes, setPeriodes] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [matiereId, setMatiereId] = useState('');
  const [periodeId, setPeriodeId] = useState('');
  const [grades, setGrades] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [isSaved, setIsSaved] = useState(false);
  const [error, setError] = useState('');
  const [hasChanges, setHasChanges] = useState(false);

  const inputRefs = useRef({});

  useEffect(() => {
    Promise.all([fetchClassesList({ active: true }), fetchPeriodes({ type_periode: 'sequence' })])
      .then(([cls, per]) => {
        const classList = Array.isArray(cls) ? cls : cls.results || [];
        const periodeList = Array.isArray(per) ? per : per.results || [];
        setClasses(classList);
        setPeriodes(periodeList);
        if (classList[0]) setClasseId(String(classList[0].id));
        if (periodeList[0]) setPeriodeId(String(periodeList[0].id));
      })
      .catch(() => setError(t('academics.loadClassesPeriodsFailed')));
  }, [t]);

  useEffect(() => {
    if (!classeId) return;
    fetchMatieres({ classe: classeId })
      .then((data) => {
        const list = Array.isArray(data) ? data : data.results || [];
        setMatieres(list);
        setMatiereId(list[0] ? String(list[0].id) : '');
      })
      .catch(() => setMatieres([]));
  }, [classeId]);

  const loadGrid = async () => {
    if (!classeId || !matiereId || !periodeId) return;
    setLoading(true);
    setError('');
    setIsSaved(false);
    setHasChanges(false);
    try {
      const [studentsData, notesData] = await Promise.all([
        fetchStudentsList({ classe: classeId, page_size: 200, active: true }),
        fetchNotes({ matiere: matiereId, periode: periodeId }),
      ]);
      const notes = Array.isArray(notesData) ? notesData : notesData.results || [];
      const byStudent = new Map(notes.map((n) => [n.student, n]));
      setGrades(
        (studentsData.results || []).map((s) => ({
          id: s.id,
          matricule: s.matricule,
          name: s.nom_complet,
          note: byStudent.get(s.id)?.note ?? '',
          note_max: byStudent.get(s.id)?.note_max ?? 20,
          appreciation: byStudent.get(s.id)?.appreciation || '',
        }))
      );
    } catch {
      setError(t('academics.loadGridFailed'));
      setGrades([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (classeId && matiereId && periodeId) loadGrid();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId, matiereId, periodeId]);

  const handleGradeChange = (id, value) => {
    let numValue = value === '' ? '' : parseFloat(value);
    if (value !== '' && Number.isNaN(numValue)) return;
    if (typeof numValue === 'number') {
      if (numValue > 20) numValue = 20;
      if (numValue < 0) numValue = 0;
    }
    setGrades((prev) => prev.map((g) => (g.id === id ? { ...g, note: numValue } : g)));
    setIsSaved(false);
    setHasChanges(true);
  };

  const handleAppreciationChange = (id, text) => {
    setGrades((prev) => prev.map((g) => (g.id === id ? { ...g, appreciation: text } : g)));
    setIsSaved(false);
    setHasChanges(true);
  };

  const handleKeyDown = (e, index) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      const nextIndex = index + 1;
      const nextInput = inputRefs.current[nextIndex];
      if (nextInput) {
        nextInput.focus();
        nextInput.select();
      }
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setError('');
    try {
      const payload = {
        matiere_id: Number(matiereId),
        periode_id: Number(periodeId),
        notes: grades
          .filter((g) => g.note !== '' && g.note !== null && g.note !== undefined)
          .map((g) => ({
            student_id: g.id,
            note: Number(g.note),
            note_max: Number(g.note_max) || 20,
            appreciation: g.appreciation || '',
          })),
      };
      if (payload.notes.length === 0) {
        setError(t('students.noNotesToSave'));
        return;
      }
      const result = await bulkSaveNotes(payload);
      setIsSaved(true);
      setHasChanges(false);
      if (result.errors?.length) {
        setError(t('students.notesSavedPartial', { saved: result.saved, errors: result.errors.length }));
      }
      setTimeout(() => setIsSaved(false), 2500);
      await loadGrid();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  // Calculs statistiques en temps réel sur la saisie courante
  const stats = useMemo(() => {
    const validGrades = grades
      .map((g) => (g.note !== '' && g.note !== null ? Number(g.note) : null))
      .filter((n) => n !== null);
    const count = validGrades.length;
    const total = grades.length;
    if (count === 0) {
      return { count: 0, total, avg: '—', max: '—', min: '—', passRate: 0 };
    }
    const sum = validGrades.reduce((a, b) => a + b, 0);
    const avg = (sum / count).toFixed(2);
    const max = Math.max(...validGrades).toFixed(1);
    const min = Math.min(...validGrades).toFixed(1);
    const passing = validGrades.filter((n) => n >= 10).length;
    const passRate = Math.round((passing / count) * 100);
    return { count, total, avg, max, min, passRate };
  }, [grades]);

  const filteredGrades = useMemo(() => {
    if (!search.trim()) return grades;
    const q = search.trim().toLowerCase();
    return grades.filter((g) => `${g.name} ${g.matricule}`.toLowerCase().includes(q));
  }, [grades, search]);

  const activeMatiere = matieres.find((m) => String(m.id) === String(matiereId));

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-16">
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
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-50 border border-blue-200/60 text-[11px] font-semibold text-blue-700 tracking-wide uppercase mb-1">
              <GraduationCap className="w-3 h-3" />
              Saisie & Pointage Pédagogique
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              {t('academics.gradesPageTitle')}
            </h1>
          </div>
        </div>

        {/* Bouton d'enregistrement avec alerte changements non enregistrés */}
        <div className="flex items-center gap-3">
          {hasChanges && (
            <span className="hidden sm:inline-flex items-center gap-1.5 text-xs text-amber-600 bg-amber-50 px-2.5 py-1 rounded-full border border-amber-200/60">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-ping" />
              Modifications non enregistrées
            </span>
          )}
          <button
            type="button"
            onClick={handleSave}
            disabled={saving || grades.length === 0}
            className={`inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-semibold shadow-sm transition-all disabled:opacity-50 ${
              isSaved
                ? 'bg-emerald-600 text-white'
                : 'bg-primary text-white hover:bg-primary-hover shadow-primary/20'
            }`}
          >
            {saving ? (
              <Loader2 className="w-4 h-4 mr-1 animate-spin" />
            ) : isSaved ? (
              <Check className="w-4 h-4 mr-1" />
            ) : (
              <Save className="w-4 h-4 mr-1" />
            )}
            {isSaved ? t('academics.savedSuccess') : t('academics.saveGrades')}
          </button>
        </div>
      </div>

      {error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      ) : null}

      {/* ── Métriques en direct de la classe & matière ──────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3.5">
        <div className="rounded-2xl border border-slate-200/90 bg-white p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Notes Saisies</p>
          <p className="text-2xl font-extrabold text-slate-900 mt-0.5">
            {stats.count} <span className="text-xs font-normal text-slate-400">/ {stats.total}</span>
          </p>
        </div>
        <div className="rounded-2xl border border-blue-200 bg-blue-50/40 p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-blue-700">Moyenne Classe</p>
          <p className="text-2xl font-extrabold text-blue-700 mt-0.5">
            {stats.avg} {stats.avg !== '—' && <span className="text-xs font-normal">/20</span>}
          </p>
        </div>
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50/40 p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700">Note Maximale</p>
          <p className="text-2xl font-extrabold text-emerald-700 mt-0.5">
            {stats.max} {stats.max !== '—' && <span className="text-xs font-normal">/20</span>}
          </p>
        </div>
        <div className="rounded-2xl border border-rose-200 bg-rose-50/40 p-3.5 shadow-2xs">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-rose-700">Note Minimale</p>
          <p className="text-2xl font-extrabold text-rose-700 mt-0.5">
            {stats.min} {stats.min !== '—' && <span className="text-xs font-normal">/20</span>}
          </p>
        </div>
        <div className="rounded-2xl border border-indigo-200 bg-indigo-50/40 p-3.5 shadow-2xs col-span-2 sm:col-span-1">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-indigo-700">Réussite (≥ 10)</p>
          <p className="text-2xl font-extrabold text-indigo-700 mt-0.5">{stats.passRate}%</p>
        </div>
      </div>

      {/* ── Barre de Filtres de Saisie ───────────────────────────────── */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">
              {t('common.class')}
            </label>
            <Select
              value={classeId}
              onChange={(e) => setClasseId(e.target.value)}
              className="w-full px-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              {classes.map((c) => (
                <option key={c.id} value={c.id}>{c.nom}</option>
              ))}
            </Select>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide">
                {t('common.subject')}
              </label>
              {activeMatiere?.coefficient && (
                <span className="text-[11px] font-bold text-primary bg-primary/10 px-2 py-0.5 rounded-full">
                  Coef {activeMatiere.coefficient}
                </span>
              )}
            </div>
            <Select
              value={matiereId}
              onChange={(e) => setMatiereId(e.target.value)}
              className="w-full px-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              {matieres.map((m) => (
                <option key={m.id} value={m.id}>
                  {localizedMatiereName(m, i18n.language)} {m.code ? `(${m.code})` : ''}
                </option>
              ))}
            </Select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">
              {t('common.period')}
            </label>
            <Select
              value={periodeId}
              onChange={(e) => setPeriodeId(e.target.value)}
              className="w-full px-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              {periodes.map((p) => (
                <option key={p.id} value={p.id}>{p.nom_display || p.nom}</option>
              ))}
            </Select>
          </div>
        </div>

        {/* Recherche rapide par élève */}
        <div className="relative pt-2 border-t border-slate-100">
          <Search className="absolute left-3 top-4.5 text-slate-400" size={15} />
          <input
            className="w-full pl-9 pr-8 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-primary/20"
            placeholder="Filtrer un élève par nom, prénom ou matricule..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {search && (
            <button
              type="button"
              onClick={() => setSearch('')}
              className="absolute right-3 top-4.5 text-slate-400 hover:text-slate-600"
            >
              <X size={14} />
            </button>
          )}
        </div>
      </div>

      {/* ── Grille de Saisie des Notes ───────────────────────────────── */}
      <div className="bg-white border border-slate-200/90 rounded-2xl overflow-hidden shadow-sm">
        <div className="px-5 py-3.5 bg-slate-50 border-b border-slate-200/80 flex items-center justify-between text-xs font-bold text-slate-500 uppercase tracking-wider">
          <div className="flex items-center gap-3">
            <span className="w-6 text-right">#</span>
            <span>{t('common.student')}</span>
          </div>
          <div className="flex items-center gap-6">
            <span className="hidden sm:inline-block">Appréciation / Observation</span>
            <span className="w-28 text-center">{t('academics.gradeOutOf20')}</span>
          </div>
        </div>

        {loading ? (
          <div className="py-20 flex justify-center items-center">
            <InlineLoader label={t('common.loading')} />
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {filteredGrades.map((g, idx) => {
              const num = g.note !== '' && g.note !== null ? Number(g.note) : null;
              const isGood = num !== null && num >= 12;
              const isAverage = num !== null && num >= 10 && num < 12;
              const isFailing = num !== null && num < 10;

              return (
                <div
                  key={g.id}
                  className="px-5 py-3 flex items-center justify-between gap-4 hover:bg-slate-50/80 transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="text-xs font-mono text-slate-300 w-6 text-right shrink-0">
                      {idx + 1}
                    </span>
                    <div className="w-9 h-9 rounded-full bg-slate-100 text-slate-700 font-bold text-xs flex items-center justify-center shrink-0">
                      {(g.name?.[0] || 'E').toUpperCase()}
                    </div>
                    <div className="truncate">
                      <p className="text-sm font-bold text-slate-900 leading-tight truncate">{g.name}</p>
                      <span className="text-[11px] text-slate-400 font-mono mt-0.5 block">{g.matricule}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    {/* Appréciation rapide */}
                    <input
                      type="text"
                      placeholder="Appréciation..."
                      value={g.appreciation || ''}
                      onChange={(e) => handleAppreciationChange(g.id, e.target.value)}
                      className="hidden sm:block w-48 lg:w-64 px-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-xl text-slate-700 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-primary/20"
                    />

                    {/* Champ Note sur 20 avec feedback couleur dynamique */}
                    <div className="relative flex items-center">
                      <input
                        ref={(el) => { inputRefs.current[idx] = el; }}
                        type="number"
                        min="0"
                        max="20"
                        step="0.25"
                        placeholder="—"
                        value={g.note}
                        onChange={(e) => handleGradeChange(g.id, e.target.value)}
                        onKeyDown={(e) => handleKeyDown(e, idx)}
                        className={`w-24 px-3 py-2 text-center font-bold text-sm rounded-xl border-2 transition-all focus:outline-none focus:ring-2 focus:ring-primary/20 ${
                          isGood
                            ? 'bg-emerald-50 border-emerald-400 text-emerald-800'
                            : isAverage
                            ? 'bg-amber-50 border-amber-400 text-amber-800'
                            : isFailing
                            ? 'bg-rose-50 border-rose-400 text-rose-800'
                            : 'bg-white border-slate-200 text-slate-800'
                        }`}
                      />
                      <span className="text-xs text-slate-400 font-bold ml-1.5">/20</span>
                    </div>
                  </div>
                </div>
              );
            })}

            {filteredGrades.length === 0 && (
              <div className="py-16 text-center text-slate-400 text-sm">
                Aucun élève trouvé pour cette classe.
              </div>
            )}
          </div>
        )}
      </div>

      <div className="flex items-center justify-between text-xs text-slate-400 px-2">
        <p>{t('academics.gradesNote')}</p>
        <p className="hidden sm:block">Astuce : appuyez sur <kbd className="px-1.5 py-0.5 rounded bg-slate-100 border border-slate-300 font-mono text-[10px]">Entrée</kbd> pour passer à l&apos;élève suivant.</p>
      </div>
    </div>
  );
};

export default GradesEntry;
