import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Select from '../../components/Select';
import {
  ArrowRight,
  CalendarCheck,
  GraduationCap,
  Loader2,
  TriangleAlert,
  CheckCircle2,
  Users,
  AlertCircle,
  Sparkles,
  X,
} from 'lucide-react';

import { applyPromotion, fetchPromotionPreview } from '../../services/studentService';

/**
 * Passerelle « Préparer la rentrée » : passage d'année scolaire.
 * Aperçu des promotions + diplômés, exclusions éventuelles, application.
 */
const YearRolloverSettings = () => {
  const { t } = useTranslation();
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  /** @type {Record<string, boolean>} sourceClasseId → classe entière conservée */
  const [keptClasses, setKeptClasses] = useState({});
  /** @type {Record<string, string>} sourceClasseId → targetClasseId sélectionné manuellement */
  const [classMappings, setClassMappings] = useState({});
  /** @type {Record<string, string>} studentId → targetClasseId sélectionné manuellement pour orientation */
  const [studentMappings, setStudentMappings] = useState({});
  /** Ligne de classe ouverte dans la modale d'orientation individuelle */
  const [dispatchModalRow, setDispatchModalRow] = useState(null);

  const loadPreview = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchPromotionPreview();
      setPreview(data);
      setKeptClasses({});
      setClassMappings({});
      setStudentMappings({});
      setDispatchModalRow(null);
      setResult(null);
    } catch {
      setError(t('errors.loadFailed'));
      setPreview(null);
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadPreview();
  }, [loadPreview]);

  const visibleRows = (preview?.rows || []).filter((r) => r.student_count > 0);

  const loadPreviewAfterApply = useCallback(async () => {
    try {
      const data = await fetchPromotionPreview();
      setPreview(data);
    } catch {
      /* preview refresh best-effort */
    }
  }, []);

  const handleApply = async () => {
    if (!window.confirm(t('rollover.applyConfirm', {
      from: preview.from_year, to: preview.to_year,
    }))) return;
    setBusy(true);
    setError('');
    try {
      const excludeStudentIds = [];
      for (const row of visibleRows) {
        if (keptClasses[row.source_classe_id]) {
          excludeStudentIds.push(...(row.student_ids || []));
        }
      }
      const data = await applyPromotion({
        excludeStudentIds,
        classMappings,
        studentMappings,
      });
      setResult(data);
      await loadPreviewAfterApply();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8 text-center text-slate-400 text-sm flex items-center justify-center gap-2">
        <Loader2 className="w-5 h-5 animate-spin text-primary" />
        <span>{t('common.loading')}</span>
      </div>
    );
  }

  const unresolvedMissingTargets = (preview?.missing_targets || []).filter((nom) => {
    const matchingRow = visibleRows.find((r) => (r.target_nom || r.source_nom) === nom || nom.includes(r.source_nom));
    if (!matchingRow) return true;
    if (matchingRow.is_orientation_pivot && matchingRow.candidate_classes?.length > 0) return false;
    if (keptClasses[matchingRow.source_classe_id]) return false;
    if (classMappings[matchingRow.source_classe_id]) return false;
    return true;
  });
  const notReady = unresolvedMissingTargets.length > 0;

  return (
    <div className="space-y-6">
      <div className="border-b border-slate-100 pb-4">
        <div className="flex items-center gap-2">
          <CalendarCheck className="w-5 h-5 text-primary" />
          <h2 className="text-xl font-extrabold text-slate-900 tracking-tight">{t('rollover.title')}</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-500 mt-1">{t('rollover.desc')}</p>
        <p className="text-xs text-slate-400 mt-1 italic">{t('rollover.autoRule')}</p>
      </div>

      {error ? (
        <div className="flex items-center gap-2 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-xl px-4 py-3 animate-fadeIn">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {result ? (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4 space-y-1.5 animate-fadeIn">
          <div className="flex items-center gap-2 text-sm font-bold text-emerald-900">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>{t('rollover.doneTitle', { from: result.from_year, to: result.to_year })}</span>
          </div>
          <p className="text-xs sm:text-sm text-emerald-800/90 leading-relaxed">
            {t('rollover.doneSummary', {
              promoted: result.promoted,
              graduated: result.graduated,
              skipped: result.skipped_repeaters,
              copied: result.copied_class_amounts,
            })}
          </p>
          {result.pending_orientation > 0 && (
            <p className="text-xs font-semibold text-purple-800 bg-purple-50 border border-purple-200 rounded-lg px-3 py-1.5 inline-block">
              {t('rollover.donePendingOrientation', {
                count: result.pending_orientation,
                defaultValue: `${result.pending_orientation} élève(s) promu(s) en attente de choix de classe/filière à la rentrée.`,
              })}
            </p>
          )}
          {result.auto_repeaters > 0 ? (
            <p className="text-xs font-semibold text-amber-800">
              {t('rollover.autoRepeaters', { count: result.auto_repeaters })}
            </p>
          ) : null}
        </div>
      ) : null}

      {preview ? (
        <div className="space-y-5">
          {/* Transition Pipeline Banner */}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200/90 bg-gradient-to-r from-blue-50/70 via-indigo-50/50 to-slate-50/70 p-4 shadow-2xs">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary/10 text-primary flex items-center justify-center font-bold">
                <CalendarCheck className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-2.5">
                <span className="text-sm sm:text-base font-extrabold text-slate-900 font-mono">
                  {preview.from_year}
                </span>
                <ArrowRight className="w-4 h-4 text-slate-400" />
                <span className="text-sm sm:text-base font-extrabold text-primary font-mono">
                  {preview.to_year}
                </span>
              </div>
            </div>

            <div className="flex flex-wrap gap-2 text-xs font-semibold">
              <span className="px-3 py-1 rounded-full bg-blue-100/80 text-blue-800 border border-blue-200">
                {t('rollover.promoteCount', { count: preview.promote_count })}
              </span>
              {preview.hold_count > 0 ? (
                <span className="px-3 py-1 rounded-full bg-amber-100/80 text-amber-900 border border-amber-200">
                  {t('rollover.holdCount', { count: preview.hold_count })}
                </span>
              ) : null}
              <span className="px-3 py-1 rounded-full bg-emerald-100/80 text-emerald-800 border border-emerald-200 flex items-center gap-1">
                <GraduationCap className="w-3.5 h-3.5" />
                {t('rollover.graduateCount', { count: preview.graduate_count })}
              </span>
              {preview.unassigned_active_students > 0 ? (
                <span className="px-3 py-1 rounded-full bg-slate-200 text-slate-700">
                  {t('rollover.unassigned', { count: preview.unassigned_active_students })}
                </span>
              ) : null}
            </div>
          </div>

          {notReady ? (
            <div className="rounded-2xl border border-amber-200 bg-amber-50/80 p-4 flex gap-3 animate-fadeIn">
              <TriangleAlert className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
              <div className="text-xs sm:text-sm text-amber-900">
                <p className="font-bold">{t('rollover.missingTitle')}</p>
                <p className="mt-0.5 text-amber-800">{t('rollover.missingHint')}</p>
                <ul className="list-disc ml-4 mt-1.5 font-semibold">
                  {unresolvedMissingTargets.map((nom) => (
                    <li key={nom}>{nom}</li>
                  ))}
                </ul>
              </div>
            </div>
          ) : null}

          {visibleRows.length === 0 ? (
            <div className="p-8 text-center rounded-2xl border border-slate-200 bg-slate-50 text-slate-400 text-xs sm:text-sm">
              {t('rollover.nothing')}
            </div>
          ) : (
            <div className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-xs">
              <div className="overflow-x-auto">
                <table className="min-w-full text-xs sm:text-sm">
                  <thead className="bg-slate-50/90 border-b border-slate-200/80 text-[11px] uppercase tracking-wider font-bold text-slate-500">
                    <tr>
                      <th className="text-left px-4 py-3">{t('rollover.source')}</th>
                      <th className="text-left px-4 py-3">{t('rollover.target')}</th>
                      <th className="text-right px-4 py-3">{t('rollover.students')}</th>
                      <th className="text-center px-4 py-3">{t('rollover.keepColumn')}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {visibleRows.map((row) => {
                      const kept = Boolean(keptClasses[row.source_classe_id]);
                      const defaultPivotVal = row.is_orientation_pivot ? 'PENDING' : (row.missing ? '' : String(row.target_classe_id || ''));
                      const currentMappedId = classMappings[row.source_classe_id] ?? defaultPivotVal;
                      const hasCandidates = Array.isArray(row.candidate_classes) && row.candidate_classes.length > 0;
                      const rowStudentIds = new Set((row.students_detail || []).map((s) => s.id));
                      const individualMappedCount = Object.entries(studentMappings).filter(
                        ([id, val]) => rowStudentIds.has(Number(id)) && val && val !== 'PENDING',
                      ).length;

                      return (
                        <tr key={row.source_classe_id} className="hover:bg-slate-50/60 transition-colors">
                          <td className="py-3 px-4 font-bold text-slate-900 whitespace-nowrap">
                            <div className="flex items-center gap-2 flex-nowrap">
                              <span className="whitespace-nowrap">{row.source_nom}</span>
                              {row.is_orientation_pivot && (
                                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-purple-50 text-purple-700 border border-purple-200 whitespace-nowrap shrink-0">
                                  <Sparkles size={11} className="text-purple-600 shrink-0" />
                                  {t('rollover.orientationStage', 'Palier d’orientation')}
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="py-3 px-4">
                            {row.graduating ? (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                                <GraduationCap size={14} className="text-emerald-600" />
                                {t('rollover.graduating')}
                              </span>
                            ) : hasCandidates && (row.missing || classMappings[row.source_classe_id] || row.is_orientation_pivot) ? (
                              <div className="flex flex-wrap items-center gap-2">
                                <Select
                                  value={currentMappedId}
                                  onChange={(e) => setClassMappings((prev) => ({
                                    ...prev,
                                    [row.source_classe_id]: e.target.value,
                                  }))}
                                  className="px-2.5 py-1 rounded-xl border border-slate-300 text-xs font-semibold bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
                                >
                                  {row.is_orientation_pivot ? (
                                    <option value="PENDING">
                                      {t('rollover.pendingOrientationOption', '⏳ En attente de choix à la rentrée (Recommandé)')}
                                    </option>
                                  ) : (
                                    <option value="">{t('rollover.selectTargetClass', 'Sélectionner la classe cible...')}</option>
                                  )}
                                  {row.candidate_classes.map((c) => (
                                    <option key={c.id} value={c.id}>{c.nom}</option>
                                  ))}
                                </Select>
                                {row.missing && !classMappings[row.source_classe_id] && !row.is_orientation_pivot && (
                                  <span className="text-[11px] font-bold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full border border-amber-200">
                                    {t('rollover.actionRequired', 'Choix requis')}
                                  </span>
                                )}

                                {row.is_orientation_pivot && (
                                  <button
                                    type="button"
                                    onClick={() => setDispatchModalRow(row)}
                                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold transition-all shadow-2xs whitespace-nowrap shrink-0 cursor-pointer ${
                                      individualMappedCount > 0
                                        ? 'bg-purple-100 text-purple-900 border border-purple-300 hover:bg-purple-200'
                                        : 'bg-primary/10 hover:bg-primary hover:text-white text-primary border border-primary/20'
                                    }`}
                                  >
                                    <Users size={13} className="shrink-0" />
                                    <span>
                                      {individualMappedCount > 0
                                        ? t('rollover.dispatchedStudents', {
                                          count: individualMappedCount,
                                          total: row.student_count,
                                        })
                                        : t('rollover.dispatchStudents', {
                                          count: row.student_count,
                                        })}
                                    </span>
                                  </button>
                                )}
                              </div>
                            ) : row.missing ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-amber-50 text-amber-800 border border-amber-200">
                                <TriangleAlert size={13} className="text-amber-600" />
                                {row.target_nom || '—'} · {t('rollover.missing')}
                              </span>
                            ) : (
                              <span className="font-semibold text-slate-700">{row.target_nom}</span>
                            )}
                          </td>
                          <td className="py-3 px-4 text-right tabular-nums font-bold text-slate-800">
                            {row.student_count}
                          </td>
                          <td className="py-3 px-4 text-center">
                            {row.graduating ? (
                              <span className="text-xs text-slate-400">—</span>
                            ) : (
                              <label className="inline-flex items-center gap-2 cursor-pointer select-none">
                                <input
                                  type="checkbox"
                                  checked={kept}
                                  onChange={(e) => setKeptClasses((prev) => ({
                                    ...prev,
                                    [row.source_classe_id]: e.target.checked,
                                  }))}
                                  className="w-4 h-4 rounded text-primary focus:ring-primary border-slate-300"
                                />
                                <span className="text-xs font-medium text-slate-600">{t('rollover.keep')}</span>
                              </label>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
            <p className="text-xs text-slate-500 max-w-md">{t('rollover.applyHint')}</p>

            <button
              type="button"
              onClick={handleApply}
              disabled={busy || notReady}
              className="inline-flex items-center justify-center gap-2 bg-primary text-white px-6 py-2.5 rounded-xl text-xs sm:text-sm font-bold shadow-xs shadow-primary/25 hover:bg-primary-hover transition-all disabled:opacity-50 cursor-pointer"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <CalendarCheck className="w-4 h-4" />}
              <span>{t('rollover.applyCta', { to: preview.to_year })}</span>
            </button>
          </div>
        </div>
      ) : null}

      {/* ── Modal de répartition des élèves pour un palier d'orientation ── */}
      {dispatchModalRow && (
        <div
          className="fixed inset-0 z-[10050] flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs"
          onClick={() => setDispatchModalRow(null)}
        >
          <div
            className="w-full max-w-2xl rounded-2xl bg-white shadow-2xl border border-slate-200 p-6 space-y-4 max-h-[90vh] flex flex-col animate-in fade-in zoom-in-95 duration-150"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            {/* Header Modal */}
            <div className="flex items-start justify-between pb-3 border-b border-slate-100 shrink-0">
              <div>
                <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-purple-50 text-purple-700 border border-purple-200 text-xs font-bold mb-1">
                  <Sparkles size={12} className="text-purple-600" />
                  {t('rollover.orientationStage', 'Palier d’orientation')}
                </div>
                <h3 className="text-base font-extrabold text-slate-900">
                  {t('rollover.dispatchTitle', {
                    name: dispatchModalRow.source_nom,
                    defaultValue: `Orientation des élèves de ${dispatchModalRow.source_nom}`,
                  })}
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  {t('rollover.dispatchSub', {
                    defaultValue:
                      'Affectez individuellement chaque élève à sa filière souhaitée (Arts, Science, etc.). Les élèves seront automatiquement inscrits dans leur classe choisie lors de la promotion.',
                  })}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDispatchModalRow(null)}
                className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700 transition-colors"
                aria-label={t('common.close')}
              >
                <X size={18} />
              </button>
            </div>

            {/* Quick Actions : Tous en Classe A / Tous en Classe B */}
            <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80 flex flex-wrap items-center justify-between gap-2 shrink-0">
              <span className="text-xs font-semibold text-slate-600">
                {t('rollover.batchAssign', 'Actions rapides en lot :')}
              </span>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setStudentMappings((prev) => {
                      const next = { ...prev };
                      (dispatchModalRow.students_detail || []).forEach((st) => {
                        if (!st.is_hold) {
                          next[st.id] = 'PENDING';
                        }
                      });
                      return next;
                    });
                  }}
                  className="px-2.5 py-1 rounded-lg bg-amber-50 border border-amber-300 text-xs font-bold text-amber-800 hover:bg-amber-100 shadow-2xs transition-all"
                >
                  {t('rollover.allPending', '⏳ Tous en attente de choix')}
                </button>
                {(dispatchModalRow.candidate_classes || []).map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => {
                      setStudentMappings((prev) => {
                        const next = { ...prev };
                        (dispatchModalRow.students_detail || []).forEach((st) => {
                          if (!st.is_hold) {
                            next[st.id] = String(c.id);
                          }
                        });
                        return next;
                      });
                    }}
                    className="px-2.5 py-1 rounded-lg bg-white border border-slate-300 text-xs font-bold text-slate-700 hover:border-primary hover:text-primary hover:bg-blue-50/50 shadow-2xs transition-all"
                  >
                    {t('rollover.allToClass', { name: c.nom, defaultValue: `Tous vers ${c.nom}` })}
                  </button>
                ))}
              </div>
            </div>

            {/* Student Table */}
            <div className="flex-1 overflow-y-auto pr-1 divide-y divide-slate-100 custom-scrollbar border border-slate-100 rounded-xl">
              {(dispatchModalRow.students_detail || []).map((student) => {
                const currentTargetId =
                  studentMappings[student.id] ??
                  classMappings[dispatchModalRow.source_classe_id] ??
                  'PENDING';

                return (
                  <div
                    key={student.id}
                    className="p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/60 transition-colors"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900 text-xs sm:text-sm">{student.nom_complet}</span>
                        <span className="font-mono text-[10px] text-slate-400">({student.matricule})</span>
                      </div>
                      <div className="flex items-center gap-2 mt-1">
                        {student.moyenne != null ? (
                          <span
                            className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                              student.moyenne >= 10
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-rose-50 text-rose-700 border border-rose-200'
                            }`}
                          >
                            {student.moyenne.toFixed(2)}/20
                          </span>
                        ) : (
                          <span className="text-[11px] text-slate-400">Moyenne : —</span>
                        )}
                        <span className="text-xs text-slate-500">
                          {student.is_hold
                            ? t('rollover.studentRepeating', 'Redoublement automatique (< 10/20)')
                            : t('rollover.studentPromoted', 'Admis en classe supérieure')}
                        </span>
                      </div>
                    </div>

                    <div className="shrink-0">
                      {student.is_hold ? (
                        <span className="inline-flex items-center px-2.5 py-1 rounded-xl text-xs font-semibold bg-rose-50 text-rose-800 border border-rose-200">
                          {t('rollover.repeatingIn', {
                            name: dispatchModalRow.source_nom,
                            defaultValue: `Reste en ${dispatchModalRow.source_nom}`,
                          })}
                        </span>
                      ) : (
                        <Select
                          value={currentTargetId}
                          onChange={(e) =>
                            setStudentMappings((prev) => ({
                              ...prev,
                              [student.id]: e.target.value,
                            }))
                          }
                          className="px-3 py-1.5 rounded-xl border border-slate-300 text-xs font-bold bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20 min-w-[12rem]"
                        >
                          <option value="PENDING">
                            {t('rollover.pendingOrientationShort', '⏳ En attente de choix')}
                          </option>
                          {(dispatchModalRow.candidate_classes || []).map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.nom}
                            </option>
                          ))}
                        </Select>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Footer Modal */}
            <div className="pt-3 border-t border-slate-100 flex justify-end gap-2 shrink-0">
              <button
                type="button"
                onClick={() => setDispatchModalRow(null)}
                className="px-4 py-2 rounded-xl bg-primary text-white text-xs sm:text-sm font-bold hover:bg-primary-hover shadow-xs transition-all"
              >
                {t('common.confirm', 'Enregistrer et fermer')}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default YearRolloverSettings;
