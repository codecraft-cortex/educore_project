import React, { useState, useEffect, useMemo } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Save, User, Phone, GraduationCap, Calendar } from 'lucide-react';
import {
  fetchStudentDetail,
  createStudent,
  updateStudent,
} from '../../services/studentService';
import { fetchClassesList } from '../../services/classesService';
import { useAuth } from '../../context/AuthContext';
import posthog, { isPostHogConfigured } from '../../posthog';

const emptyForm = {
  prenom: '',
  nom: '',
  date_naissance: '',
  sexe: '',
  lieu_naissance: '',
  nationalite: '',
  nom_parent: '',
  phone_parent: '',
  email_parent: '',
  profession_parent: '',
  education_system: '',
  track: 'general',
  is_redoublant: false,
  classe: '',
  status: 'active',
  matricule: '',
};

function customFieldsFromObject(obj) {
  if (!obj || typeof obj !== 'object') return [{ key: '', value: '' }];
  const entries = Object.entries(obj);
  if (entries.length === 0) return [{ key: '', value: '' }];
  return entries.map(([key, value]) => ({ key, value: value == null ? '' : String(value) }));
}

function customFieldsToObject(rows) {
  const out = {};
  rows.forEach(({ key, value }) => {
    const k = (key || '').trim();
    if (!k) return;
    out[k] = (value || '').trim();
  });
  return out;
}

const StudentForm = () => {
  const { t } = useTranslation();
  const { effectiveRole } = useAuth();
  const { id } = useParams();
  const navigate = useNavigate();
  const isEditMode = Boolean(id);
  const canManageClasses = effectiveRole === 'admin';

  const [formData, setFormData] = useState(emptyForm);
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(isEditMode);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [systemLocked, setSystemLocked] = useState(false);
  const [trackLocked, setTrackLocked] = useState(false);
  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState('');
  const [customRows, setCustomRows] = useState([{ key: '', value: '' }]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const classesData = await fetchClassesList({ active: true });
        const list = Array.isArray(classesData) ? classesData : classesData?.results ?? [];
        if (!cancelled) setClasses(list);
      } catch {
        if (!cancelled) setClasses([]);
      }
    })();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!isEditMode) return undefined;
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const s = await fetchStudentDetail(id);
        if (cancelled) return;
        setFormData({
          prenom: s.prenom || '',
          nom: s.nom || '',
          date_naissance: s.date_naissance || '',
          sexe: s.sexe || '',
          lieu_naissance: s.lieu_naissance || '',
          nationalite: s.nationalite || '',
          nom_parent: s.nom_parent || '',
          phone_parent: s.phone_parent || '',
          email_parent: s.email_parent || '',
          profession_parent: s.profession_parent || '',
          education_system: s.education_system || '',
          track: s.track || 'general',
          is_redoublant: Boolean(s.is_redoublant),
          classe: s.classe || '',
          status: s.status || 'active',
          matricule: s.matricule || '',
        });
        setPhotoPreview(s.photo || '');
        setPhotoFile(null);
        setCustomRows(customFieldsFromObject(s.champs_custom));
        setSystemLocked(Boolean(s.education_system));
        setTrackLocked(Boolean(s.track));
      } catch {
        if (!cancelled) setError(t('errors.loadStudent'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [id, isEditMode, t]);

  const filteredClasses = useMemo(() => {
    return classes.filter((c) => {
      if (formData.education_system && c.system && c.system !== formData.education_system) {
        return false;
      }
      if (formData.track === 'technical') {
        return !c.track || c.track === 'technical_cap' || c.track === 'technical_second';
      }
      if (formData.track === 'general') {
        return !c.track || c.track === 'general';
      }
      return true;
    });
  }, [classes, formData.education_system, formData.track]);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData((prev) => {
      const next = {
        ...prev,
        [name]: type === 'checkbox' ? checked : value,
      };
      if (name === 'education_system' || name === 'track') {
        next.classe = '';
      }
      if (name === 'education_system' && value === 'en') {
        next.track = 'general';
      }
      return next;
    });
  };

  const handlePhotoChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) {
      setPhotoFile(null);
      return;
    }
    setPhotoFile(file);
    setPhotoPreview(URL.createObjectURL(file));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    const champs_custom = customFieldsToObject(customRows);
    const base = {
      ...formData,
      classe: formData.classe ? Number(formData.classe) : null,
      is_redoublant: Boolean(formData.is_redoublant),
      champs_custom,
    };
    if (!base.matricule) delete base.matricule;
    try {
      let payload = base;
      if (photoFile) {
        const fd = new FormData();
        Object.entries(base).forEach(([key, value]) => {
          if (value === null || value === undefined) return;
          if (key === 'champs_custom') {
            fd.append(key, JSON.stringify(value));
            return;
          }
          if (typeof value === 'boolean') fd.append(key, value ? 'true' : 'false');
          else fd.append(key, String(value));
        });
        fd.append('photo', photoFile);
        payload = fd;
      }
      if (isEditMode) {
        await updateStudent(id, payload);
      } else {
        if (!(payload instanceof FormData) && !payload.matricule) {
          payload.matricule = `MAT-${Date.now().toString().slice(-8)}`;
        } else if (payload instanceof FormData && !formData.matricule) {
          payload.set('matricule', `MAT-${Date.now().toString().slice(-8)}`);
        }
        await createStudent(payload);
      }
      if (isPostHogConfigured) posthog.capture(isEditMode ? 'student_updated' : 'student_created', {
        education_system: formData.education_system,
        track: formData.track,
        status: formData.status,
        assigned_to_class: Boolean(formData.classe),
        has_photo: Boolean(photoFile),
      });
      navigate('/students');
    } catch (err) {
      const d = err?.response?.data;
      const msg =
        (typeof d === 'string' && d) ||
        d?.matricule?.[0] ||
        d?.education_system?.[0] ||
        d?.track?.[0] ||
        d?.classe?.[0] ||
        d?.photo?.[0] ||
        d?.non_field_errors?.[0] ||
        d?.detail ||
        d?.error ||
        (typeof d === 'object' ? Object.values(d).flat?.()?.[0] : null) ||
        t('errors.saveFailed');
      setError(String(msg));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-gray-500">
        {t('common.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <button
            type="button"
            onClick={() => navigate('/students')}
            className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              {isEditMode ? t('students.formEditTitle') : t('students.formNewTitle')}
            </h1>
            <p className="text-gray-500 text-sm mt-1">
              {t('students.formLede')}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={handleSubmit}
          disabled={saving}
          className="bg-primary text-white px-5 py-2.5 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-md shadow-primary/25 text-sm flex items-center disabled:opacity-60"
        >
          <Save className="w-4 h-4 mr-2" />
          {saving ? t('common.saving') : t('common.save')}
        </button>
      </div>

      {error ? (
        <div className="bg-rose-50 text-rose-700 border border-rose-200 rounded-xl px-4 py-3 text-sm">
          {error}
        </div>
      ) : null}

      <form className="space-y-6" onSubmit={handleSubmit}>
        <div className="glass-light rounded-xl p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <User className="w-5 h-5 mr-2 text-gray-400" />
            {t('students.sectionPersonal')}
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.firstName')}</label>
              <input
                type="text"
                name="prenom"
                value={formData.prenom}
                onChange={handleChange}
                required
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.name')}</label>
              <input
                type="text"
                name="nom"
                value={formData.nom}
                onChange={handleChange}
                required
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.matricule')}</label>
              <input
                type="text"
                name="matricule"
                value={formData.matricule}
                onChange={handleChange}
                placeholder={isEditMode ? '' : t('common.autoIfEmpty')}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.birthDate')}</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Calendar className="h-4 w-4 text-gray-400" />
                </div>
                <input
                  type="date"
                  name="date_naissance"
                  value={formData.date_naissance}
                  onChange={handleChange}
                  className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.gender')}</label>
              <select
                name="sexe"
                value={formData.sexe}
                onChange={handleChange}
                required
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              >
                <option value="">{t('common.select')}</option>
                <option value="M">{t('common.male')}</option>
                <option value="F">{t('common.female')}</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.birthPlace')}</label>
              <input
                type="text"
                name="lieu_naissance"
                value={formData.lieu_naissance}
                onChange={handleChange}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
          </div>
        </div>

        <div className="glass-light rounded-xl p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <GraduationCap className="w-5 h-5 mr-2 text-gray-400" />
            {t('students.sectionAcademic')}
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('students.educationSystem')}
              </label>
              <select
                name="education_system"
                value={formData.education_system}
                onChange={handleChange}
                required
                disabled={systemLocked}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm disabled:bg-gray-50"
              >
                <option value="">{t('common.select')}</option>
                <option value="fr">{t('settings.systemFr')}</option>
                <option value="en">{t('settings.systemEn')}</option>
              </select>
            </div>
            {formData.education_system === 'fr' ? (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {t('students.track')}
                </label>
                <select
                  name="track"
                  value={formData.track}
                  onChange={handleChange}
                  required
                  disabled={trackLocked}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm disabled:bg-gray-50"
                >
                  <option value="general">{t('students.trackGeneral')}</option>
                  <option value="technical">{t('students.trackTechnical')}</option>
                </select>
              </div>
            ) : null}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.class')}</label>
              <select
                name="classe"
                value={formData.classe}
                onChange={handleChange}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              >
                <option value="">{t('students.selectClass')}</option>
                {filteredClasses.map((c) => {
                  const current = c.effectif_actuel ?? c.student_count ?? 0;
                  const max = c.effectif_max ?? 60;
                  const full = current >= max;
                  const isCurrent = String(c.id) === String(formData.classe);
                  return (
                    <option key={c.id} value={c.id} disabled={full && !isCurrent}>
                      {c.nom}
                      {full && !isCurrent ? ` (${t('students.classFull')})` : ` (${current}/${max})`}
                    </option>
                  );
                })}
              </select>
              {filteredClasses.length === 0 ? (
                <p className="mt-1 text-xs text-gray-500">
                  {t('students.noActiveClasses')}
                  {canManageClasses ? (
                    <>
                      {' '}
                      <Link to="/classes" className="text-primary font-medium hover:underline">
                        {t('academics.createClassCta')}
                      </Link>
                    </>
                  ) : null}
                </p>
              ) : null}
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.status')}</label>
              <select
                name="status"
                value={formData.status}
                onChange={handleChange}
                required
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              >
                <option value="active">{t('common.active')}</option>
                <option value="inactive">{t('common.inactive')}</option>
                <option value="transferred">{t('students.statusTransferred')}</option>
                <option value="graduated">{t('students.statusGraduated')}</option>
              </select>
            </div>
            <div className="flex items-center gap-2 md:col-span-2">
              <input
                type="checkbox"
                id="is_redoublant"
                name="is_redoublant"
                checked={formData.is_redoublant}
                onChange={handleChange}
                className="rounded border-gray-300 text-primary focus:ring-primary"
              />
              <label htmlFor="is_redoublant" className="text-sm text-gray-700">
                {t('students.isRedoublant')}
              </label>
            </div>
          </div>
        </div>

        <div className="glass-light rounded-xl p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <Phone className="w-5 h-5 mr-2 text-gray-400" />
            {t('students.sectionContact')}
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('students.nationality')}</label>
              <input
                type="text"
                name="nationalite"
                value={formData.nationalite}
                onChange={handleChange}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('students.photo')}</label>
              <div className="flex items-center gap-3">
                {photoPreview ? (
                  <img
                    src={photoPreview}
                    alt=""
                    className="w-12 h-12 rounded-full object-cover border border-gray-200"
                  />
                ) : null}
                <input
                  type="file"
                  accept="image/*"
                  onChange={handlePhotoChange}
                  className="block w-full text-sm text-gray-600"
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.parentName')}</label>
              <input
                type="text"
                name="nom_parent"
                value={formData.nom_parent}
                onChange={handleChange}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.parentPhone')}</label>
              <input
                type="tel"
                name="phone_parent"
                value={formData.phone_parent}
                onChange={handleChange}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('students.parentEmail')}</label>
              <input
                type="email"
                name="email_parent"
                value={formData.email_parent}
                onChange={handleChange}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('students.parentProfession')}</label>
              <input
                type="text"
                name="profession_parent"
                value={formData.profession_parent}
                onChange={handleChange}
                className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-gray-200 p-5 space-y-3">
          <div>
            <h2 className="text-base font-semibold text-gray-900">{t('students.customFieldsTitle')}</h2>
            <p className="text-xs text-gray-500 mt-0.5">{t('students.customFieldsHint')}</p>
          </div>
          {customRows.map((row, idx) => (
            <div key={`custom-${idx}`} className="grid grid-cols-1 sm:grid-cols-[1fr_1fr_auto] gap-2">
              <input
                value={row.key}
                onChange={(e) => {
                  const value = e.target.value;
                  setCustomRows((prev) => prev.map((r, i) => (i === idx ? { ...r, key: value } : r)));
                }}
                placeholder={t('students.customFieldKey')}
                className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
              <input
                value={row.value}
                onChange={(e) => {
                  const value = e.target.value;
                  setCustomRows((prev) => prev.map((r, i) => (i === idx ? { ...r, value } : r)));
                }}
                placeholder={t('students.customFieldValue')}
                className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
              <button
                type="button"
                onClick={() => setCustomRows((prev) => (
                  prev.length <= 1 ? [{ key: '', value: '' }] : prev.filter((_, i) => i !== idx)
                ))}
                className="text-xs text-rose-600 hover:underline px-2"
              >
                {t('common.delete')}
              </button>
            </div>
          ))}
          <button
            type="button"
            onClick={() => setCustomRows((prev) => [...prev, { key: '', value: '' }])}
            className="text-sm text-primary hover:underline"
          >
            {t('students.addCustomField')}
          </button>
        </div>
      </form>
    </div>
  );
};

export default StudentForm;
