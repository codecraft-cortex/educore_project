import Select from '../../components/Select';
import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { BookOpen, Save, CheckCircle, RefreshCw } from 'lucide-react';
import { fetchSchoolUsers } from '../../services/authService';
import { fetchClassesList } from '../../services/classesService';
import { fetchSchoolProfile } from '../../services/dashboardService';
import {
  fetchSubjectCatalog,
  syncSubjectOffers,
  fetchClasseSubjects,
  syncClasseSubjects,
  updateMatiere,
  assignTeacherBulk,
} from '../../services/subjectService';
import { localizedLabel, localizedMatiereName } from '../../utils/localizedLabel';
import { InlineLoader } from '../../components/Loading';

const CATEGORY_ORDER = [
  'languages', 'sciences', 'humanities', 'arts', 'vocational', 'specialty', 'common',
];

const COEF_OPTIONS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

const SubjectStructureSettings = ({ isAdmin, initialSection = 'offers' }) => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');
  const [subjects, setSubjects] = useState([]);
  const [selected, setSelected] = useState(() => new Set());
  const [classes, setClasses] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [classeSubjects, setClasseSubjects] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [bulkSubjectId, setBulkSubjectId] = useState('');
  const [bulkTeacherIds, setBulkTeacherIds] = useState(() => new Set());
  const [bulkClasseIds, setBulkClasseIds] = useState(() => new Set());
  const [modePaie, setModePaie] = useState('fixe');
  const [section, setSection] = useState(initialSection);
  const [customNom, setCustomNom] = useState('');
  const [customCoef, setCustomCoef] = useState(1);
  const [customTaux, setCustomTaux] = useState('');

  const loadCatalog = async () => {
    setLoading(true);
    setError('');
    try {
      const [catalog, classList, users, school] = await Promise.all([
        fetchSubjectCatalog(),
        fetchClassesList({ active: true }),
        isAdmin ? fetchSchoolUsers() : Promise.resolve([]),
        fetchSchoolProfile().catch(() => null),
      ]);
      setSubjects(catalog.subjects || []);
      setSelected(new Set((catalog.offers || []).map((o) => o.catalog_subject_id)));
      const list = Array.isArray(classList) ? classList : classList?.results ?? [];
      setClasses(list);
      setTeachers((users || []).filter((u) => ['teacher', 'admin'].includes(u.school_role || u.role)));
      if (school?.mode_paie) setModePaie(school.mode_paie);
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCatalog();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const byCategory = useMemo(() => {
    const map = {};
    for (const s of subjects) {
      const cat = s.category || 'common';
      if (!map[cat]) map[cat] = [];
      map[cat].push(s);
    }
    return map;
  }, [subjects]);

  const loadClasse = async (id) => {
    if (!id) {
      setClasseSubjects([]);
      setSuggestions([]);
      return;
    }
    try {
      const data = await fetchClasseSubjects(id);
      setClasseSubjects(data.matieres || data.subjects || data || []);
      setSuggestions(data.suggestions || []);
    } catch {
      setClasseSubjects([]);
      setSuggestions([]);
    }
  };

  const flashSaved = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const handleSaveOffers = async () => {
    if (!isAdmin) return;
    setSaving(true);
    setError('');
    try {
      await syncSubjectOffers([...selected]);
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const handleApplySuggested = async () => {
    if (!isAdmin || !classeId) return;
    setSaving(true);
    setError('');
    try {
      await syncClasseSubjects(classeId, { apply_suggested: true });
      await loadClasse(classeId);
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const handleAddCustomSubject = async () => {
    if (!isAdmin || !classeId || !customNom.trim()) return;
    setSaving(true);
    setError('');
    try {
      await syncClasseSubjects(classeId, {
        custom_subjects: [{
          nom: customNom.trim(),
          coefficient: customCoef,
          ...(customTaux ? { taux_horaire: Number(customTaux) } : {}),
        }],
      });
      setCustomNom('');
      setCustomCoef(1);
      setCustomTaux('');
      await loadClasse(classeId);
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const toggleTeacherOnMatiere = async (matiere, teacherId) => {
    if (!isAdmin) return;
    const assigned = new Set((matiere.enseignants_detail || []).map((u) => u.id));
    (matiere.enseignants || []).forEach((id) => assigned.add(id));
    if (assigned.has(teacherId)) assigned.delete(teacherId);
    else assigned.add(teacherId);
    try {
      const updated = await updateMatiere(matiere.id, { enseignants: [...assigned] });
      setClasseSubjects((prev) => prev.map((m) => (m.id === matiere.id ? { ...m, ...updated } : m)));
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    }
  };

  const patchMatiereField = async (matiere, payload) => {
    if (!isAdmin) return;
    try {
      const updated = await updateMatiere(matiere.id, payload);
      setClasseSubjects((prev) => prev.map((m) => (m.id === matiere.id ? { ...m, ...updated } : m)));
    } catch (err) {
      setError(err?.response?.data?.error || err?.response?.data?.coefficient?.[0] || t('errors.saveFailed'));
    }
  };

  const handleBulkAssign = async () => {
    if (!isAdmin || !bulkSubjectId || bulkTeacherIds.size === 0 || bulkClasseIds.size === 0) return;
    setSaving(true);
    setError('');
    try {
      await assignTeacherBulk({
        enseignant_ids: [...bulkTeacherIds].map(Number),
        catalog_subject_id: Number(bulkSubjectId),
        classe_ids: [...bulkClasseIds],
        mode: 'add',
      });
      if (classeId) await loadClasse(classeId);
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const assignableSubjects = useMemo(() => {
    const offered = subjects.filter((s) => selected.has(s.id));
    if (offered.length > 0) return offered;
    // Fallback: catalogue complet si les offres ne sont pas encore synchronisées
    return subjects;
  }, [subjects, selected]);

  const teacherLabel = (u) => (
    u.first_name || u.last_name
      ? `${u.first_name || ''} ${u.last_name || ''}`.trim()
      : u.username
  );

  const toggleBulkTeacher = (id) => {
    setBulkTeacherIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const toggleBulkClasse = (id) => {
    setBulkClasseIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  if (loading) {
    return <div className="p-6"><InlineLoader label={t('common.loading')} /></div>;
  }

  const sections = [
    { id: 'offers', label: t('subjects.tabOffers') },
    { id: 'classes', label: t('subjects.tabByClass') },
    { id: 'teachers', label: t('subjects.tabTeachers') },
  ];

  return (
    <div className="p-5 md:p-8 space-y-7 max-w-6xl mx-auto pb-14">
      {/* ── En-tête Moderne ────────────────────────────────────────── */}
      <div className="border-b border-slate-200/80 pb-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-blue-50 border border-blue-200/60 text-xs font-semibold text-blue-700 tracking-wide mb-2 uppercase">
            <BookOpen className="w-3.5 h-3.5" />
            {t('subjects.academicStructureBadge', { defaultValue: 'Structure Académique' })}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2.5">
            {t('subjects.title')}
          </h1>
          <p className="text-sm text-slate-500 mt-1 max-w-2xl">{t('settings.subjectsLede')}</p>
          {modePaie === 'horaire' ? (
            <div className="text-xs text-amber-800 mt-3 bg-amber-50/80 border border-amber-200 rounded-xl px-3.5 py-2.5 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-amber-500 flex-shrink-0" />
              {t('subjects.hourlyModeHint')}
            </div>
          ) : (
            <div className="text-xs text-slate-600 mt-3 bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-slate-400 flex-shrink-0" />
              <span>
                {t('subjects.enableHourlyHint')}{' '}
                <Link to="/settings" className="text-blue-600 font-semibold hover:underline">
                  {t('settings.payMode')}
                </Link>
              </span>
            </div>
          )}
        </div>
      </div>

      {/* ── Navigation par Onglets Pilules ────────────────────────── */}
      <div className="inline-flex p-1.5 rounded-2xl bg-slate-100/90 border border-slate-200/80 gap-1.5 shadow-2xs">
        {sections.map((s) => (
          <button
            key={s.id}
            type="button"
            onClick={() => setSection(s.id)}
            className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all ${
              section === s.id
                ? 'bg-white text-blue-600 shadow-sm shadow-slate-900/5'
                : 'text-slate-600 hover:text-slate-900 hover:bg-white/50'
            }`}
          >
            {s.label}
          </button>
        ))}
      </div>

      {error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      ) : null}

      {section === 'offers' ? (
        <section className="space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">{t('settings.subjectsOffersTitle')}</h2>
              <p className="text-xs text-slate-500 mt-0.5">
                {t('settings.subjectsOffersSubtitle', { defaultValue: 'Cochez les matières dispensées dans votre établissement.' })}
              </p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200/60">
              {selected.size} {t('common.activeCount', { defaultValue: 'active(s)' })}
            </span>
          </div>

          {subjects.length === 0 ? (
            <p className="text-sm text-slate-500">{t('settings.subjectsNeedSystem')}</p>
          ) : (
            CATEGORY_ORDER.filter((c) => byCategory[c]?.length).map((cat) => {
              const catSubjects = byCategory[cat];
              const activeCount = catSubjects.filter((s) => selected.has(s.id)).length;
              return (
                <div key={cat} className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-2xs">
                  <div className="px-5 py-3 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-white flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-700">
                      {t(`settings.subjectCat_${cat}`, { defaultValue: cat })}
                    </span>
                    <span className="text-xs text-slate-500 font-medium">
                      {activeCount} / {catSubjects.length}
                    </span>
                  </div>
                  <div className="p-5 flex flex-wrap gap-2.5">
                    {catSubjects.map((s) => {
                      const on = selected.has(s.id);
                      return (
                        <label
                          key={s.id}
                          className={`inline-flex items-center gap-2 text-xs sm:text-sm cursor-pointer rounded-xl px-3.5 py-2 border transition-all select-none ${
                            on
                              ? 'bg-blue-50/90 border-blue-300 text-blue-700 font-bold shadow-2xs'
                              : 'bg-white border-slate-200 text-slate-600 hover:border-slate-300 hover:bg-slate-50/60'
                          } ${!isAdmin ? 'opacity-70 cursor-default' : ''}`}
                        >
                          <input
                            type="checkbox"
                            disabled={!isAdmin}
                            checked={on}
                            onChange={() => {
                              setSelected((prev) => {
                                const next = new Set(prev);
                                if (next.has(s.id)) next.delete(s.id);
                                else next.add(s.id);
                                return next;
                              });
                            }}
                            className="w-4 h-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                          />
                          <span>{localizedLabel(s, lang)}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              );
            })
          )}
          {isAdmin ? (
            <div className="pt-2">
              <button
                type="button"
                onClick={handleSaveOffers}
                disabled={saving}
                className={`px-6 py-2.5 rounded-xl font-bold text-sm inline-flex items-center shadow-md transition-all disabled:opacity-50 ${
                  saved
                    ? 'bg-emerald-600 text-white shadow-emerald-600/25'
                    : 'bg-blue-600 hover:bg-blue-700 text-white shadow-blue-600/25'
                }`}
              >
                {saved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
                {saved ? t('common.saved') : t('settings.saveSubjectOffers')}
              </button>
            </div>
          ) : null}
        </section>
      ) : null}

      {section === 'classes' ? (
        <section className="space-y-5">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-2xs">
            <h3 className="text-base font-bold text-slate-900">{t('settings.subjectsPerClassTitle')}</h3>
            <p className="text-xs text-slate-500 mt-0.5">{t('settings.multiTeachersHint')}</p>
            <div className="flex flex-col sm:flex-row gap-3 sm:items-end mt-4">
              <div className="flex-1">
                <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase tracking-wider">{t('common.class')}</label>
                <Select
                  value={classeId}
                  onChange={(e) => {
                    setClasseId(e.target.value);
                    loadClasse(e.target.value);
                  }}
                  className="block w-full px-3.5 py-2.5 border border-slate-200 rounded-xl text-sm font-medium focus:ring-2 focus:ring-blue-500/20"
                >
                  <option value="">{t('students.selectClass')}</option>
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>{c.nom}</option>
                  ))}
                </Select>
              </div>
              {isAdmin && classeId && suggestions.length > 0 ? (
                <button
                  type="button"
                  onClick={handleApplySuggested}
                  disabled={saving}
                  className="inline-flex items-center px-4 py-2.5 rounded-xl border border-blue-200 bg-blue-50 text-blue-700 text-xs sm:text-sm font-bold hover:bg-blue-100 transition-all disabled:opacity-50 shadow-2xs"
                >
                  <RefreshCw className="w-4 h-4 mr-2" />
                  {t('settings.applySuggestedSubjects')}
                </button>
              ) : null}
            </div>

            {classeId && suggestions.length > 0 ? (
              <p className="text-xs text-slate-500 mt-2.5 flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-blue-500 inline-block" />
                {t('settings.suggestionsCount', {
                  count: suggestions.filter((s) => !s.already_assigned).length,
                })}
              </p>
            ) : null}
          </div>

          {/* Matières libres : l'école crée ses propres matières pour SES classes */}
          {isAdmin && classeId ? (
            <div className="rounded-2xl border border-dashed border-blue-300 bg-gradient-to-r from-blue-50/50 via-white to-blue-50/30 p-5 shadow-2xs">
              <p className="text-xs font-bold uppercase tracking-wider text-blue-900 mb-2.5">{t('settings.customSubjectTitle')}</p>
              <div className="flex flex-wrap items-end gap-2.5">
                <input
                  value={customNom}
                  onChange={(e) => setCustomNom(e.target.value)}
                  placeholder={t('settings.customSubjectNamePlaceholder')}
                  className="flex-1 min-w-[200px] px-3.5 py-2 border border-slate-200 rounded-xl text-sm bg-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                />
                <label className="text-xs font-semibold text-slate-700">
                  <span className="block mb-1">{t('settings.coefficient')}</span>
                  <Select
                    value={customCoef}
                    onChange={(e) => setCustomCoef(Number(e.target.value))}
                    className="px-3 py-2 border border-slate-200 rounded-xl text-sm bg-white"
                  >
                    {COEF_OPTIONS.map((n) => (<option key={n} value={n}>{n}</option>))}
                  </Select>
                </label>
                {modePaie === 'horaire' ? (
                  <label className="text-xs font-semibold text-slate-700">
                    <span className="block mb-1">{t('subjects.hourlyRate')}</span>
                    <input
                      type="number"
                      min="0"
                      step="50"
                      value={customTaux}
                      onChange={(e) => setCustomTaux(e.target.value)}
                      placeholder="FCFA"
                      className="w-28 px-3 py-2 border border-slate-200 rounded-xl text-sm bg-white"
                    />
                  </label>
                ) : null}
                <button
                  type="button"
                  onClick={handleAddCustomSubject}
                  disabled={saving || !customNom.trim()}
                  className="inline-flex items-center px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs sm:text-sm font-bold shadow-sm shadow-blue-600/25 transition-all disabled:opacity-50"
                >
                  {t('settings.customSubjectAdd')}
                </button>
              </div>
              <p className="text-xs text-slate-500 mt-2">{t('settings.customSubjectHint')}</p>
            </div>
          ) : null}

          {classeId ? (
            <div className="space-y-3">
              {classeSubjects.length === 0 ? (
                <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-400">
                  {t('settings.noSubjectsOnClass')}
                </div>
              ) : (
                classeSubjects.map((m) => {
                  const assigned = new Set(
                    (m.enseignants_detail || []).map((u) => u.id),
                  );
                  if (m.enseignants) m.enseignants.forEach((id) => assigned.add(id));
                  const coefVal = Math.min(10, Math.max(1, Math.round(Number(m.coefficient) || 1)));
                  return (
                    <div key={m.id} className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-2xs hover:border-slate-300 transition-all">
                      <div className="flex flex-wrap items-center justify-between gap-3 mb-3.5 pb-2.5 border-b border-slate-100">
                        <div className="flex items-center gap-2.5">
                          <span className="w-2 h-2 rounded-full bg-blue-600" />
                          <p className="font-bold text-slate-900 text-base">
                            {localizedMatiereName(m, lang)}
                          </p>
                        </div>
                        <div className="flex flex-wrap items-center gap-3">
                          <label className="text-xs font-semibold text-slate-600 flex items-center gap-1.5">
                            <span>{t('settings.coefficient')}</span>
                            <Select
                              disabled={!isAdmin}
                              value={coefVal}
                              onChange={(e) => patchMatiereField(m, { coefficient: Number(e.target.value) })}
                              className="px-2.5 py-1 border border-slate-200 rounded-lg text-xs font-bold bg-slate-50"
                            >
                              {COEF_OPTIONS.map((n) => (
                                <option key={n} value={n}>{n}</option>
                              ))}
                            </Select>
                          </label>
                          {modePaie === 'horaire' ? (
                            <label className="text-xs font-semibold text-slate-600 flex items-center gap-1.5">
                              <span>{t('subjects.hourlyRate')}</span>
                              <input
                                type="number"
                                min="0"
                                step="50"
                                disabled={!isAdmin}
                                defaultValue={m.taux_horaire ?? ''}
                                key={`${m.id}-${m.taux_horaire}`}
                                onBlur={(e) => {
                                  const v = e.target.value === '' ? null : Number(e.target.value);
                                  if (v === (m.taux_horaire == null ? null : Number(m.taux_horaire))) return;
                                  patchMatiereField(m, { taux_horaire: v });
                                }}
                                className="w-24 px-2 py-1 border border-slate-200 rounded-lg text-xs font-bold text-slate-800"
                                placeholder="FCFA"
                              />
                            </label>
                          ) : null}
                        </div>
                      </div>
                      <p className="text-xs font-semibold text-slate-500 mb-2 uppercase tracking-wider">{t('settings.teachersOnSubject')}</p>
                      <div className="flex flex-wrap gap-2">
                        {teachers.map((u) => {
                          const isAssigned = assigned.has(u.id);
                          return (
                            <label
                              key={u.id}
                              className={`inline-flex items-center gap-2 text-xs rounded-xl px-3 py-1.5 border transition-all cursor-pointer ${
                                isAssigned
                                  ? 'bg-blue-50/90 border-blue-300 text-blue-700 font-bold shadow-2xs'
                                  : 'bg-white border-slate-200 text-slate-600 hover:border-slate-300'
                              } ${!isAdmin ? 'opacity-70 cursor-default' : ''}`}
                            >
                              <input
                                type="checkbox"
                                disabled={!isAdmin}
                                checked={isAssigned}
                                onChange={() => toggleTeacherOnMatiere(m, u.id)}
                                className="w-3.5 h-3.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                              />
                              {teacherLabel(u)}
                            </label>
                          );
                        })}
                        {teachers.length === 0 ? (
                          <span className="text-xs text-slate-400">{t('settings.noTeachers')}</span>
                        ) : null}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          ) : null}
        </section>
      ) : null}

      {section === 'teachers' && isAdmin ? (
        <section className="space-y-4">
          <h3 className="font-semibold text-gray-900">{t('settings.bulkAssignTitle')}</h3>
          <p className="text-sm text-gray-500">{t('settings.bulkAssignLede')}</p>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.subject')}</label>
            <Select
              value={bulkSubjectId}
              onChange={(e) => setBulkSubjectId(e.target.value)}
              className="block w-full max-w-md px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
            >
              <option value="">{t('common.select')}</option>
              {assignableSubjects.map((s) => (
                <option key={s.id} value={s.id}>{localizedLabel(s, lang)}</option>
              ))}
            </Select>
            {assignableSubjects.length === 0 ? (
              <p className="mt-1 text-xs text-amber-600">{t('settings.noSubjectsForAssign')}</p>
            ) : selected.size === 0 ? (
              <p className="mt-1 text-xs text-amber-600">{t('settings.saveOffersFirstHint')}</p>
            ) : null}
          </div>
          <div>
            <p className="text-sm font-medium text-gray-700 mb-2">{t('settings.teachers')}</p>
            <div className="flex flex-wrap gap-3">
              {teachers.map((u) => (
                <label key={u.id} className="inline-flex items-center gap-2 text-sm text-gray-700">
                  <input
                    type="checkbox"
                    checked={bulkTeacherIds.has(u.id)}
                    onChange={() => toggleBulkTeacher(u.id)}
                    className="rounded border-gray-300 text-primary focus:ring-primary"
                  />
                  {teacherLabel(u)}
                </label>
              ))}
            </div>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-700 mb-2">{t('settings.classes')}</p>
            <div className="flex flex-wrap gap-3">
              {classes.map((c) => (
                <label key={c.id} className="inline-flex items-center gap-2 text-sm text-gray-700">
                  <input
                    type="checkbox"
                    checked={bulkClasseIds.has(c.id)}
                    onChange={() => toggleBulkClasse(c.id)}
                    className="rounded border-gray-300 text-primary focus:ring-primary"
                  />
                  {c.nom}
                </label>
              ))}
            </div>
          </div>
          <button
            type="button"
            onClick={handleBulkAssign}
            disabled={saving || !bulkSubjectId || bulkTeacherIds.size === 0 || bulkClasseIds.size === 0}
            className="px-6 py-2.5 rounded-lg font-medium text-sm bg-primary text-white disabled:opacity-50"
          >
            {t('settings.bulkAssignAction')}
          </button>
        </section>
      ) : null}
    </div>
  );
};

export default SubjectStructureSettings;
