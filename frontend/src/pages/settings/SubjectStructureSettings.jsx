import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { BookOpen, Save, CheckCircle, RefreshCw } from 'lucide-react';
import { fetchSchoolUsers } from '../../services/authService';
import { fetchClassesList } from '../../services/classesService';
import {
  fetchSubjectCatalog,
  syncSubjectOffers,
  fetchClasseSubjects,
  syncClasseSubjects,
  updateMatiere,
  assignTeacherBulk,
} from '../../services/subjectService';
import { localizedLabel, localizedMatiereName } from '../../utils/localizedLabel';

const CATEGORY_ORDER = [
  'languages', 'sciences', 'humanities', 'arts', 'vocational', 'specialty', 'common',
];

const SubjectStructureSettings = ({ isAdmin }) => {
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

  const loadCatalog = async () => {
    setLoading(true);
    setError('');
    try {
      const [catalog, classList, users] = await Promise.all([
        fetchSubjectCatalog(),
        fetchClassesList({ active: true }),
        isAdmin ? fetchSchoolUsers() : Promise.resolve([]),
      ]);
      setSubjects(catalog.subjects || []);
      setSelected(new Set((catalog.offers || []).map((o) => o.catalog_subject_id)));
      const list = Array.isArray(classList) ? classList : classList?.results ?? [];
      setClasses(list);
      setTeachers((users || []).filter((u) => ['teacher', 'admin'].includes(u.school_role || u.role)));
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
      setClasseSubjects(data.matieres || []);
      setSuggestions(data.suggestions || []);
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.loadFailed'));
    }
  };

  const handleSaveOffers = async () => {
    if (!isAdmin) return;
    setSaving(true);
    setError('');
    try {
      const data = await syncSubjectOffers([...selected]);
      setSelected(new Set((data.offers || []).map((o) => o.catalog_subject_id)));
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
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
      const data = await syncClasseSubjects(classeId, { apply_suggested: true });
      setClasseSubjects(data.matieres || []);
      setSuggestions(data.suggestions || []);
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const handleTeachersChange = async (matiereId, teacherIdSet) => {
    if (!isAdmin) return;
    try {
      const updated = await updateMatiere(matiereId, {
        enseignants: [...teacherIdSet].map(Number),
      });
      setClasseSubjects((prev) => prev.map((m) => (m.id === matiereId ? updated : m)));
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    }
  };

  const toggleTeacherOnMatiere = (matiere, teacherId) => {
    const current = new Set(
      (matiere.enseignants_detail || []).map((u) => u.id)
        .concat(matiere.enseignants || []),
    );
    if (current.has(teacherId)) current.delete(teacherId);
    else current.add(teacherId);
    handleTeachersChange(matiere.id, current);
  };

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
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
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

  if (loading) {
    return <p className="p-6 text-sm text-gray-500">{t('common.loading')}</p>;
  }

  return (
    <div className="p-6 md:p-8 space-y-10 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-gray-900 flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-gray-400" />
          {t('settings.tabSubjects')}
        </h2>
        <p className="text-sm text-gray-500 mt-1">{t('settings.subjectsLede')}</p>
      </div>

      {error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      ) : null}

      <section className="space-y-4">
        <h3 className="font-semibold text-gray-900">{t('settings.subjectsOffersTitle')}</h3>
        {subjects.length === 0 ? (
          <p className="text-sm text-gray-500">{t('settings.subjectsNeedSystem')}</p>
        ) : (
          CATEGORY_ORDER.filter((c) => byCategory[c]?.length).map((cat) => (
            <div key={cat} className="rounded-xl border border-gray-200 bg-white">
              <div className="px-4 py-2 border-b border-gray-100 text-sm font-medium text-gray-600">
                {t(`settings.subjectCat_${cat}`, { defaultValue: cat })}
              </div>
              <div className="px-4 py-3 flex flex-wrap gap-x-4 gap-y-2">
                {byCategory[cat].map((s) => (
                  <label key={s.id} className="inline-flex items-center gap-2 text-sm text-gray-700">
                    <input
                      type="checkbox"
                      disabled={!isAdmin}
                      checked={selected.has(s.id)}
                      onChange={() => {
                        setSelected((prev) => {
                          const next = new Set(prev);
                          if (next.has(s.id)) next.delete(s.id);
                          else next.add(s.id);
                          return next;
                        });
                      }}
                      className="rounded border-gray-300 text-primary focus:ring-primary"
                    />
                    <span>{localizedLabel(s, lang)}</span>
                  </label>
                ))}
              </div>
            </div>
          ))
        )}
        {isAdmin ? (
          <button
            type="button"
            onClick={handleSaveOffers}
            disabled={saving}
            className={`px-6 py-2.5 rounded-lg font-medium text-sm flex items-center disabled:opacity-50 ${
              saved ? 'bg-green-500 text-white' : 'bg-primary text-white'
            }`}
          >
            {saved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
            {saved ? t('common.saved') : t('settings.saveSubjectOffers')}
          </button>
        ) : null}
      </section>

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
                return (
                  <div key={m.id} className="rounded-xl border border-gray-200 bg-white px-4 py-3">
                    <div className="flex flex-wrap items-baseline justify-between gap-2 mb-2">
                      <p className="font-medium text-gray-900">
                        {localizedMatiereName(m, lang)}
                      </p>
                      <p className="text-xs text-gray-500">
                        {t('settings.coefficient')}: {m.coefficient}
                      </p>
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

      {isAdmin ? (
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
