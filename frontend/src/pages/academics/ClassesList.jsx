import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Building2,
  Users,
  CheckCircle,
  PieChart as PieChartIcon,
  Search,
  Filter,
  Download,
  Plus,
  Edit3,
  Eye,
  Trash2,
  X,
  Loader2,
  Calendar,
  Bell,
  RefreshCw,
} from 'lucide-react';
import {
  createClasse,
  createNiveau,
  createSerie,
  deleteClasse,
  fetchClassesList,
  fetchNiveaux,
  fetchSeries,
  updateClasse,
} from '../../services/classesService';
import { fetchSchoolAcademicYears } from '../../services/academicService';
import { fetchSchoolUsers } from '../../services/authService';
import { useAuth } from '../../context/AuthContext';
import { dateLocaleFromI18n } from '../../utils/format';

const EMPTY_CREATE = {
  nom: '',
  niveau: '',
  newNiveau: '',
  serie: '',
  newSerie: '',
  effectif_max: '60',
  titulaire: '',
  is_active: true,
};

const ClassesList = () => {
  const { t, i18n } = useTranslation();
  const { effectiveRole, activeSchool } = useAuth();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const canManageClasses = effectiveRole === 'admin';

  const [searchTerm, setSearchTerm] = useState('');
  const [years, setYears] = useState([]);
  const [selectedYear, setSelectedYear] = useState('');
  const [classesData, setClassesData] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [niveaux, setNiveaux] = useState([]);
  const [series, setSeries] = useState([]);
  const [showInactive, setShowInactive] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [editClass, setEditClass] = useState(null);
  const [form, setForm] = useState({ titulaire: '', effectif_max: '', is_active: true, serie: '' });
  const [showCreate, setShowCreate] = useState(false);
  const [createForm, setCreateForm] = useState(EMPTY_CREATE);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState('');

  const mapClass = useCallback((cls) => ({
    id: cls.id,
    name: cls.nom || cls.name || t('common.class'),
    level: cls.niveau_nom || cls.niveau?.nom || t('common.general'),
    levelColor: 'bg-indigo-100 text-indigo-700',
    effectif: cls.effectif_actuel ?? cls.nb_eleves ?? cls.effectif ?? 0,
    capacity: cls.effectif_max ?? cls.capacite ?? 0,
    teacher: cls.titulaire_nom || t('common.notAssigned'),
    titulaireId: cls.titulaire || null,
    serieId: cls.serie || null,
    serieName: cls.serie_nom || '',
    room: cls.group_code || cls.salle || cls.section || cls.variant_code || '—',
    rate: cls.effectif_max
      ? Math.round(((cls.effectif_actuel || 0) / cls.effectif_max) * 100)
      : 0,
    isActive: cls.is_active !== false,
    system: cls.system || '',
    track: cls.track || '',
    raw: cls,
  }), [t]);

  const loadClasses = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const classParams = showInactive ? {} : { active: true };
      const [data, yearData, usersData, niveauxData, seriesData] = await Promise.all([
        fetchClassesList(classParams),
        fetchSchoolAcademicYears().catch(() => null),
        canManageClasses ? fetchSchoolUsers().catch(() => []) : Promise.resolve([]),
        canManageClasses ? fetchNiveaux().catch(() => []) : Promise.resolve([]),
        canManageClasses ? fetchSeries().catch(() => []) : Promise.resolve([]),
      ]);
      const list = Array.isArray(data) ? data : data.results || [];
      setClassesData(list.map(mapClass));

      const users = Array.isArray(usersData) ? usersData : usersData?.results || [];
      setTeachers(
        users.filter((u) => ['teacher', 'admin'].includes(u.school_role || u.role)),
      );

      const nivList = Array.isArray(niveauxData) ? niveauxData : niveauxData?.results || [];
      setNiveaux(nivList);
      const serList = Array.isArray(seriesData) ? seriesData : seriesData?.results || [];
      setSeries(serList);

      if (yearData) {
        const schoolYears = yearData.years || [];
        setYears(schoolYears);
        const current =
          schoolYears.find((y) => y.is_current)?.label
          || yearData.current_year
          || schoolYears[0]?.label
          || '';
        setSelectedYear((prev) => prev || current);
      }
    } catch (err) {
      const code = err?.response?.data?.code;
      const msg = err?.response?.data?.error;
      if (code === 'NO_SUBSCRIPTION' || code === 'SUBSCRIPTION_EXPIRED') {
        setError(msg || t('errors.subscriptionInactive'));
      } else {
        setError(msg || t('errors.loadClasses'));
      }
      setClassesData([]);
    } finally {
      setLoading(false);
    }
  }, [t, mapClass, canManageClasses, showInactive]);

  useEffect(() => {
    loadClasses();
  }, [loadClasses]);

  const openEdit = (cls) => {
    setEditClass(cls);
    setForm({
      titulaire: cls.titulaireId ? String(cls.titulaireId) : '',
      effectif_max: cls.capacity ? String(cls.capacity) : '',
      is_active: cls.isActive,
      serie: cls.serieId ? String(cls.serieId) : '',
    });
    setFormError('');
  };

  const closeEdit = () => {
    setEditClass(null);
    setFormError('');
  };

  const openCreate = () => {
    setCreateForm({
      ...EMPTY_CREATE,
      niveau: niveaux[0] ? String(niveaux[0].id) : '__new__',
    });
    setFormError('');
    setShowCreate(true);
  };

  const closeCreate = () => {
    setShowCreate(false);
    setFormError('');
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!editClass) return;
    setBusy(true);
    setFormError('');
    try {
      await updateClasse(editClass.id, {
        titulaire: form.titulaire ? Number(form.titulaire) : null,
        effectif_max: form.effectif_max ? Number(form.effectif_max) : editClass.capacity,
        is_active: form.is_active,
        serie: form.serie ? Number(form.serie) : null,
      });
      closeEdit();
      await loadClasses();
    } catch (err) {
      const data = err?.response?.data;
      setFormError(
        data?.titulaire?.[0]
        || data?.detail
        || data?.error
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteClass = async (cls) => {
    if (!canManageClasses) return;
    if (!window.confirm(t('academics.deleteClassConfirm', { name: cls.name }))) return;
    setBusy(true);
    setError('');
    try {
      await deleteClasse(cls.id);
      await loadClasses();
    } catch (err) {
      setError(
        err?.response?.data?.detail
        || err?.response?.data?.error
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    const nom = createForm.nom.trim();
    if (!nom) {
      setFormError(t('academics.classNameRequired'));
      return;
    }
    setBusy(true);
    setFormError('');
    try {
      let niveauId = createForm.niveau;
      if (niveauId === '__new__' || !niveauId) {
        const newNom = createForm.newNiveau.trim();
        if (!newNom) {
          setFormError(t('academics.levelNameRequired'));
          setBusy(false);
          return;
        }
        const createdNiveau = await createNiveau({
          nom: newNom,
          ordre: niveaux.length,
        });
        niveauId = createdNiveau.id;
      }

      const year =
        selectedYear
        || activeSchool?.current_year
        || activeSchool?.annee_scolaire
        || '';

      let serieId = createForm.serie || null;
      if (createForm.newSerie.trim()) {
        const createdSerie = await createSerie({
          nom: createForm.newSerie.trim(),
          niveau: Number(niveauId),
        });
        serieId = createdSerie.id;
      }

      await createClasse({
        nom,
        niveau: Number(niveauId),
        serie: serieId ? Number(serieId) : null,
        effectif_max: createForm.effectif_max ? Number(createForm.effectif_max) : 60,
        titulaire: createForm.titulaire ? Number(createForm.titulaire) : null,
        annee_scolaire: year,
        is_active: createForm.is_active,
      });
      closeCreate();
      await loadClasses();
    } catch (err) {
      const data = err?.response?.data;
      setFormError(
        data?.nom?.[0]
        || data?.niveau?.[0]
        || data?.serie?.[0]
        || data?.detail
        || data?.error
        || (typeof data === 'string' ? data : null)
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const seriesForNiveau = (niveauId) => {
    if (!niveauId || niveauId === '__new__') return series;
    return series.filter((s) => String(s.niveau) === String(niveauId) || String(s.niveau_id) === String(niveauId));
  };

  const filteredClasses = classesData.filter((cls) =>
    cls.name.toLowerCase().includes(searchTerm.toLowerCase())
    || cls.level.toLowerCase().includes(searchTerm.toLowerCase())
    || cls.teacher.toLowerCase().includes(searchTerm.toLowerCase())
    || cls.room.toLowerCase().includes(searchTerm.toLowerCase()),
  );

  const totalStudents = classesData.reduce((acc, c) => acc + (c.effectif || 0), 0);
  const totalCapacity = classesData.reduce((acc, c) => acc + (c.capacity || 0), 0);
  const avgOccupation = totalCapacity > 0 ? Math.round((totalStudents / totalCapacity) * 100) : 0;
  const activeCount = classesData.filter((c) => c.isActive).length;

  const getProgressBarColor = (rate) => {
    if (rate >= 90) return 'bg-emerald-500';
    if (rate >= 85) return 'bg-emerald-500';
    if (rate >= 80) return 'bg-amber-400';
    return 'bg-red-500';
  };

  const teacherLabel = (u) => u.full_name || u.nom_complet
    || [u.first_name, u.last_name].filter(Boolean).join(' ')
    || u.username
    || `#${u.id}`;

  return (
    <div className="space-y-6 pb-8">
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs text-gray-500 mb-1">
            <span>Dashboard</span>
            <span>&gt;</span>
            <span>{t('academics.classesTitle')}</span>
            <span>&gt;</span>
            <span className="text-gray-900 font-medium">{t('academics.classesOverview')}</span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2.5">
            <span className="p-2 bg-indigo-50 text-indigo-600 rounded-xl inline-flex">
              <Building2 className="w-5 h-5" />
            </span>
            {t('academics.classesTitle')}
          </h1>
        </div>

        <div className="flex items-center space-x-3">
          <div className="relative bg-white border border-gray-200 rounded-xl px-3 py-2 text-sm font-medium text-gray-700 flex items-center gap-2 shadow-sm hover:border-gray-300">
            <Calendar className="w-4 h-4 text-gray-400" />
            <select
              value={selectedYear}
              onChange={(e) => setSelectedYear(e.target.value)}
              className="bg-transparent text-gray-700 font-medium focus:outline-none cursor-pointer pr-2 min-w-[7.5rem]"
              aria-label={t('settings.currentYearLabel')}
            >
              {years.length === 0 ? (
                <option value="">{selectedYear || '—'}</option>
              ) : (
                years.map((y) => (
                  <option key={y.id || y.label} value={y.label}>
                    {y.label}{y.is_current ? ' ★' : ''}
                  </option>
                ))
              )}
            </select>
          </div>

          <button type="button" className="relative p-2.5 bg-white border border-gray-200 rounded-xl text-gray-600 hover:bg-gray-50 transition-colors shadow-sm">
            <Bell className="w-4 h-4 text-gray-500" />
          </button>

          {canManageClasses ? (
            <>
              <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-600 bg-white border border-gray-200 px-3 py-2.5 rounded-xl shadow-sm">
                <input
                  type="checkbox"
                  checked={showInactive}
                  onChange={(e) => setShowInactive(e.target.checked)}
                  className="rounded border-slate-300 text-primary"
                />
                {t('academics.showInactive')}
              </label>
              <Link
                to="/settings?tab=classes"
                className="bg-white border border-gray-200 text-gray-700 px-3.5 py-2.5 rounded-xl font-medium text-sm flex items-center gap-2 shadow-sm hover:bg-gray-50 transition-all"
              >
                {t('academics.configureCatalog')}
              </Link>
              <button
                type="button"
                onClick={openCreate}
                className="bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2.5 rounded-xl font-medium text-sm flex items-center gap-2 shadow-md shadow-emerald-600/30 transition-all"
              >
                <Plus className="w-4 h-4" />
                {t('academics.newClass')}
              </button>
            </>
          ) : null}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="glass-light p-5 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-indigo-500 text-white flex items-center justify-center flex-shrink-0 shadow-md shadow-indigo-500/20">
            <Building2 className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs text-gray-500 font-medium">{t('academics.totalClasses')}</p>
            <h3 className="text-xl font-bold text-gray-900 mt-0.5">{classesData.length}</h3>
            <p className="text-[11px] text-gray-400">{t('academics.allClassesSub')}</p>
          </div>
        </div>

        <div className="glass-light p-5 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-500 text-white flex items-center justify-center flex-shrink-0 shadow-md shadow-emerald-500/20">
            <Users className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs text-gray-500 font-medium">{t('academics.enrolledStudents')}</p>
            <h3 className="text-xl font-bold text-gray-900 mt-0.5">{totalStudents.toLocaleString(dateLocale)}</h3>
            <p className="text-[11px] text-gray-400">{t('academics.inAllClasses')}</p>
          </div>
        </div>

        <div className="glass-light p-5 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-blue-500 text-white flex items-center justify-center flex-shrink-0 shadow-md shadow-blue-500/20">
            <CheckCircle className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs text-gray-500 font-medium">{t('academics.activeClasses')}</p>
            <h3 className="text-xl font-bold text-gray-900 mt-0.5">{activeCount}</h3>
            <p className="text-[11px] text-gray-400">{t('academics.classesInActivity')}</p>
          </div>
        </div>

        <div className="glass-light p-5 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-amber-500 text-white flex items-center justify-center flex-shrink-0 shadow-md shadow-amber-500/20">
            <Users className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs text-gray-500 font-medium">{t('academics.totalCapacity')}</p>
            <h3 className="text-xl font-bold text-gray-900 mt-0.5">{totalCapacity.toLocaleString(dateLocale)}</h3>
            <p className="text-[11px] text-gray-400">{t('academics.availableSeats')}</p>
          </div>
        </div>

        <div className="glass-light p-5 rounded-2xl flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-rose-500 text-white flex items-center justify-center flex-shrink-0 shadow-md shadow-rose-500/20">
            <PieChartIcon className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs text-gray-500 font-medium">{t('common.occupancyRate')}</p>
            <h3 className="text-xl font-bold text-gray-900 mt-0.5">{avgOccupation}%</h3>
            <p className="text-[11px] text-gray-400">{t('academics.globalAverage')}</p>
          </div>
        </div>
      </div>

      <div className="glass-light rounded-2xl overflow-hidden">
        <div className="p-5 flex flex-col sm:flex-row items-center justify-between gap-4 border-b border-gray-100">
          <h2 className="text-base font-bold text-gray-900 self-start sm:self-center">
            {t('academics.classList')}
          </h2>

          <div className="flex items-center gap-3 w-full sm:w-auto">
            <div className="relative flex-1 sm:w-64">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder={t('academics.searchClass')}
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-9 pr-4 py-2 bg-gray-50/50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:bg-white focus:border-indigo-500 transition-all placeholder:text-gray-400"
              />
            </div>

            <button type="button" className="bg-white border border-gray-200 text-gray-700 px-3.5 py-2 rounded-xl text-sm font-medium hover:bg-gray-50 transition-colors flex items-center gap-2 shadow-sm">
              <Filter className="w-4 h-4 text-gray-400" />
              {t('common.filter')}
            </button>

            <button type="button" className="bg-white border border-gray-200 text-gray-700 p-2 rounded-xl text-sm font-medium hover:bg-gray-50 transition-colors shadow-sm">
              <Download className="w-4 h-4 text-gray-500" />
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          {loading ? (
            <div className="p-8 text-center text-gray-500 flex items-center justify-center gap-2">
              <RefreshCw className="w-5 h-5 animate-spin text-indigo-600" />
              {t('academics.loadingClasses')}
            </div>
          ) : (
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-gray-100 bg-gray-50/30 text-xs font-semibold text-gray-500">
                  <th className="py-3.5 px-6">{t('common.class')}</th>
                  <th className="py-3.5 px-6">{t('common.level')}</th>
                  <th className="py-3.5 px-6">{t('common.headcount')}</th>
                  <th className="py-3.5 px-6">{t('common.capacity')}</th>
                  <th className="py-3.5 px-6">{t('common.teacher')}</th>
                  <th className="py-3.5 px-6">{t('common.rooms')}</th>
                  <th className="py-3.5 px-6">{t('common.occupancyRate')}</th>
                  <th className="py-3.5 px-6">{t('common.status')}</th>
                  <th className="py-3.5 px-6 text-center">{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 text-sm">
                {filteredClasses.map((cls) => (
                  <tr key={cls.id} className="hover:bg-gray-50/60 transition-colors">
                    <td className="py-4 px-6 font-bold text-gray-900">{cls.name}</td>
                    <td className="py-4 px-6">
                      <span className={`px-3 py-1 rounded-full text-xs font-semibold ${cls.levelColor}`}>
                        {cls.level}
                      </span>
                    </td>
                    <td className="py-4 px-6 text-gray-600">
                      {t('academics.studentsPerClass', { count: cls.effectif })}
                    </td>
                    <td className="py-4 px-6 text-gray-600">{cls.capacity}</td>
                    <td className="py-4 px-6">
                      <div className="flex items-center gap-2.5">
                        <div className="w-7 h-7 rounded-full bg-indigo-100 text-indigo-700 text-xs font-bold flex items-center justify-center border border-gray-200">
                          {(cls.teacher || '?').charAt(0).toUpperCase()}
                        </div>
                        <span className="font-medium text-gray-800">{cls.teacher}</span>
                      </div>
                    </td>
                    <td className="py-4 px-6 text-gray-600">{cls.room}</td>
                    <td className="py-4 px-6">
                      <div className="flex items-center gap-3">
                        <div className="w-24 bg-gray-100 rounded-full h-2 overflow-hidden">
                          <div
                            className={`h-full rounded-full ${getProgressBarColor(cls.rate)}`}
                            style={{ width: `${cls.rate}%` }}
                          />
                        </div>
                        <span className="text-xs font-medium text-gray-600">{cls.rate}%</span>
                      </div>
                    </td>
                    <td className="py-4 px-6">
                      <span className="px-2.5 py-1 rounded-md text-xs font-semibold bg-emerald-100 text-emerald-700">
                        {cls.isActive ? t('academics.statusActive') : t('academics.statusInactiveLabel')}
                      </span>
                    </td>
                    <td className="py-4 px-6 text-center">
                      <div className="flex items-center justify-center gap-2 text-gray-400">
                        {canManageClasses ? (
                          <button
                            type="button"
                            onClick={() => openEdit(cls)}
                            className="hover:text-indigo-600 transition-colors p-1"
                            title={t('common.edit')}
                            aria-label={t('common.edit')}
                          >
                            <Edit3 className="w-4 h-4" />
                          </button>
                        ) : null}
                        <button
                          type="button"
                          onClick={() => openEdit(cls)}
                          className="hover:text-indigo-600 transition-colors p-1"
                          title={t('common.view')}
                          aria-label={t('common.view')}
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        {canManageClasses ? (
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => handleDeleteClass(cls)}
                            className="hover:text-red-600 transition-colors p-1 disabled:opacity-50"
                            title={t('common.delete')}
                            aria-label={t('common.delete')}
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))}
                {filteredClasses.length === 0 && !loading ? (
                  <tr>
                    <td colSpan={9} className="py-10 text-center text-sm text-gray-400">
                      <p>{t('academics.noClasses')}</p>
                      {canManageClasses ? (
                        <button
                          type="button"
                          onClick={openCreate}
                          className="mt-3 inline-flex items-center gap-1.5 text-emerald-700 font-medium hover:underline"
                        >
                          <Plus className="w-4 h-4" />
                          {t('academics.createClassCta')}
                        </button>
                      ) : null}
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          )}
        </div>

        <div className="p-4 border-t border-gray-100 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-gray-500">
          <div>
            {t('common.displayingRange', {
              from: filteredClasses.length > 0 ? 1 : 0,
              to: filteredClasses.length,
              total: classesData.length,
            })}
          </div>
        </div>
      </div>

      {editClass ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={closeEdit}>
          <div
            className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">
                {canManageClasses ? t('academics.editClass') : t('common.view')}
                {' — '}
                {editClass.name}
              </h2>
              <button type="button" onClick={closeEdit} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>

            {formError ? (
              <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div>
            ) : null}

            <form onSubmit={handleSave} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.teacher')}</label>
                <select
                  value={form.titulaire}
                  onChange={(e) => setForm((f) => ({ ...f, titulaire: e.target.value }))}
                  disabled={!canManageClasses}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white disabled:bg-slate-50"
                >
                  <option value="">{t('common.notAssigned')}</option>
                  {teachers.map((u) => (
                    <option key={u.id} value={u.id}>{teacherLabel(u)}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.capacity')}</label>
                <input
                  type="number"
                  min="1"
                  value={form.effectif_max}
                  onChange={(e) => setForm((f) => ({ ...f, effectif_max: e.target.value }))}
                  disabled={!canManageClasses}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm disabled:bg-slate-50"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('academics.serie')}</label>
                <select
                  value={form.serie}
                  onChange={(e) => setForm((f) => ({ ...f, serie: e.target.value }))}
                  disabled={!canManageClasses}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white disabled:bg-slate-50"
                >
                  <option value="">{t('common.select')}</option>
                  {seriesForNiveau(editClass.raw?.niveau).map((s) => (
                    <option key={s.id} value={s.id}>{s.nom}</option>
                  ))}
                </select>
              </div>

              {canManageClasses ? (
                <label className="flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={form.is_active}
                    onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
                  />
                  {t('academics.statusActive')}
                </label>
              ) : null}

              {canManageClasses ? (
                <button
                  type="submit"
                  disabled={busy}
                  className="w-full mt-1 inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
                  {t('common.save')}
                </button>
              ) : (
                <button type="button" onClick={closeEdit} className="w-full rounded-xl border border-slate-200 py-2.5 text-sm">
                  {t('common.close')}
                </button>
              )}
            </form>
          </div>
        </div>
      ) : null}

      {showCreate ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={closeCreate}>
          <div
            className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-labelledby="create-class-title"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 id="create-class-title" className="text-lg font-bold text-gray-900">
                {t('academics.createClassTitle')}
              </h2>
              <button type="button" onClick={closeCreate} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-slate-500 mb-3">{t('academics.createClassHint')}</p>

            {formError ? (
              <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div>
            ) : null}

            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1" htmlFor="create-class-nom">
                  {t('academics.className')}
                </label>
                <input
                  id="create-class-nom"
                  type="text"
                  required
                  value={createForm.nom}
                  onChange={(e) => setCreateForm((f) => ({ ...f, nom: e.target.value }))}
                  placeholder={t('academics.classNamePlaceholder')}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1" htmlFor="create-class-niveau">
                  {t('common.level')}
                </label>
                <select
                  id="create-class-niveau"
                  value={createForm.niveau}
                  onChange={(e) => setCreateForm((f) => ({ ...f, niveau: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                >
                  {niveaux.map((n) => (
                    <option key={n.id} value={n.id}>{n.nom}</option>
                  ))}
                  <option value="__new__">{t('academics.createNewLevel')}</option>
                </select>
              </div>

              {createForm.niveau === '__new__' || !createForm.niveau ? (
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1" htmlFor="create-niveau-nom">
                    {t('academics.levelName')}
                  </label>
                  <input
                    id="create-niveau-nom"
                    type="text"
                    required
                    value={createForm.newNiveau}
                    onChange={(e) => setCreateForm((f) => ({ ...f, newNiveau: e.target.value }))}
                    placeholder={t('academics.levelNamePlaceholder')}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              ) : null}

              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('academics.serie')}</label>
                <select
                  value={createForm.serie}
                  onChange={(e) => setCreateForm((f) => ({ ...f, serie: e.target.value, newSerie: '' }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                >
                  <option value="">{t('academics.serieOptional')}</option>
                  {seriesForNiveau(createForm.niveau).map((s) => (
                    <option key={s.id} value={s.id}>{s.nom}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('academics.newSerie')}</label>
                <input
                  type="text"
                  value={createForm.newSerie}
                  onChange={(e) => setCreateForm((f) => ({ ...f, newSerie: e.target.value, serie: '' }))}
                  placeholder={t('academics.newSeriePlaceholder')}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.capacity')}</label>
                <input
                  type="number"
                  min="1"
                  value={createForm.effectif_max}
                  onChange={(e) => setCreateForm((f) => ({ ...f, effectif_max: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.teacher')}</label>
                <select
                  value={createForm.titulaire}
                  onChange={(e) => setCreateForm((f) => ({ ...f, titulaire: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                >
                  <option value="">{t('common.notAssigned')}</option>
                  {teachers.map((u) => (
                    <option key={u.id} value={u.id}>{teacherLabel(u)}</option>
                  ))}
                </select>
              </div>

              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={createForm.is_active}
                  onChange={(e) => setCreateForm((f) => ({ ...f, is_active: e.target.checked }))}
                />
                {t('academics.statusActive')}
              </label>

              <button
                type="submit"
                disabled={busy}
                className="w-full mt-1 inline-flex justify-center items-center gap-2 rounded-xl bg-emerald-600 text-white py-2.5 text-sm font-medium hover:bg-emerald-700 disabled:opacity-60"
              >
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

export default ClassesList;
