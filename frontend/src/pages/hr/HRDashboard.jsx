import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Briefcase, Loader2, Search, Users } from 'lucide-react';
import { fetchAbsences, fetchContrats, fetchPersonnel } from '../../services/hrService';
import { formatDate, formatMoney } from '../../utils/format';

const HRDashboard = () => {
  const { t } = useTranslation();
  const [personnel, setPersonnel] = useState([]);
  const [contrats, setContrats] = useState([]);
  const [absences, setAbsences] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const [p, c, a] = await Promise.all([
          fetchPersonnel({ page_size: 100 }),
          fetchContrats({ page_size: 100 }),
          fetchAbsences({ statut: 'approuvee', page_size: 100 }),
        ]);
        setPersonnel(p.results || []);
        setContrats(c.results || []);
        setAbsences(a.results || []);
      } catch {
        setError(t('errors.loadHr'));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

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
        p.nom_complet?.toLowerCase().includes(q) ||
        p.matricule?.toLowerCase().includes(q) ||
        p.poste?.toLowerCase().includes(q)
    );
  }, [personnel, search]);

  const kpiCards = useMemo(() => [
    { label: t('hr.kpiStaff'), value: kpis.activeStaff, icon: Users },
    { label: t('hr.kpiActiveContracts'), value: kpis.activeContracts, icon: Briefcase },
    { label: t('hr.kpiApprovedAbsences'), value: kpis.onLeave, icon: Users },
    { label: t('hr.kpiExpiringContracts'), value: kpis.expiring, icon: Briefcase },
  ], [t, kpis]);

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('hr.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('hr.title')}</h1>
        <p className="text-sm text-gray-500 mt-1">{t('hr.lede')}</p>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
        {t('hr.readOnlyNote')}
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiCards.map((kpi) => (
          <div key={kpi.label} className="glass-light rounded-xl p-4">
            <p className="text-sm text-gray-500">{kpi.label}</p>
            <p className="text-2xl font-bold text-gray-900 mt-1">{kpi.value}</p>
          </div>
        ))}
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
            </tr>
          </thead>
          <tbody className="bg-white/60 divide-y divide-slate-100">
            {filtered.map((p) => {
              const contrat = contratByPersonnel.get(p.id);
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
                      ? `${contrat.type_contrat_display || contrat.type_contrat} · ${formatMoney(contrat.salaire_total || contrat.salaire_base)}`
                      : '—'}
                    {contrat?.date_fin && (
                      <span className="block text-xs text-slate-400">{formatDate(contrat.date_fin)}</span>
                    )}
                  </td>
                </tr>
              );
            })}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={4} className="px-6 py-10 text-center text-sm text-slate-400">{t('hr.noStaff')}</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default HRDashboard;
