import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Briefcase, Check, Download, Edit3, Loader2, Plus, Search, Users, X } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import {
  approveAbsence,
  createAbsence,
  createContrat,
  createFichePaie,
  createPersonnel,
  downloadPayslipReceipt,
  fetchAbsences,
  fetchContrats,
  fetchFichesPaie,
  fetchPersonnel,
  generatePaie,
  markPayslipPaid,
  refuseAbsence,
  updateContrat,
  updatePersonnel,
} from '../../services/hrService';
import { downloadBlob, formatDate, formatMoney, readApiError } from '../../utils/format';
import TeacherHoursPanel from '../../components/TeacherHoursPanel';

const EMPTY_FORM = {
  nom: '',
  prenom: '',
  matricule: '',
  sexe: 'M',
  type_personnel: 'enseignant',
  poste: '',
  telephone: '',
  email: '',
  date_embauche: '',
  statut: 'actif',
  type_contrat: 'cdi',
  salaire_base: '',
  date_debut: '',
  date_fin: '',
  primes: '0',
  indemnites: '0',
};

const HRDashboard = () => {
  const { t } = useTranslation();
  const { effectiveRole } = useAuth();
  const canWrite = effectiveRole === 'admin';

  const [personnel, setPersonnel] = useState([]);
  const [contrats, setContrats] = useState([]);
  const [absences, setAbsences] = useState([]);
  const [pendingAbsences, setPendingAbsences] = useState([]);
  const [fichesPaie, setFichesPaie] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [actionBusyId, setActionBusyId] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [showPaieForm, setShowPaieForm] = useState(false);
  const [showAbsenceForm, setShowAbsenceForm] = useState(false);
  const [absenceForm, setAbsenceForm] = useState({
    personnel: '',
    type_absence: 'conge_annuel',
    date_debut: '',
    date_fin: '',
    motif: '',
  });
  const [editingId, setEditingId] = useState(null);
  const [editingContratId, setEditingContratId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [paieForm, setPaieForm] = useState({
    personnel: '',
    contrat: '',
    mois: String(new Date().getMonth() + 1),
    annee: String(new Date().getFullYear()),
    salaire_base: '',
    primes: '0',
    indemnites: '0',
    heures_sup: '0',
    retenues: '0',
    cotisations: '0',
  });
  const [paieMois, setPaieMois] = useState(String(new Date().getMonth() + 1));
  const [paieAnnee, setPaieAnnee] = useState(String(new Date().getFullYear()));
  const [generateBusy, setGenerateBusy] = useState(false);
  const [generateMsg, setGenerateMsg] = useState('');

  const typeOptions = useMemo(
    () => [
      { value: 'enseignant', label: t('hr.typeTeacher') },
      { value: 'administratif', label: t('hr.typeAdmin') },
      { value: 'technique', label: t('hr.typeTech') },
      { value: 'direction', label: t('hr.typeDirection') },
      { value: 'surveillance', label: t('hr.typeSurveillance') },
      { value: 'autre', label: t('hr.typeOther') },
    ],
    [t],
  );

  const contratTypes = useMemo(
    () => [
      { value: 'cdi', label: 'CDI' },
      { value: 'cdd', label: 'CDD' },
      { value: 'vacation', label: t('hr.contractVacation') },
      { value: 'stage', label: t('hr.contractIntern') },
      { value: 'temporaire', label: t('hr.contractTemp') },
    ],
    [t],
  );

  const statutOptions = useMemo(
    () => [
      { value: 'actif', label: t('hr.statusActive', { defaultValue: 'En activité' }) },
      { value: 'conge', label: t('hr.statusLeave', { defaultValue: 'En congé' }) },
      { value: 'suspendu', label: t('hr.statusSuspended', { defaultValue: 'Suspendu' }) },
      { value: 'demission', label: t('hr.statusResigned', { defaultValue: 'Démissionnaire' }) },
      { value: 'licencie', label: t('hr.statusFired', { defaultValue: 'Licencié' }) },
      { value: 'retraite', label: t('hr.statusRetired', { defaultValue: 'Retraité' }) },
    ],
    [t],
  );

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [p, c, a, pending, paie] = await Promise.all([
        fetchPersonnel({ page_size: 100 }),
        fetchContrats({ page_size: 100 }),
        fetchAbsences({ statut: 'approuvee', page_size: 100 }),
        fetchAbsences({ statut: 'en_attente', page_size: 50 }),
        fetchFichesPaie({ page_size: 50, ordering: '-annee,-mois' }),
      ]);
      setPersonnel(p.results || []);
      setContrats(c.results || []);
      setAbsences(a.results || []);
      setPendingAbsences(pending.results || []);
      setFichesPaie(paie.results || []);
      setError('');
    } catch {
      setError(t('errors.loadHr'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    load();
  }, [load]);

  const contratByPersonnel = useMemo(() => {
    const map = new Map();
    contrats.forEach((c) => {
      if (!map.has(c.personnel) || c.statut === 'actif') map.set(c.personnel, c);
    });
    return map;
  }, [contrats]);

  const kpis = useMemo(() => {
    const activeStaff = personnel.filter((p) => p.statut === 'actif' || p.is_active).length;
    const activeContracts = contrats.filter((c) => c.statut === 'actif' || !c.is_expired).length;
    const onLeave = absences.length;
    const expiring = contrats.filter((c) => {
      if (!c.date_fin) return false;
      const end = new Date(c.date_fin);
      const in30 = new Date();
      in30.setDate(in30.getDate() + 30);
      return end <= in30 && end >= new Date();
    }).length;
    return { activeStaff, activeContracts, onLeave, expiring };
  }, [personnel, contrats, absences]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return personnel;
    return personnel.filter(
      (p) =>
        p.nom_complet?.toLowerCase().includes(q)
        || p.matricule?.toLowerCase().includes(q)
        || p.poste?.toLowerCase().includes(q),
    );
  }, [personnel, search]);

  const kpiCards = useMemo(() => [
    { label: t('hr.kpiStaff'), value: kpis.activeStaff, icon: Users },
    { label: t('hr.kpiActiveContracts'), value: kpis.activeContracts, icon: Briefcase },
    { label: t('hr.kpiApprovedAbsences'), value: kpis.onLeave, icon: Users },
    { label: t('hr.kpiExpiringContracts'), value: kpis.expiring, icon: Briefcase },
  ], [t, kpis]);

  const closeForm = () => {
    setShowForm(false);
    setEditingId(null);
    setEditingContratId(null);
    setForm(EMPTY_FORM);
  };

  const openCreate = () => {
    setEditingId(null);
    setEditingContratId(null);
    setForm(EMPTY_FORM);
    setShowForm(true);
  };

  const openEdit = (p) => {
    const contrat = contratByPersonnel.get(p.id);
    setEditingId(p.id);
    setEditingContratId(contrat?.id || null);
    setForm({
      nom: p.nom || '',
      prenom: p.prenom || '',
      matricule: p.matricule || '',
      sexe: p.sexe || 'M',
      type_personnel: p.type_personnel || 'enseignant',
      poste: p.poste || '',
      telephone: p.telephone || '',
      email: p.email || '',
      date_embauche: p.date_embauche || '',
      statut: p.statut || 'actif',
      type_contrat: contrat?.type_contrat || 'cdi',
      salaire_base: contrat?.salaire_base != null ? String(contrat.salaire_base) : '',
      date_debut: contrat?.date_debut || '',
      date_fin: contrat?.date_fin || '',
      primes: contrat?.primes != null ? String(contrat.primes) : '0',
      indemnites: contrat?.indemnites != null ? String(contrat.indemnites) : '0',
    });
    setShowForm(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.nom.trim() || !form.prenom.trim()) return;
    setBusy(true);
    setError('');
    try {
      const personnelPayload = {
        nom: form.nom.trim(),
        prenom: form.prenom.trim(),
        sexe: form.sexe,
        type_personnel: form.type_personnel,
        poste: form.poste.trim(),
        telephone: form.telephone.trim(),
        email: form.email.trim(),
        date_embauche: form.date_embauche || null,
        statut: form.statut,
        is_active: form.statut === 'actif',
      };

      let personnelId = editingId;
      if (editingId) {
        await updatePersonnel(editingId, {
          ...personnelPayload,
          ...(form.matricule.trim() ? { matricule: form.matricule.trim() } : {}),
        });
      } else {
        const matricule = form.matricule.trim()
          || `EMP-${Date.now().toString(36).toUpperCase()}`;
        const created = await createPersonnel({
          ...personnelPayload,
          matricule,
        });
        personnelId = created.id;
      }

      const salary = Number(form.salaire_base);
      if (salary > 0 && form.date_debut) {
        const contratPayload = {
          personnel: personnelId,
          type_contrat: form.type_contrat,
          statut: 'actif',
          date_debut: form.date_debut,
          date_fin: form.date_fin || null,
          salaire_base: salary,
          primes: Number(form.primes) || 0,
          indemnites: Number(form.indemnites) || 0,
        };
        if (editingContratId) {
          await updateContrat(editingContratId, contratPayload);
        } else {
          await createContrat(contratPayload);
        }
      }

      closeForm();
      await load();
    } catch (err) {
      const data = err.response?.data;
      const msg = data?.matricule?.[0]
        || data?.detail
        || data?.non_field_errors?.[0]
        || t('errors.saveFailed');
      setError(msg);
    } finally {
      setBusy(false);
    }
  };

  const absenceTypes = useMemo(
    () => [
      { value: 'conge_annuel', label: t('hr.absenceAnnual') },
      { value: 'conge_maladie', label: t('hr.absenceSick') },
      { value: 'conge_maternite', label: t('hr.absenceMaternity') },
      { value: 'absence_justifiee', label: t('hr.absenceJustified') },
      { value: 'absence_injustifiee', label: t('hr.absenceUnjustified') },
      { value: 'mission', label: t('hr.absenceMission') },
      { value: 'formation', label: t('hr.absenceTraining') },
      { value: 'autre', label: t('hr.absenceOther') },
    ],
    [t],
  );

  const openAbsenceForm = () => {
    setAbsenceForm({
      personnel: personnel[0] ? String(personnel[0].id) : '',
      type_absence: 'conge_annuel',
      date_debut: '',
      date_fin: '',
      motif: '',
    });
    setShowAbsenceForm(true);
  };

  const handleCreateAbsence = async (e) => {
    e.preventDefault();
    if (!canWrite) return;
    setBusy(true);
    setError('');
    try {
      await createAbsence({
        personnel: Number(absenceForm.personnel),
        type_absence: absenceForm.type_absence,
        date_debut: absenceForm.date_debut,
        date_fin: absenceForm.date_fin,
        motif: absenceForm.motif.trim(),
        statut: 'en_attente',
      });
      setShowAbsenceForm(false);
      await load();
    } catch (err) {
      const data = err.response?.data;
      setError(
        data?.detail
        || data?.error
        || data?.non_field_errors?.[0]
        || Object.values(data || {})?.[0]?.[0]
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const handleAbsenceAction = async (id, action) => {
    if (!canWrite) return;
    setActionBusyId(`abs-${id}`);
    setError('');
    try {
      if (action === 'approve') await approveAbsence(id);
      else await refuseAbsence(id);
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setActionBusyId(null);
    }
  };

  const handleMarkPayslipPaid = async (id) => {
    if (!canWrite) return;
    setActionBusyId(`paie-${id}`);
    setError('');
    try {
      await markPayslipPaid(id, { payment_method: 'virement' });
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setActionBusyId(null);
    }
  };

  const handleDownloadPayslipReceipt = async (f) => {
    setActionBusyId(`recu-${f.id}`);
    setError('');
    try {
      const blob = await downloadPayslipReceipt(f.id);
      const name = (f.personnel_nom || 'personnel').replace(/\s+/g, '_');
      downloadBlob(blob, `recu_paie_${name}_${String(f.mois).padStart(2, '0')}_${f.annee}.pdf`);
    } catch (err) {
      setError(await readApiError(err, t('errors.downloadFailed')));
    } finally {
      setActionBusyId(null);
    }
  };

  const handleGenerateMonthlyPaie = async () => {
    if (!canWrite) return;
    setGenerateBusy(true);
    setGenerateMsg('');
    setError('');
    try {
      const res = await generatePaie({
        mois: Number(paieMois),
        annee: Number(paieAnnee),
      });
      const fixe = res.generated_fixe ?? 0;
      const horaire = res.generated_horaire ?? 0;
      if (fixe || horaire) {
        setGenerateMsg(t('hr.payslipsGeneratedMixed', {
          count: res.generated || 0,
          fixe,
          horaire,
        }));
      } else {
        setGenerateMsg(t('hr.payslipsGenerated', { count: res.generated || 0 }));
      }
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setGenerateBusy(false);
    }
  };

  const activeContratsForPersonnel = useMemo(() => {
    if (!paieForm.personnel) return [];
    return contrats.filter(
      (c) => String(c.personnel) === String(paieForm.personnel) && c.statut === 'actif',
    );
  }, [contrats, paieForm.personnel]);

  const openPaieForm = () => {
    const first = personnel[0];
    const firstContrat = first
      ? contrats.find((c) => String(c.personnel) === String(first.id) && c.statut === 'actif')
      : null;
    setPaieForm({
      personnel: first ? String(first.id) : '',
      contrat: firstContrat ? String(firstContrat.id) : '',
      mois: String(new Date().getMonth() + 1),
      annee: String(new Date().getFullYear()),
      salaire_base: firstContrat?.salaire_base != null ? String(firstContrat.salaire_base) : '',
      primes: firstContrat?.primes != null ? String(firstContrat.primes) : '0',
      indemnites: firstContrat?.indemnites != null ? String(firstContrat.indemnites) : '0',
      heures_sup: '0',
      retenues: '0',
      cotisations: '0',
    });
    setShowPaieForm(true);
  };

  const handleCreatePayslip = async (e) => {
    e.preventDefault();
    if (!canWrite) return;
    setBusy(true);
    setError('');
    try {
      await createFichePaie({
        personnel: Number(paieForm.personnel),
        contrat: Number(paieForm.contrat),
        mois: Number(paieForm.mois),
        annee: Number(paieForm.annee),
        salaire_base: paieForm.salaire_base,
        primes: paieForm.primes || '0',
        indemnites: paieForm.indemnites || '0',
        heures_sup: paieForm.heures_sup || '0',
        retenues: paieForm.retenues || '0',
        cotisations: paieForm.cotisations || '0',
      });
      setShowPaieForm(false);
      await load();
    } catch (err) {
      const data = err.response?.data;
      setError(
        data?.non_field_errors?.[0]
        || data?.detail
        || data?.error
        || Object.values(data || {})?.[0]?.[0]
        || t('errors.saveFailed'),
      );
    } finally {
      setBusy(false);
    }
  };

  const unpaidPayslips = useMemo(
    () => fichesPaie.filter((f) => !f.is_paid),
    [fichesPaie],
  );

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('hr.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('hr.title')}</h1>
          <p className="text-sm text-gray-500 mt-1">{t('hr.lede')}</p>
        </div>
        {canWrite ? (
          <button
            type="button"
            onClick={openCreate}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-medium hover:bg-primary-hover shadow-md shadow-primary/25"
          >
            <Plus className="w-4 h-4" />
            {t('hr.addEmployee')}
          </button>
        ) : (
          <p className="text-xs text-slate-500 max-w-xs sm:text-right">{t('hr.readOnlyNote')}</p>
        )}
      </div>

      {error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      ) : null}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiCards.map((kpi) => (
          <div key={kpi.label} className="glass-light rounded-xl p-4">
            <p className="text-sm text-gray-500">{kpi.label}</p>
            <p className="text-2xl font-bold text-gray-900 mt-1">{kpi.value}</p>
          </div>
        ))}
      </div>

      <TeacherHoursPanel mode="admin" canWrite={canWrite} onPayslipsGenerated={load} />

      <div className="rounded-2xl border border-slate-200 bg-white p-4 md:p-5 space-y-3">
        <div>
          <h3 className="font-semibold text-gray-900">{t('hr.monthlyPayroll')}</h3>
          <p className="text-sm text-slate-500 mt-0.5">{t('hr.mixedPayrollHint')}</p>
          <p className="text-xs text-slate-500 mt-1">
            {t('hr.hourlyRatesHint')}{' '}
            <Link to="/settings" className="text-primary font-medium hover:underline">
              {t('settings.payMode')}
            </Link>
          </p>
        </div>
        {canWrite ? (
          <div className="flex flex-wrap items-end gap-2">
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.month')}</label>
              <select
                value={paieMois}
                onChange={(e) => setPaieMois(e.target.value)}
                className="px-2 py-1.5 border border-slate-200 rounded-lg text-sm"
              >
                {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                  <option key={m} value={String(m)}>{String(m).padStart(2, '0')}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.year')}</label>
              <input
                type="number"
                value={paieAnnee}
                onChange={(e) => setPaieAnnee(e.target.value)}
                className="w-24 px-2 py-1.5 border border-slate-200 rounded-lg text-sm"
              />
            </div>
            <button
              type="button"
              disabled={generateBusy}
              onClick={handleGenerateMonthlyPaie}
              className="px-3 py-2 rounded-lg text-sm font-medium bg-primary text-white disabled:opacity-50"
            >
              {generateBusy ? <Loader2 className="w-4 h-4 animate-spin inline" /> : null}
              {' '}
              {t('hr.generatePayslips')}
            </button>
          </div>
        ) : null}
        {generateMsg ? (
          <p className="text-sm text-green-700 bg-green-50 border border-green-100 rounded-lg px-3 py-2">{generateMsg}</p>
        ) : null}
      </div>

      <div className="glass-light rounded-xl overflow-hidden">
        <div className="p-4 border-b border-slate-200/70 flex justify-between items-center gap-3">
          <h2 className="font-bold text-gray-900">{t('hr.staffList')}</h2>
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t('hr.searchPlaceholder')}
              className="pl-9 pr-3 py-2 border border-slate-200 rounded-lg text-sm bg-white text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15"
            />
          </div>
        </div>
        <table className="min-w-full divide-y divide-slate-100">
          <thead className="bg-slate-50/80">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('hr.colStaff')}</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('hr.colRole')}</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.status')}</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('hr.colContract')}</th>
              <th className="px-6 py-3 text-right text-xs font-medium text-slate-500 uppercase tracking-wide">{t('hr.colSalary')}</th>
              {canWrite ? (
                <th className="px-6 py-3 text-center text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.actions')}</th>
              ) : null}
            </tr>
          </thead>
          <tbody className="bg-white/60 divide-y divide-slate-100">
            {filtered.map((p) => {
              const contrat = contratByPersonnel.get(p.id);
              const salary = contrat?.salaire_total ?? contrat?.salaire_base;
              return (
                <tr key={p.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-6 py-4 text-sm font-medium text-slate-900">
                    {p.nom_complet}
                    <span className="block text-xs text-slate-400">{p.matricule}</span>
                  </td>
                  <td className="px-6 py-4 text-sm text-slate-600">{p.poste || p.type_personnel_display}</td>
                  <td className="px-6 py-4 text-sm text-slate-700">{p.statut_display || p.statut}</td>
                  <td className="px-6 py-4 text-sm text-slate-600">
                    {contrat
                      ? (contrat.type_contrat_display || contrat.type_contrat)
                      : '—'}
                    {contrat?.date_fin && (
                      <span className="block text-xs text-slate-400">{formatDate(contrat.date_fin)}</span>
                    )}
                  </td>
                  <td className="px-6 py-4 text-sm text-right font-semibold text-slate-800 tabular-nums">
                    {salary != null ? formatMoney(salary) : '—'}
                  </td>
                  {canWrite ? (
                    <td className="px-6 py-4 text-center">
                      <button
                        type="button"
                        onClick={() => openEdit(p)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-primary hover:bg-primary/10"
                        title={t('common.edit')}
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                        {t('common.edit')}
                      </button>
                    </td>
                  ) : null}
                </tr>
              );
            })}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={canWrite ? 6 : 5} className="px-6 py-10 text-center text-sm text-slate-400">{t('hr.noStaff')}</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-light rounded-xl overflow-hidden">
          <div className="p-4 border-b border-slate-200/70 font-bold text-gray-900 flex items-center justify-between gap-2">
            <div>
              {t('hr.pendingAbsences')}
              {pendingAbsences.length > 0 ? (
                <span className="ml-2 text-xs font-semibold bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">
                  {pendingAbsences.length}
                </span>
              ) : null}
            </div>
            {canWrite ? (
              <button
                type="button"
                onClick={openAbsenceForm}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-primary bg-primary/10 hover:bg-primary/15"
              >
                <Plus className="w-3.5 h-3.5" />
                {t('hr.createAbsence')}
              </button>
            ) : null}
          </div>
          <ul className="divide-y divide-slate-100 bg-white/60">
            {pendingAbsences.map((a) => (
              <li key={a.id} className="px-4 py-3 text-sm flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-medium text-gray-900">{a.personnel_nom}</p>
                  <p className="text-slate-500">
                    {a.type_absence_display || a.type_absence}
                    {' · '}
                    {formatDate(a.date_debut)}
                    {a.date_fin ? ` → ${formatDate(a.date_fin)}` : ''}
                    {a.duree_jours != null ? ` · ${a.duree_jours}j` : ''}
                  </p>
                  {a.motif ? <p className="text-xs text-slate-400 mt-0.5">{a.motif}</p> : null}
                </div>
                {canWrite ? (
                  <div className="flex gap-2">
                    <button
                      type="button"
                      disabled={actionBusyId === `abs-${a.id}`}
                      onClick={() => handleAbsenceAction(a.id, 'approve')}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-emerald-700 bg-emerald-50 hover:bg-emerald-100 disabled:opacity-50"
                    >
                      {actionBusyId === `abs-${a.id}` ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                      {t('hr.approveAbsence')}
                    </button>
                    <button
                      type="button"
                      disabled={actionBusyId === `abs-${a.id}`}
                      onClick={() => handleAbsenceAction(a.id, 'refuse')}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-red-700 bg-red-50 hover:bg-red-100 disabled:opacity-50"
                    >
                      <X className="w-3.5 h-3.5" />
                      {t('hr.refuseAbsence')}
                    </button>
                  </div>
                ) : null}
              </li>
            ))}
            {pendingAbsences.length === 0 && (
              <li className="px-4 py-8 text-center text-sm text-slate-400">{t('hr.noPendingAbsences')}</li>
            )}
          </ul>
        </div>

        <div className="glass-light rounded-xl overflow-hidden">
          <div className="p-4 border-b border-slate-200/70 font-bold text-gray-900 flex items-center justify-between gap-2">
            <div>
              {t('hr.payslips')}
              {unpaidPayslips.length > 0 ? (
                <span className="ml-2 text-xs font-semibold bg-blue-100 text-blue-800 px-2 py-0.5 rounded-full">
                  {unpaidPayslips.length} {t('hr.unpaid')}
                </span>
              ) : null}
            </div>
            {canWrite ? (
              <button
                type="button"
                onClick={openPaieForm}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-primary bg-primary/10 hover:bg-primary/15"
              >
                <Plus className="w-3.5 h-3.5" />
                {t('hr.createPayslip')}
              </button>
            ) : null}
          </div>
          <p className="px-4 py-2 text-xs text-slate-500 bg-slate-50/80 border-b border-slate-100">
            {t('hr.payslipsHintMixed')}
          </p>
          <ul className="divide-y divide-slate-100 bg-white/60">
            {fichesPaie.slice(0, 12).map((f) => (
              <li key={f.id} className="px-4 py-3 text-sm flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-medium text-gray-900">{f.personnel_nom}</p>
                  <p className="text-slate-500">
                    {String(f.mois).padStart(2, '0')}/{f.annee}
                    {' · '}
                    {formatMoney(f.net_a_payer)}
                    {' · '}
                    {f.is_paid ? t('hr.paid') : t('hr.unpaid')}
                  </p>
                  {Array.isArray(f.lignes_horaires) && f.lignes_horaires.length > 0 ? (
                    <ul className="mt-1 text-xs text-slate-500 space-y-0.5">
                      {f.lignes_horaires.map((l) => (
                        <li key={l.id}>
                          {l.matiere_nom} ({l.classe_nom}) — {l.heures}h × {formatMoney(l.taux_horaire)} = {formatMoney(l.montant)}
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </div>
                {canWrite && !f.is_paid ? (
                  <button
                    type="button"
                    disabled={actionBusyId === `paie-${f.id}`}
                    onClick={() => handleMarkPayslipPaid(f.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-primary bg-primary/10 hover:bg-primary/15 disabled:opacity-50"
                  >
                    {actionBusyId === `paie-${f.id}` ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                    {t('hr.markPaid')}
                  </button>
                ) : null}
                {f.is_paid ? (
                  <button
                    type="button"
                    disabled={actionBusyId === `recu-${f.id}`}
                    onClick={() => handleDownloadPayslipReceipt(f)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 disabled:opacity-50"
                  >
                    {actionBusyId === `recu-${f.id}` ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                    {t('hr.downloadReceipt')}
                  </button>
                ) : null}
              </li>
            ))}
            {fichesPaie.length === 0 && (
              <li className="px-4 py-8 text-center text-sm text-slate-400">{t('hr.noPayslips')}</li>
            )}
          </ul>
        </div>
      </div>

      {showAbsenceForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowAbsenceForm(false)}>
          <div
            className="w-full max-w-md max-h-[90vh] overflow-y-auto rounded-2xl bg-white shadow-xl border border-slate-200 p-5"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('hr.createAbsence')}</h2>
              <button type="button" onClick={() => setShowAbsenceForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateAbsence} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.employee')}</label>
                <select
                  required
                  value={absenceForm.personnel}
                  onChange={(e) => setAbsenceForm((f) => ({ ...f, personnel: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                >
                  <option value="">{t('common.select')}</option>
                  {personnel.map((p) => (
                    <option key={p.id} value={p.id}>{p.nom_complet || `${p.nom} ${p.prenom}`}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.absenceType')}</label>
                <select
                  required
                  value={absenceForm.type_absence}
                  onChange={(e) => setAbsenceForm((f) => ({ ...f, type_absence: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                >
                  {absenceTypes.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.absenceStart')}</label>
                  <input
                    required
                    type="date"
                    value={absenceForm.date_debut}
                    onChange={(e) => setAbsenceForm((f) => ({ ...f, date_debut: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.absenceEnd')}</label>
                  <input
                    required
                    type="date"
                    value={absenceForm.date_fin}
                    onChange={(e) => setAbsenceForm((f) => ({ ...f, date_fin: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.absenceReason')}</label>
                <textarea
                  value={absenceForm.motif}
                  onChange={(e) => setAbsenceForm((f) => ({ ...f, motif: e.target.value }))}
                  rows={2}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div className="flex gap-2 pt-2">
                <button
                  type="submit"
                  disabled={busy}
                  className="flex-1 inline-flex justify-center items-center gap-2 px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-medium disabled:opacity-50"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
                  {t('common.save')}
                </button>
                <button
                  type="button"
                  onClick={() => setShowAbsenceForm(false)}
                  className="px-4 py-2.5 rounded-xl border border-slate-200 text-sm"
                >
                  {t('common.cancel')}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {showPaieForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setShowPaieForm(false)}>
          <div
            className="w-full max-w-md max-h-[90vh] overflow-y-auto rounded-2xl bg-white shadow-xl border border-slate-200 p-5"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('hr.createPayslip')}</h2>
              <button type="button" onClick={() => setShowPaieForm(false)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreatePayslip} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.employee')}</label>
                <select
                  required
                  value={paieForm.personnel}
                  onChange={(e) => {
                    const pid = e.target.value;
                    const c = contrats.find((x) => String(x.personnel) === pid && x.statut === 'actif');
                    setPaieForm((f) => ({
                      ...f,
                      personnel: pid,
                      contrat: c ? String(c.id) : '',
                      salaire_base: c?.salaire_base != null ? String(c.salaire_base) : f.salaire_base,
                      primes: c?.primes != null ? String(c.primes) : f.primes,
                      indemnites: c?.indemnites != null ? String(c.indemnites) : f.indemnites,
                    }));
                  }}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                >
                  <option value="">{t('common.select')}</option>
                  {personnel.map((p) => (
                    <option key={p.id} value={p.id}>{p.nom_complet || `${p.nom} ${p.prenom}`}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.contract')}</label>
                <select
                  required
                  value={paieForm.contrat}
                  onChange={(e) => {
                    const c = contrats.find((x) => String(x.id) === e.target.value);
                    setPaieForm((f) => ({
                      ...f,
                      contrat: e.target.value,
                      salaire_base: c?.salaire_base != null ? String(c.salaire_base) : f.salaire_base,
                    }));
                  }}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                >
                  <option value="">{t('common.select')}</option>
                  {activeContratsForPersonnel.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.type_contrat} · {formatMoney(c.salaire_base)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.month')}</label>
                  <input
                    required
                    type="number"
                    min={1}
                    max={12}
                    value={paieForm.mois}
                    onChange={(e) => setPaieForm((f) => ({ ...f, mois: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.year')}</label>
                  <input
                    required
                    type="number"
                    min={2020}
                    value={paieForm.annee}
                    onChange={(e) => setPaieForm((f) => ({ ...f, annee: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.baseSalary')}</label>
                <input
                  required
                  type="number"
                  min={0}
                  step="1"
                  value={paieForm.salaire_base}
                  onChange={(e) => setPaieForm((f) => ({ ...f, salaire_base: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.bonuses')}</label>
                  <input
                    type="number"
                    min={0}
                    step="1"
                    value={paieForm.primes}
                    onChange={(e) => setPaieForm((f) => ({ ...f, primes: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.allowances')}</label>
                  <input
                    type="number"
                    min={0}
                    step="1"
                    value={paieForm.indemnites}
                    onChange={(e) => setPaieForm((f) => ({ ...f, indemnites: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.overtime')}</label>
                  <input
                    type="number"
                    min={0}
                    step="1"
                    value={paieForm.heures_sup}
                    onChange={(e) => setPaieForm((f) => ({ ...f, heures_sup: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.deductions')}</label>
                  <input
                    type="number"
                    min={0}
                    step="1"
                    value={paieForm.retenues}
                    onChange={(e) => setPaieForm((f) => ({ ...f, retenues: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.contributions')}</label>
                <input
                  type="number"
                  min={0}
                  step="1"
                  value={paieForm.cotisations}
                  onChange={(e) => setPaieForm((f) => ({ ...f, cotisations: e.target.value }))}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div className="flex gap-2 pt-2">
                <button
                  type="submit"
                  disabled={busy}
                  className="flex-1 inline-flex justify-center items-center gap-2 px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-medium disabled:opacity-50"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
                  {t('common.save')}
                </button>
                <button
                  type="button"
                  onClick={() => setShowPaieForm(false)}
                  className="px-4 py-2.5 rounded-xl border border-slate-200 text-sm"
                >
                  {t('common.cancel')}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {showForm ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={closeForm}>
          <div
            className="w-full max-w-lg max-h-[90vh] overflow-y-auto rounded-2xl bg-white shadow-xl border border-slate-200 p-5"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">
                {editingId ? t('hr.editEmployee') : t('hr.addEmployee')}
              </h2>
              <button type="button" onClick={closeForm} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldLastName')}</label>
                  <input
                    required
                    value={form.nom}
                    onChange={(e) => setForm((f) => ({ ...f, nom: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldFirstName')}</label>
                  <input
                    required
                    value={form.prenom}
                    onChange={(e) => setForm((f) => ({ ...f, prenom: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldMatricule')}</label>
                  <input
                    value={form.matricule}
                    onChange={(e) => setForm((f) => ({ ...f, matricule: e.target.value }))}
                    placeholder={t('hr.matriculeAuto')}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldGender')}</label>
                  <select
                    value={form.sexe}
                    onChange={(e) => setForm((f) => ({ ...f, sexe: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                  >
                    <option value="M">{t('common.male')}</option>
                    <option value="F">{t('common.female')}</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldType')}</label>
                  <select
                    value={form.type_personnel}
                    onChange={(e) => setForm((f) => ({ ...f, type_personnel: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                  >
                    {typeOptions.map((o) => (
                      <option key={o.value} value={o.value}>{o.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldPost')}</label>
                  <input
                    value={form.poste}
                    onChange={(e) => setForm((f) => ({ ...f, poste: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    placeholder={t('hr.postPlaceholder')}
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.phone')}</label>
                  <input
                    value={form.telephone}
                    onChange={(e) => setForm((f) => ({ ...f, telephone: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.email')}</label>
                  <input
                    type="email"
                    value={form.email}
                    onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldHireDate')}</label>
                  <input
                    type="date"
                    value={form.date_embauche}
                    onChange={(e) => setForm((f) => ({ ...f, date_embauche: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.status')}</label>
                  <select
                    value={form.statut}
                    onChange={(e) => setForm((f) => ({ ...f, statut: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                  >
                    {statutOptions.map((o) => (
                      <option key={o.value} value={o.value}>{o.label}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-3 space-y-3">
                <p className="text-xs font-semibold text-slate-600 uppercase tracking-wide">
                  {editingContratId ? t('hr.editContract') : t('hr.contractOptional')}
                </p>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.colContract')}</label>
                    <select
                      value={form.type_contrat}
                      onChange={(e) => setForm((f) => ({ ...f, type_contrat: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                    >
                      {contratTypes.map((o) => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.colSalary')}</label>
                    <input
                      type="number"
                      min="0"
                      value={form.salaire_base}
                      onChange={(e) => setForm((f) => ({ ...f, salaire_base: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                      placeholder="0"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.bonuses')}</label>
                    <input
                      type="number"
                      min="0"
                      value={form.primes}
                      onChange={(e) => setForm((f) => ({ ...f, primes: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.allowances')}</label>
                    <input
                      type="number"
                      min="0"
                      value={form.indemnites}
                      onChange={(e) => setForm((f) => ({ ...f, indemnites: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldContractStart')}</label>
                    <input
                      type="date"
                      value={form.date_debut}
                      onChange={(e) => setForm((f) => ({ ...f, date_debut: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('hr.fieldContractEnd')}</label>
                    <input
                      type="date"
                      value={form.date_fin}
                      onChange={(e) => setForm((f) => ({ ...f, date_fin: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <p className="text-[11px] text-slate-400">{t('hr.contractHint')}</p>
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full mt-1 inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60"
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

export default HRDashboard;
