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
import {
  downloadMatieresTemplate,
  importMatieresFile,
} from '../../services/academicService';
import ImportExcelButton from '../../components/ImportExcelButton';
import { formatImportResultMessage } from '../../services/excelImportService';
import { downloadBlob } from '../../utils/format';
import { localizedLabel, localizedMatiereName } from '../../utils/localizedLabel';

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
    return <p className="p-6 text-sm text-gray-500">{t('common.loading')}</p>;
  }

  const sections = [
    { id: 'offers', label: t('subjects.tabOffers') },
    { id: 'classes', label: t('subjects.tabByClass') },
    { id: 'teachers', label: t('subjects.tabTeachers') },
  ];

  return (
    <div className="p-5 md:p-7 space-y-6 max-w-5xl">
      <div className="border-b border-slate-100 pb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-primary" />
            {t('subjects.title')}
          </h2>
          <p className="text-sm text-slate-500 mt-1">{t('settings.subjectsLede')}</p>
          {modePaie === 'horaire' ? (
            <p className="text-xs text-amber-700 mt-2 bg-amber-50 border border-amber-100 rounded-lg px-3 py-2">
              {t('subjects.hourlyModeHint')}
            </p>
          ) : (
            <p className="text-xs text-slate-600 mt-2 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">
              {t('subjects.enableHourlyHint')}{' '}
              <Link to="/settings" className="text-primary font-medium hover:underline">
                {t('settings.payMode')}
              </Link>
            </p>
          )}
        </div>
        {isAdmin ? (
          <ImportExcelButton
            label={t('common.importExcel')}
            importingLabel={t('common.importing')}
            templateLabel={t('common.importTemplate')}
            onImport={async (file) => {
              try {
                const result = await importMatieresFile(file);
                alert(formatImportResultMessage(result, t));
                if (classeId) await loadClasse(classeId);
              } catch (err) {
                const data = err?.response?.data;
                alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
              }
            }}
            onDownloadTemplate={async () => {
              const blob = await downloadMatieresTemplate();
              downloadBlob(blob, 'template_import_matieres.xlsx');
            }}
          />
        ) : null}
      </div>

      <div className="flex flex-wrap gap-2">
        {sections.map((s) => (
          <button
            key={s.id}
            type="button"
            onClick={() => setSection(s.id)}
            className={`px-3 py-1.5 rounded-full text-sm font-medium border transition-colors ${
              section === s.id
                ? 'bg-primary text-white border-primary'
                : 'bg-white text-slate-700 border-slate-200 hover:border-slate-300'
            }`}
          >
            {s.label}
          </button>
        ))}
      </div>

      {error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      ) : null}

      {section === 'offers' ? (
        <section className="space-y-4">
          <h3 className="font-semibold text-gray-900">{t('settings.subjectsOffersTitle')}</h3>
          {subjects.length === 0 ? (
            <p className="text-sm text-gray-500">{t('settings.subjectsNeedSystem')}</p>
          ) : (
            CATEGORY_ORDER.filter((c) => byCategory[c]?.length).map((cat) => (
              <div key={cat} className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm shadow-slate-900/5">
                <div className="px-4 py-2.5 border-b border-slate-100 bg-slate-50/80 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  {t(`settings.subjectCat_${cat}`, { defaultValue: cat })}
                </div>
                <div className="px-4 py-3 flex flex-wrap gap-2">
                  {byCategory[cat].map((s) => {
                    const on = selected.has(s.id);
                    return (
                      <label
                        key={s.id}
                        className={`inline-flex items-center gap-2 text-sm cursor-pointer rounded-full px-3 py-1.5 border transition-colors ${
                          on
                            ? 'bg-primary/10 border-primary/30 text-primary font-medium'
                            : 'bg-white border-slate-200 text-slate-700 hover:border-slate-300'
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
                          className="rounded border-slate-300 text-primary focus:ring-primary"
                        />
                        <span>{localizedLabel(s, lang)}</span>
                      </label>
                    );
                  })}
                </div>
              </div>
            ))
          )}
          {isAdmin ? (
            <button
              type="button"
              onClick={handleSaveOffers}
              disabled={saving}
              className={`px-5 py-2.5 rounded-xl font-medium text-sm inline-flex items-center disabled:opacity-50 shadow-sm ${
                saved ? 'bg-green-500 text-white' : 'bg-primary text-white shadow-primary/25'
              }`}
            >
              {saved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
              {saved ? t('common.saved') : t('settings.saveSubjectOffers')}
            </button>
          ) : null}
        </section>
      ) : null}

      {section === 'classes' ? (
        <section className="space-y-4">
          <h3 className="font-semibold text-gray-900">{t('settings.subjectsPerClassTitle')}</h3>
          <p className="text-sm text-gray-500">{t('settings.multiTeachersHint')}</p>
          <div className="flex flex-col sm:flex-row gap-3 sm:items-end">
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.class')}</label>
              <select
                value={classeId}
                onChange={(e) => {
                  setClasseId(e.target.value);
                  loadClasse(e.target.value);
                }}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
              >
                <option value="">{t('students.selectClass')}</option>
                {classes.map((c) => (
                  <option key={c.id} value={c.id}>{c.nom}</option>
                ))}
              </select>
            </div>
            {isAdmin && classeId ? (
              <button
                type="button"
                onClick={handleApplySuggested}
                disabled={saving}
                className="inline-flex items-center px-4 py-2 rounded-lg border border-gray-300 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
              >
                <RefreshCw className="w-4 h-4 mr-2" />
                {t('settings.applySuggestedSubjects')}
              </button>
            ) : null}
          </div>

          {classeId && suggestions.length > 0 ? (
            <p className="text-xs text-gray-500">
              {t('settings.suggestionsCount', {
                count: suggestions.filter((s) => !s.already_assigned).length,
              })}
            </p>
          ) : null}

          {classeId ? (
            <div className="space-y-3">
              {classeSubjects.length === 0 ? (
                <p className="text-sm text-gray-500">{t('settings.noSubjectsOnClass')}</p>
              ) : (
                classeSubjects.map((m) => {
                  const assigned = new Set(
                    (m.enseignants_detail || []).map((u) => u.id),
                  );
                  if (m.enseignants) m.enseignants.forEach((id) => assigned.add(id));
                  const coefVal = Math.min(10, Math.max(1, Math.round(Number(m.coefficient) || 1)));
                  return (
                    <div key={m.id} className="rounded-xl border border-gray-200 bg-white px-4 py-3">
                      <div className="flex flex-wrap items-end justify-between gap-3 mb-3">
                        <p className="font-medium text-gray-900">
                          {localizedMatiereName(m, lang)}
                        </p>
                        <div className="flex flex-wrap items-end gap-3">
                          <label className="text-xs text-gray-600">
                            <span className="block mb-1">{t('settings.coefficient')}</span>
                            <select
                              disabled={!isAdmin}
                              value={coefVal}
                              onChange={(e) => patchMatiereField(m, { coefficient: Number(e.target.value) })}
                              className="px-2 py-1.5 border border-gray-300 rounded-lg text-sm"
                            >
                              {COEF_OPTIONS.map((n) => (
                                <option key={n} value={n}>{n}</option>
                              ))}
                            </select>
                          </label>
                          {modePaie === 'horaire' ? (
                            <label className="text-xs text-gray-600">
                              <span className="block mb-1">{t('subjects.hourlyRate')}</span>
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
                                className="w-28 px-2 py-1.5 border border-gray-300 rounded-lg text-sm"
                                placeholder="FCFA"
                              />
                            </label>
                          ) : null}
                        </div>
                      </div>
                      <p className="text-xs text-gray-500 mb-2">{t('settings.teachersOnSubject')}</p>
                      <div className="flex flex-wrap gap-x-4 gap-y-2">
                        {teachers.map((u) => (
                          <label key={u.id} className="inline-flex items-center gap-2 text-sm text-gray-700">
                            <input
                              type="checkbox"
                              disabled={!isAdmin}
                              checked={assigned.has(u.id)}
                              onChange={() => toggleTeacherOnMatiere(m, u.id)}
                              className="rounded border-gray-300 text-primary focus:ring-primary"
                            />
                            {teacherLabel(u)}
                          </label>
                        ))}
                        {teachers.length === 0 ? (
                          <span className="text-sm text-gray-400">{t('settings.noTeachers')}</span>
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
            <select
              value={bulkSubjectId}
              onChange={(e) => setBulkSubjectId(e.target.value)}
              className="block w-full max-w-md px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
            >
              <option value="">{t('common.select')}</option>
              {subjects.filter((s) => selected.has(s.id)).map((s) => (
                <option key={s.id} value={s.id}>{localizedLabel(s, lang)}</option>
              ))}
            </select>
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
