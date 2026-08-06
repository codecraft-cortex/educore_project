import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { GraduationCap, Save, CheckCircle, AlertTriangle } from 'lucide-react';
import ImportExcelButton from '../../components/ImportExcelButton';
import api from '../../services/api';
import {
  downloadStructureTemplate,
  importStructureFile,
} from '../../services/academicService';
import { formatImportResultMessage } from '../../services/excelImportService';
import { downloadBlob } from '../../utils/format';
import {
  fetchClassCatalog,
  fetchClassOffers,
  syncClassOffers,
  offerKey,
} from '../../services/catalogService';
import { localizedLabel } from '../../utils/localizedLabel';

const TRACK_ORDER = ['general', 'technical_cap', 'technical_second'];

const ClassStructureSettings = ({ isAdmin, currentYear }) => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');
  const [warnings, setWarnings] = useState([]);
  const [educationSystem, setEducationSystem] = useState('');
  const [form4Mode, setForm4Mode] = useState('');
  const [levels, setLevels] = useState([]);
  const [selected, setSelected] = useState(() => new Set());
  const [year, setYear] = useState(currentYear || '2025-2026');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [catalog, offersData] = await Promise.all([
        fetchClassCatalog(),
        fetchClassOffers(year),
      ]);
      setEducationSystem(catalog.education_system || '');
      setForm4Mode(catalog.form4_mode || '');
      setLevels(catalog.levels || []);
      setYear(offersData.annee_scolaire || catalog.current_year || year);
      const next = new Set();
      (offersData.offers || [])
        .filter((o) => o.is_active)
        .forEach((o) => {
          next.add(offerKey(o.catalog_level_id, o.catalog_variant_id, o.group_code));
        });
      setSelected(next);
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [year]);

  const grouped = useMemo(() => {
    const bySystem = {};
    for (const level of levels) {
      const sys = level.system;
      if (!bySystem[sys]) bySystem[sys] = {};
      const track = level.track || 'general';
      if (!bySystem[sys][track]) bySystem[sys][track] = [];
      bySystem[sys][track].push(level);
    }
    return bySystem;
  }, [levels]);

  const toggle = (key) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const selectableItems = (level) => {
    const items = [];
    const needsVariant = level.requires_variant;
    const groups = level.groups || [];
    const variants = level.variants || [];
    const levelName = localizedLabel(level, lang);

    if (needsVariant && variants.length) {
      for (const v of variants) {
        if (groups.length) {
          for (const g of groups) {
            items.push({
              key: offerKey(level.id, v.id, g),
              label: `${levelName} · ${v.code} · ${g}`,
              payload: {
                catalog_level_id: level.id,
                catalog_variant_id: v.id,
                group_code: g,
              },
            });
          }
        } else {
          items.push({
            key: offerKey(level.id, v.id, ''),
            label: `${levelName} · ${v.code}${v.label ? ` — ${v.label}` : ''}`,
            payload: {
              catalog_level_id: level.id,
              catalog_variant_id: v.id,
              group_code: '',
            },
          });
        }
      }
      return items;
    }

    if (groups.length) {
      for (const g of groups) {
        items.push({
          key: offerKey(level.id, '', g),
          label: `${levelName} · ${g}`,
          payload: {
            catalog_level_id: level.id,
            catalog_variant_id: null,
            group_code: g,
          },
        });
      }
      return items;
    }

    items.push({
      key: offerKey(level.id, '', ''),
      label: levelName,
      payload: {
        catalog_level_id: level.id,
        catalog_variant_id: null,
        group_code: '',
      },
    });
    return items;
  };

  const handleSaveConfig = async () => {
    if (!isAdmin) return;
    setSaving(true);
    setError('');
    try {
      await api.patch('/schools/profile/', {
        education_system: educationSystem,
        form4_mode: form4Mode,
        current_year: year,
      });
      const catalog = await fetchClassCatalog();
      setLevels(catalog.levels || []);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const handleSaveOffers = async () => {
    if (!isAdmin) return;
    setSaving(true);
    setError('');
    setWarnings([]);
    try {
      await api.patch('/schools/profile/', {
        education_system: educationSystem,
        form4_mode: form4Mode,
        current_year: year,
      });
      const catalog = await fetchClassCatalog();
      setLevels(catalog.levels || []);

      const allItems = [];
      for (const level of catalog.levels || []) {
        for (const item of selectableItems(level)) {
          if (selected.has(item.key)) allItems.push(item.payload);
        }
      }
      const result = await syncClassOffers(allItems, year);
      setWarnings(result.warnings || []);
      const next = new Set();
      (result.offers || [])
        .filter((o) => o.is_active)
        .forEach((o) => {
          next.add(offerKey(o.catalog_level_id, o.catalog_variant_id, o.group_code));
        });
      setSelected(next);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <p className="p-6 text-sm text-gray-500">{t('common.loading')}</p>;
  }

  return (
    <div className="p-5 md:p-7 space-y-6 max-w-4xl">
      <div className="border-b border-slate-100 pb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
            <GraduationCap className="w-5 h-5 text-primary" />
            {t('settings.tabClasses')}
          </h2>
          <p className="text-sm text-slate-500 mt-1">{t('settings.classesLede')}</p>
        </div>
        {isAdmin ? (
          <ImportExcelButton
            label={t('common.importExcel')}
            importingLabel={t('common.importing')}
            templateLabel={t('common.importTemplate')}
            onImport={async (file) => {
              try {
                const result = await importStructureFile(file);
                alert(formatImportResultMessage(result, t));
                await load();
              } catch (err) {
                const data = err?.response?.data;
                alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
              }
            }}
            onDownloadTemplate={async () => {
              const blob = await downloadStructureTemplate();
              downloadBlob(blob, 'template_import_structure_classes.xlsx');
            }}
          />
        ) : null}
      </div>

      {error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      ) : null}

      {warnings.length > 0 ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900 space-y-1">
          <p className="font-medium flex items-center gap-2">
            <AlertTriangle className="w-4 h-4" />
            {t('settings.classesWarnings')}
          </p>
          {warnings.map((w) => (
            <p key={w.offer_id}>{w.message}</p>
          ))}
        </div>
      ) : null}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-4">
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">
            {t('settings.educationSystem')}
          </label>
          <select
            value={educationSystem}
            disabled={!isAdmin}
            onChange={(e) => setEducationSystem(e.target.value)}
            className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl bg-white text-sm disabled:bg-slate-50"
          >
            <option value="">{t('common.select')}</option>
            <option value="fr">{t('settings.systemFr')}</option>
            <option value="en">{t('settings.systemEn')}</option>
            <option value="bilingual">{t('settings.systemBilingual')}</option>
          </select>
        </div>
        {(educationSystem === 'en' || educationSystem === 'bilingual') && (
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">
              {t('settings.form4Mode')}
            </label>
            <select
              value={form4Mode}
              disabled={!isAdmin}
              onChange={(e) => setForm4Mode(e.target.value)}
              className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl bg-white text-sm disabled:bg-slate-50"
            >
              <option value="">{t('common.select')}</option>
              <option value="groups">{t('settings.form4Groups')}</option>
              <option value="stream">{t('settings.form4Stream')}</option>
            </select>
          </div>
        )}
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">
            {t('settings.schoolYear')}
          </label>
          <input
            value={year}
            disabled={!isAdmin}
            onChange={(e) => setYear(e.target.value)}
            className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl bg-white text-sm disabled:bg-slate-50"
          />
        </div>
      </div>

      {isAdmin ? (
        <button
          type="button"
          onClick={handleSaveConfig}
          disabled={saving}
          className="text-sm text-primary font-medium hover:underline disabled:opacity-50"
        >
          {t('settings.applySystemConfig')}
        </button>
      ) : (
        <p className="text-sm text-gray-500">{t('settings.readOnlySchool')}</p>
      )}

      <div className="space-y-6">
        {Object.keys(grouped).length === 0 ? (
          <p className="text-sm text-gray-500">{t('settings.classesPickSystem')}</p>
        ) : (
          Object.entries(grouped).map(([sys, tracks]) => (
            <section key={sys} className="space-y-4">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
                {sys === 'fr' ? t('settings.systemFr') : t('settings.systemEn')}
              </h3>
              {TRACK_ORDER.filter((tr) => tracks[tr]?.length).map((track) => (
                <div key={track} className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm shadow-slate-900/5">
                  <div className="px-4 py-3 border-b border-slate-100 bg-slate-50/80">
                    <h4 className="font-semibold text-gray-900 text-sm">
                      {t(`settings.track_${track}`, { defaultValue: track })}
                    </h4>
                  </div>
                  <div className="divide-y divide-slate-100">
                    {tracks[track].map((level) => {
                      const items = selectableItems(level);
                      return (
                        <div key={level.id} className="px-4 py-3.5">
                          <p className="text-sm font-semibold text-gray-800 mb-2.5">
                            {localizedLabel(level, lang)}
                            <span className="ml-2 text-[11px] font-medium uppercase tracking-wide text-slate-400">
                              {level.cycle === 'first'
                                ? t('settings.cycleFirst')
                                : t('settings.cycleSecond')}
                            </span>
                          </p>
                          <div className="flex flex-wrap gap-2">
                            {items.map((item) => {
                              const on = selected.has(item.key);
                              return (
                                <label
                                  key={item.key}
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
                                    onChange={() => toggle(item.key)}
                                    className="rounded border-slate-300 text-primary focus:ring-primary"
                                  />
                                  <span>{item.label}</span>
                                </label>
                              );
                            })}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </section>
          ))
        )}
      </div>

      {isAdmin ? (
        <div className="sticky bottom-0 -mx-5 md:-mx-7 px-5 md:px-7 pt-3 pb-1 bg-gradient-to-t from-white via-white to-transparent">
          <button
            type="button"
            onClick={handleSaveOffers}
            disabled={saving || !educationSystem}
            className={`w-full sm:w-auto px-5 py-2.5 rounded-xl font-medium text-sm inline-flex items-center justify-center disabled:opacity-50 shadow-sm ${
              saved ? 'bg-green-500 text-white' : 'bg-primary text-white shadow-primary/25'
            }`}
          >
            {saved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
            {saved ? t('common.saved') : t('settings.saveClassOffers')}
          </button>
        </div>
      ) : null}
    </div>
  );
};

export default ClassStructureSettings;
