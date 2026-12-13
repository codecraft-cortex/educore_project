import Select from './Select';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Check, Clock, Loader2, Plus, RefreshCw, X } from 'lucide-react';
import {
  adjustHeure,
  confirmHeures,
  createHeure,
  fetchHeures,
  generateHeuresFromEdt,
  generatePaie,
} from '../services/hrService';
import { fetchMatieres } from '../services/academicService';
import { fetchSchoolUsers } from '../services/authService';
import { formatMoney } from '../utils/format';

/**
 * Panneau confirmation / génération des heures enseignées (mode paie horaire).
 * mode="teacher" : l'enseignant confirme ses séances.
 * mode="admin" : génération EDT + confirmation + génération paie + ajustements.
 */
export default function TeacherHoursPanel({
  mode = 'teacher',
  canWrite = false,
  onPayslipsGenerated,
}) {
  const { t } = useTranslation();
  const now = new Date();
  const [mois, setMois] = useState(now.getMonth() + 1);
  const [annee, setAnnee] = useState(now.getFullYear());
  const [heures, setHeures] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState(() => new Set());
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [adjustId, setAdjustId] = useState(null);
  const [adjustDuree, setAdjustDuree] = useState('');
  const [adjustNotes, setAdjustNotes] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [matieres, setMatieres] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [addForm, setAddForm] = useState({
    enseignant: '',
    matiere: '',
    date: '',
    heure_debut: '08:00',
    heure_fin: '09:00',
    notes: '',
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchHeures({ mois, annee, page_size: 500 });
      setHeures(data.results || data || []);
      setSelected(new Set());
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.loadFailed'));
      setHeures([]);
    } finally {
      setLoading(false);
    }
  }, [mois, annee, t]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!canWrite || mode !== 'admin') return undefined;
    let cancelled = false;
    (async () => {
      try {
        const [matData, users] = await Promise.all([
          fetchMatieres({ page_size: 500 }),
          fetchSchoolUsers(),
        ]);
        if (cancelled) return;
        const mats = matData.results || matData || [];
        setMatieres(Array.isArray(mats) ? mats : []);
        setTeachers(
          (users || []).filter((u) => ['teacher', 'admin'].includes(u.school_role || u.role)),
        );
      } catch {
        /* options de création manuelle non bloquantes */
      }
    })();
    return () => { cancelled = true; };
  }, [canWrite, mode]);

  const byDate = useMemo(() => {
    const map = {};
    for (const h of heures) {
      const key = h.date;
      if (!map[key]) map[key] = [];
      map[key].push(h);
    }
    return Object.entries(map).sort(([a], [b]) => (a < b ? 1 : -1));
  }, [heures]);

  const pendingIds = useMemo(
    () => heures.filter((h) => h.statut === 'planifiee' || h.statut === 'ajustee').map((h) => h.id),
    [heures],
  );

  const dayTotal = (rows) => rows.reduce((s, h) => s + Number(h.duree_heures || 0), 0);

  const toggle = (id) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleConfirm = async (ids) => {
    if (!ids.length) return;
    setBusy(true);
    setMessage('');
    setError('');
    try {
      const res = await confirmHeures(ids);
      setMessage(t('hr.hoursConfirmed', { count: res.confirmed || ids.length }));
      await load();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateEdt = async () => {
    if (!canWrite) return;
    setBusy(true);
    setMessage('');
    setError('');
    try {
      const res = await generateHeuresFromEdt({ mois, annee });
      setMessage(t('hr.hoursGenerated', { count: res.created || 0 }));
      await load();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleGeneratePaie = async () => {
    if (!canWrite) return;
    setBusy(true);
    setMessage('');
    setError('');
    try {
      const res = await generatePaie({ mois, annee });
      const fixe = res.generated_fixe ?? 0;
      const horaire = res.generated_horaire ?? 0;
      if (fixe || horaire) {
        setMessage(t('hr.payslipsGeneratedMixed', {
          count: res.generated || 0,
          fixe,
          horaire,
        }));
      } else {
        setMessage(t('hr.payslipsGenerated', { count: res.generated || 0 }));
      }
      onPayslipsGenerated?.();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const openAdjust = (h) => {
    setAdjustId(h.id);
    setAdjustDuree(String(h.duree_heures ?? ''));
    setAdjustNotes(h.notes || '');
  };

  const handleAdjust = async (e) => {
    e.preventDefault();
    if (!adjustId) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      await adjustHeure(adjustId, {
        duree_heures: adjustDuree,
        notes: adjustNotes,
      });
      setMessage(t('hr.hourAdjusted'));
      setAdjustId(null);
      await load();
    } catch (err) {
      setError(err?.response?.data?.error || err?.response?.data?.detail || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleCancelHour = async (id) => {
    if (!canWrite) return;
    if (!window.confirm(t('hr.confirmCancelHour'))) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      await adjustHeure(id, { statut: 'annulee' });
      setMessage(t('hr.hourCancelled'));
      await load();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleAddSession = async (e) => {
    e.preventDefault();
    if (!canWrite) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      await createHeure({
        enseignant: Number(addForm.enseignant),
        matiere: Number(addForm.matiere),
        date: addForm.date,
        heure_debut: addForm.heure_debut.length === 5 ? `${addForm.heure_debut}:00` : addForm.heure_debut,
        heure_fin: addForm.heure_fin.length === 5 ? `${addForm.heure_fin}:00` : addForm.heure_fin,
        notes: addForm.notes || '',
        source: 'manuel',
      });
      setMessage(t('hr.hourAdded'));
      setShowAdd(false);
      setAddForm({
        enseignant: '',
        matiere: '',
        date: '',
        heure_debut: '08:00',
        heure_fin: '09:00',
        notes: '',
      });
      await load();
    } catch (err) {
      const data = err?.response?.data;
      setError(
        data?.error
        || data?.detail
        || data?.non_field_errors?.[0]
        || Object.values(data || {})?.[0]?.[0]
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const matiereLabel = (m) => {
    const name = m.nom || m.name || `#${m.id}`;
    const classe = m.classe_nom || m.classe?.nom;
    return classe ? `${name} — ${classe}` : name;
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 md:p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="font-semibold text-gray-900 flex items-center gap-2">
            <Clock className="w-4 h-4 text-primary" />
            {t('hr.hoursTitle')}
          </h3>
          <p className="text-sm text-slate-500 mt-0.5">{t('hr.hoursLede')}</p>
          {mode === 'admin' ? (
            <p className="text-xs text-slate-500 mt-1">
              {t('hr.hoursRatesHint')}{' '}
              <Link to="/subjects" className="text-primary font-medium hover:underline">
                {t('nav.subjects')}
              </Link>
              {' · '}
              <Link to="/settings" className="text-primary font-medium hover:underline">
                {t('settings.payMode')}
              </Link>
            </p>
          ) : null}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select
            value={mois}
            onChange={(e) => setMois(Number(e.target.value))}
            className="px-2 py-1.5 border border-slate-200 rounded-lg text-sm"
          >
            {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
              <option key={m} value={m}>{m.toString().padStart(2, '0')}</option>
            ))}
          </Select>
          <input
            type="number"
            value={annee}
            onChange={(e) => setAnnee(Number(e.target.value))}
            className="w-24 px-2 py-1.5 border border-slate-200 rounded-lg text-sm"
          />
          <button
            type="button"
            onClick={load}
            className="p-2 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
            aria-label={t('common.refresh')}
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {mode === 'admin' && canWrite ? (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={handleGenerateEdt}
            className="px-3 py-2 rounded-lg text-sm font-medium bg-slate-900 text-white disabled:opacity-50"
          >
            {t('hr.generateFromEdt')}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => setShowAdd(true)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border border-slate-300 text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            <Plus className="w-4 h-4" />
            {t('hr.addHourSession')}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={handleGeneratePaie}
            className="px-3 py-2 rounded-lg text-sm font-medium bg-primary text-white disabled:opacity-50"
          >
            {t('hr.generatePayslips')}
          </button>
        </div>
      ) : null}

      {message ? (
        <p className="text-sm text-green-700 bg-green-50 border border-green-100 rounded-lg px-3 py-2">{message}</p>
      ) : null}
      {error ? (
        <p className="text-sm text-red-700 bg-red-50 border border-red-100 rounded-lg px-3 py-2">{error}</p>
      ) : null}

      {pendingIds.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy || selected.size === 0}
            onClick={() => handleConfirm([...selected])}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border border-primary text-primary disabled:opacity-50"
          >
            <Check className="w-4 h-4" />
            {t('hr.confirmSelected')}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => handleConfirm(pendingIds)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium bg-primary text-white disabled:opacity-50"
          >
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
            {t('hr.confirmMonth')}
          </button>
        </div>
      ) : null}

      {loading ? (
        <p className="text-sm text-slate-500">{t('common.loading')}</p>
      ) : heures.length === 0 ? (
        <p className="text-sm text-slate-500">{t('hr.noHours')}</p>
      ) : (
        <div className="space-y-4 max-h-[28rem] overflow-y-auto">
          {byDate.map(([dateKey, rows]) => (
            <div key={dateKey} className="border border-slate-100 rounded-xl overflow-hidden">
              <div className="px-3 py-2 bg-slate-50 flex justify-between text-sm font-medium text-slate-700">
                <span>{dateKey}</span>
                <span>{t('hr.dayTotal', { hours: dayTotal(rows).toFixed(2) })}</span>
              </div>
              <ul className="divide-y divide-slate-100">
                {rows.map((h) => (
                  <li key={h.id} className="px-3 py-2 flex flex-wrap items-center gap-3 text-sm">
                    {(h.statut === 'planifiee' || h.statut === 'ajustee') ? (
                      <input
                        type="checkbox"
                        checked={selected.has(h.id)}
                        onChange={() => toggle(h.id)}
                        className="rounded border-slate-300 text-primary"
                      />
                    ) : (
                      <span className="w-4" />
                    )}
                    <span className="font-medium text-slate-900 min-w-[7rem]">{h.matiere_nom}</span>
                    <span className="text-slate-500">{h.classe_nom}</span>
                    <span className="text-slate-600">
                      {String(h.heure_debut).slice(0, 5)}–{String(h.heure_fin).slice(0, 5)}
                    </span>
                    <span className="font-medium">{h.duree_heures}h</span>
                    {h.taux_horaire != null ? (
                      <span className="text-slate-500">{formatMoney(h.taux_horaire)}/h</span>
                    ) : null}
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      h.statut === 'confirmee' ? 'bg-green-100 text-green-800'
                        : h.statut === 'ajustee' ? 'bg-amber-100 text-amber-800'
                          : h.statut === 'annulee' ? 'bg-slate-100 text-slate-500'
                            : 'bg-blue-50 text-blue-800'
                    }`}>
                      {h.statut_display || h.statut}
                    </span>
                    {mode === 'admin' && canWrite && h.statut !== 'annulee' ? (
                      <div className="ml-auto flex flex-wrap gap-1">
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => openAdjust(h)}
                          className="px-2 py-1 rounded text-xs font-medium text-slate-700 hover:bg-slate-100"
                        >
                          {t('hr.adjustHour')}
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => handleCancelHour(h.id)}
                          className="px-2 py-1 rounded text-xs font-medium text-red-700 hover:bg-red-50"
                        >
                          {t('common.cancel')}
                        </button>
                      </div>
                    ) : null}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}

      {adjustId ? (
        <div className="fixed inset-0 z-[10050] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setAdjustId(null)}>
          <form
            onSubmit={handleAdjust}
            className="w-full max-w-sm rounded-2xl bg-white shadow-xl border border-slate-200 p-5 space-y-3"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <h4 className="font-semibold text-gray-900">{t('hr.adjustHour')}</h4>
              <button type="button" onClick={() => setAdjustId(null)} className="p-1.5 rounded-lg hover:bg-slate-100" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.durationHours')}</label>
              <input
                required
                type="number"
                min="0.25"
                step="0.25"
                value={adjustDuree}
                onChange={(e) => setAdjustDuree(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.notes')}</label>
              <textarea
                value={adjustNotes}
                onChange={(e) => setAdjustNotes(e.target.value)}
                rows={2}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={busy}
              className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-50"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              {t('common.save')}
            </button>
          </form>
        </div>
      ) : null}

      {showAdd ? (
        <div className="fixed inset-0 z-[10050] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowAdd(false)}>
          <form
            onSubmit={handleAddSession}
            className="w-full max-w-md max-h-[90vh] overflow-y-auto rounded-2xl bg-white shadow-xl border border-slate-200 p-5 space-y-3"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <h4 className="font-semibold text-gray-900">{t('hr.addHourSession')}</h4>
              <button type="button" onClick={() => setShowAdd(false)} className="p-1.5 rounded-lg hover:bg-slate-100" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.teacher')}</label>
              <Select
                required
                value={addForm.enseignant}
                onChange={(e) => setAddForm((f) => ({ ...f, enseignant: e.target.value }))}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="">{t('common.select')}</option>
                {teachers.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.first_name || u.last_name
                      ? `${u.first_name || ''} ${u.last_name || ''}`.trim()
                      : u.username}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.subject')}</label>
              <Select
                required
                value={addForm.matiere}
                onChange={(e) => setAddForm((f) => ({ ...f, matiere: e.target.value }))}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="">{t('common.select')}</option>
                {matieres.map((m) => (
                  <option key={m.id} value={m.id}>{matiereLabel(m)}</option>
                ))}
              </Select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.date')}</label>
              <input
                required
                type="date"
                value={addForm.date}
                onChange={(e) => setAddForm((f) => ({ ...f, date: e.target.value }))}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.startTime')}</label>
                <input
                  required
                  type="time"
                  value={addForm.heure_debut}
                  onChange={(e) => setAddForm((f) => ({ ...f, heure_debut: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.endTime')}</label>
                <input
                  required
                  type="time"
                  value={addForm.heure_fin}
                  onChange={(e) => setAddForm((f) => ({ ...f, heure_fin: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.notes')}</label>
              <textarea
                value={addForm.notes}
                onChange={(e) => setAddForm((f) => ({ ...f, notes: e.target.value }))}
                rows={2}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={busy}
              className="w-full inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-50"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
              {t('common.save')}
            </button>
          </form>
        </div>
      ) : null}
    </div>
  );
}
