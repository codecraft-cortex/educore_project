import React, { useState, useEffect } from 'react';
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
  MoreHorizontal,
  ChevronLeft,
  ChevronRight,
  Calendar,
  Bell,
  RefreshCw
} from 'lucide-react';
import { fetchClassesList } from '../../services/classesService';
import { dateLocaleFromI18n } from '../../utils/format';

const ClassesList = () => {
  const { t, i18n } = useTranslation();
  const dateLocale = dateLocaleFromI18n(i18n.language);

  const [searchTerm, setSearchTerm] = useState('');
  const [selectedYear, setSelectedYear] = useState('2024 - 2025');
  const [classesData, setClassesData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const loadClasses = async () => {
      setLoading(true);
      setError('');
      try {
        const data = await fetchClassesList({ active: true });
        const list = Array.isArray(data) ? data : data.results || [];
        const formatted = list.map((cls) => ({
          id: cls.id,
          name: cls.nom || cls.name || t('common.class'),
          level: cls.niveau_nom || cls.niveau?.nom || t('common.general'),
          levelColor: 'bg-indigo-100 text-indigo-700',
          effectif: cls.effectif_actuel ?? cls.nb_eleves ?? cls.effectif ?? 0,
          capacity: cls.effectif_max ?? cls.capacite ?? 0,
          teacher: cls.titulaire_nom || t('common.notAssigned'),
          teacherAvatar: null,
          room: cls.group_code || cls.salle || cls.section || cls.variant_code || '—',
          rate: cls.effectif_max
            ? Math.round(((cls.effectif_actuel || 0) / cls.effectif_max) * 100)
            : 0,
          isActive: cls.is_active !== false,
          system: cls.system || '',
          track: cls.track || '',
        }));
        setClassesData(formatted);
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
    };

    loadClasses();
  }, [t]);

  const filteredClasses = classesData.filter(cls =>
    cls.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    cls.level.toLowerCase().includes(searchTerm.toLowerCase()) ||
    cls.teacher.toLowerCase().includes(searchTerm.toLowerCase()) ||
    cls.room.toLowerCase().includes(searchTerm.toLowerCase())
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

  return (
    <div className="space-y-6 pb-8">
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}
      {/* ── Breadcrumb & Top Bar Header ── */}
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
            {!loading && !error && (
              <span className="ml-2 px-2 py-0.5 text-xs bg-green-100 text-green-700 font-medium rounded-full flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                API
              </span>
            )}
          </h1>
        </div>

        <div className="flex items-center space-x-3">
          {/* Année scolaire dropdown */}
          <div className="relative bg-white border border-gray-200 rounded-xl px-3 py-2 text-sm font-medium text-gray-700 flex items-center gap-2 shadow-sm cursor-pointer hover:border-gray-300">
            <Calendar className="w-4 h-4 text-gray-400" />
            <select 
              value={selectedYear} 
              onChange={(e) => setSelectedYear(e.target.value)}
              className="bg-transparent text-gray-700 font-medium focus:outline-none cursor-pointer pr-2"
            >
              <option value="2024 - 2025">2024 - 2025</option>
              <option value="2023 - 2024">2023 - 2024</option>
            </select>
          </div>

          {/* Notifications Icon Button */}
          <button className="relative p-2.5 bg-white border border-gray-200 rounded-xl text-gray-600 hover:bg-gray-50 transition-colors shadow-sm">
            <Bell className="w-4 h-4 text-gray-500" />
            <span className="absolute -top-1 -right-1 w-4 h-4 bg-red-500 text-white rounded-full text-[10px] font-bold flex items-center justify-center">5</span>
          </button>

          <Link
            to="/settings?tab=classes"
            className="bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2.5 rounded-xl font-medium text-sm flex items-center gap-2 shadow-md shadow-emerald-600/30 transition-all"
          >
            <Plus className="w-4 h-4" />
            {t('academics.newClass')}
          </Link>
        </div>
      </div>

      {/* ── KPI Cards Header ── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {/* Total classes */}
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

        {/* Élèves inscrits */}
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

        {/* Classes actives */}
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

        {/* Capacité totale */}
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

        {/* Taux d'occupation */}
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

      {/* ── Table Card ── */}
      <div className="glass-light rounded-2xl overflow-hidden">
        {/* Table Header Controls */}
        <div className="p-5 flex flex-col sm:flex-row items-center justify-between gap-4 border-b border-gray-100">
          <h2 className="text-base font-bold text-gray-900 self-start sm:self-center">
            {t('academics.classList')}
          </h2>

          <div className="flex items-center gap-3 w-full sm:w-auto">
            {/* Search Input */}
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

            {/* Filtrer Button */}
            <button className="bg-white border border-gray-200 text-gray-700 px-3.5 py-2 rounded-xl text-sm font-medium hover:bg-gray-50 transition-colors flex items-center gap-2 shadow-sm">
              <Filter className="w-4 h-4 text-gray-400" />
              {t('common.filter')}
            </button>

            {/* Export Button */}
            <button className="bg-white border border-gray-200 text-gray-700 p-2 rounded-xl text-sm font-medium hover:bg-gray-50 transition-colors shadow-sm">
              <Download className="w-4 h-4 text-gray-500" />
            </button>
          </div>
        </div>

        {/* Table List */}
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
                    <td className="py-4 px-6 font-bold text-gray-900">
                      {cls.name}
                    </td>

                    <td className="py-4 px-6">
                      <span className={`px-3 py-1 rounded-full text-xs font-semibold ${cls.levelColor}`}>
                        {cls.level}
                      </span>
                    </td>

                    <td className="py-4 px-6 text-gray-600">
                      {t('academics.studentsPerClass', { count: cls.effectif })}
                    </td>

                    <td className="py-4 px-6 text-gray-600">
                      {cls.capacity}
                    </td>

                    <td className="py-4 px-6">
                      <div className="flex items-center gap-2.5">
                        <img
                          src={cls.teacherAvatar}
                          alt={cls.teacher}
                          className="w-7 h-7 rounded-full object-cover border border-gray-200"
                        />
                        <span className="font-medium text-gray-800">{cls.teacher}</span>
                      </div>
                    </td>

                    <td className="py-4 px-6 text-gray-600">
                      {cls.room}
                    </td>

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
                        <button className="hover:text-indigo-600 transition-colors p-1">
                          <Edit3 className="w-4 h-4" />
                        </button>
                        <button className="hover:text-indigo-600 transition-colors p-1">
                          <Eye className="w-4 h-4" />
                        </button>
                        <button className="hover:text-gray-600 transition-colors p-1">
                          <MoreHorizontal className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {/* Table Footer / Pagination */}
        <div className="p-4 border-t border-gray-100 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-gray-500">
          <div>
            {t('common.displayingRange', {
              from: filteredClasses.length > 0 ? 1 : 0,
              to: filteredClasses.length,
              total: classesData.length,
            })}
          </div>

          <div className="flex items-center gap-1.5">
            <button className="p-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 disabled:opacity-50 text-gray-600">
              <ChevronLeft className="w-4 h-4" />
            </button>
            
            <button className="w-8 h-8 rounded-lg bg-emerald-600 text-white font-medium flex items-center justify-center shadow-sm">
              1
            </button>
            <button className="w-8 h-8 rounded-lg border border-gray-200 text-gray-700 font-medium hover:bg-gray-50 flex items-center justify-center">
              2
            </button>
            <button className="w-8 h-8 rounded-lg border border-gray-200 text-gray-700 font-medium hover:bg-gray-50 flex items-center justify-center">
              3
            </button>
            <span className="px-1 text-gray-400">...</span>

            <button className="p-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-600">
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ClassesList;
