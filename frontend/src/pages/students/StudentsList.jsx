import Select from '../../components/Select';
import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Users, GraduationCap, UserCheck, Clock,
  Search, Filter, Plus, Eye, Edit, Trash2,
  TrendingUp, AlertCircle, RefreshCw
} from 'lucide-react';
import {
  ResponsiveContainer, PieChart, Pie, Cell, Tooltip,
  BarChart, Bar, XAxis, YAxis, CartesianGrid
} from 'recharts';
import { CHART, chartTooltipProps, axisTick } from '../../components/charts/chartTheme';
import { KpiTile, Panel } from '../../components/dashboard/DashKit';
import ExportMenu from '../../components/ExportMenu';
import { Skeleton as Sk } from '../../components/Loading';
import {
  fetchStudents,
  exportStudentsFile,
  deleteStudent,
} from '../../services/studentService';
import { fetchClasses, fetchDashboard } from '../../services/dashboardService';
import { fetchFeeTypes } from '../../services/financeService';
import { useAuth } from '../../context/AuthContext';
import { dateLocaleFromI18n, readApiError } from '../../utils/format';

const CHART_COLORS = CHART.palette;
const FILTER_ALL = '__all__';
const PAGE_SIZE = 25;

const PAYMENT_STATUS_KEYS = {
  'À jour': 'paymentUpToDate',
  'Up to date': 'paymentUpToDate',
  up_to_date: 'paymentUpToDate',
  'En retard': 'paymentLate',
  Late: 'paymentLate',
  late: 'paymentLate',
  'Non payé': 'paymentUnpaid',
  Unpaid: 'paymentUnpaid',
  unpaid: 'paymentUnpaid',
};

const Skeleton = (props) => <Sk {...props} />; // kit partagé (index.css .skeleton)

const StudentsList = () => {
  const { t, i18n } = useTranslation();
  const { effectiveRole } = useAuth();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const canManageStudents = effectiveRole === 'admin';

  const [searchTerm, setSearchTerm] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [filterClass, setFilterClass] = useState(FILTER_ALL);
  const [filterStatus, setFilterStatus] = useState(FILTER_ALL);
  const [filterPayment, setFilterPayment] = useState(FILTER_ALL);
  const [payableFees, setPayableFees] = useState([]);
  const [page, setPage] = useState(1);
  const [listTotal, setListTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [students, setStudents] = useState([]);
  const [classesList, setClassesList] = useState([]);
  const [classDistribution, setClassDistribution] = useState([]);
  const [genderData, setGenderData] = useState([]);
  const [exporting, setExporting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [kpis, setKpis] = useState({
    total: 0,
    paidUp: 0,
    pending: 0,
    totalClasses: 0,
    newThisMonth: 0,
  });

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(searchTerm.trim()), 300);
    return () => clearTimeout(timer);
  }, [searchTerm]);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, filterClass, filterStatus, filterPayment]);

  const loadMeta = useCallback(async () => {
    try {
      const [classesData, dashData, feesData] = await Promise.all([
        fetchClasses().catch(() => []),
        fetchDashboard().catch(() => null),
        fetchFeeTypes({ payable: true, active: true }).catch(() => []),
      ]);
      const classes = Array.isArray(classesData)
        ? classesData
        : classesData?.results ?? [];
      setClassesList(classes);

      const fees = Array.isArray(feesData) ? feesData : feesData?.results || [];
      setPayableFees(fees.filter((f) => f.is_active !== false));

      if (dashData?.eleves) {
        const total = dashData.eleves.total || 0;
        const pending = dashData.creances?.eleves_sans_paiement ?? 0;
        const paidUp = dashData.creances?.eleves_ayant_paye
          ?? Math.max(0, total - pending);
        const sexe = dashData.eleves.repartition_sexe || {};
        setKpis({
          total,
          paidUp,
          pending,
          totalClasses: dashData.eleves.total_classes || 0,
          newThisMonth: dashData.eleves.nouveaux_ce_mois || 0,
        });
        const levels = dashData.eleves.repartition_classes || [];
        setClassDistribution(
          levels.map((item, i) => ({
            name: item.name,
            count: item.value,
            color: CHART_COLORS[i % CHART_COLORS.length],
          })),
        );
        setGenderData([
          { code: 'F', value: sexe.F || 0, color: '#EC4899' },
          { code: 'M', value: sexe.M || 0, color: '#3B82F6' },
        ].filter((g) => g.value > 0));
      }
    } catch {
      /* KPIs optionnels */
    }
  }, []);

  const loadStudents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      let classeId = '';
      const isPendingFilter = filterClass === '__pending__';
      if (filterClass !== FILTER_ALL && !isPendingFilter) {
        const match = classesList.find((c) => (c.nom || c.name) === filterClass);
        if (match?.id) classeId = match.id;
      }
      const studentsData = await fetchStudents({
        search: debouncedSearch,
        classeId,
        pendingOrientation: isPendingFilter,
        status: filterStatus === FILTER_ALL ? '' : filterStatus,
        paymentFilter: filterPayment === FILTER_ALL ? '' : filterPayment,
        page,
        pageSize: PAGE_SIZE,
        lang: i18n.language,
      });
      if (studentsData?.results) {
        setStudents(studentsData.results.map((s) => ({
          id: s.id,
          matricule: s.matricule,
          firstName: s.prenom,
          lastName: s.nom,
          class: s.classe_nom || s.classe?.nom || null,
          pendingOrientation: s.pending_orientation || null,
          gender: s.sexe || 'M',
          status: s.status || 'active',
          paymentStatus: s.payment_status || null,
          average: s.moyenne_generale || null,
        })));
        setListTotal(studentsData.count ?? studentsData.results.length);
        setTotalPages(Math.max(1, studentsData.pages || 1));
      } else {
        setStudents([]);
        setListTotal(0);
        setTotalPages(1);
      }
    } catch {
      setError(t('errors.serverConnection'));
      setStudents([]);
    } finally {
      setLoading(false);
    }
  }, [t, i18n.language, page, debouncedSearch, filterClass, filterStatus, filterPayment, classesList]);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  useEffect(() => {
    loadStudents();
  }, [loadStudents]);

  const reloadAll = useCallback(async () => {
    await loadMeta();
    await loadStudents();
  }, [loadMeta, loadStudents]);

  const EXPORT_FORMATS = {
    excel: { ext: 'xlsx', mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
    pdf: { ext: 'pdf', mime: 'application/pdf' },
    word: { ext: 'docx', mime: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' },
  };

  const handleExport = async (format = 'excel') => {
    setExporting(true);
    try {
      // Filtres UI → export ; sans filtre = tous les élèves actifs
      const filters = {};
      if (filterClass !== FILTER_ALL) {
        const cls = classesList.find(
          (c) => String(c.id) === String(filterClass) || c.nom === filterClass || c.name === filterClass,
        );
        if (cls?.id) filters.classe = cls.id;
      }
      if (searchTerm.trim()) filters.search = searchTerm.trim();
      if (filterStatus !== FILTER_ALL) filters.status = filterStatus;
      if (filterPayment !== FILTER_ALL) filters.payment_filter = filterPayment;
      filters.lang = i18n.language;

      const blob = await exportStudentsFile(filters, format);
      if (blob instanceof Blob && blob.type && blob.type.includes('application/json')) {
        const msg = await readApiError({ response: { data: blob } }, t('errors.exportFailed'));
        throw new Error(msg);
      }
      const meta = EXPORT_FORMATS[format] || EXPORT_FORMATS.excel;
      const url = window.URL.createObjectURL(new Blob([blob], { type: meta.mime }));
      const link = document.createElement('a');
      link.href = url;
      const prefix = i18n.language?.startsWith('en') ? 'student_list' : 'liste_eleves';
      link.setAttribute(
        'download',
        `${prefix}_${new Date().toISOString().slice(0, 10)}.${meta.ext}`,
      );
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      const msg = await readApiError(err, t('errors.exportFailed'));
      alert(msg);
    } finally {
      setExporting(false);
    }
  };


  const handleDelete = async (student) => {
    const name = `${student.firstName} ${student.lastName}`.trim();
    if (!window.confirm(t('students.confirmDeactivate', { name: name || student.matricule }))) {
      return;
    }
    setDeletingId(student.id);
    try {
      await deleteStudent(student.id);
      await reloadAll();
    } catch (err) {
      alert(err?.response?.data?.error || t('students.deleteFailed'));
    } finally {
      setDeletingId(null);
    }
  };

  const getStatusLabel = (status) => {
    const key = {
      active: 'students.statusEnrolled',
      pending: 'students.statusPending',
      inactive: 'students.statusInactive',
      expelled: 'students.statusExpelled',
      suspended: 'students.statusSuspended',
    }[status];
    return key ? t(key) : status;
  };

  const getPaymentLabel = (status) => {
    if (!status) return '—';
    const key = PAYMENT_STATUS_KEYS[status];
    return key ? t(`students.${key}`) : status;
  };

  const rangeFrom = listTotal === 0 ? 0 : (page - 1) * PAGE_SIZE + 1;
  const rangeTo = Math.min(page * PAGE_SIZE, listTotal);

  const pageNumbers = (() => {
    if (totalPages <= 5) return Array.from({ length: totalPages }, (_, i) => i + 1);
    const pages = new Set([1, totalPages, page, page - 1, page + 1].filter((p) => p >= 1 && p <= totalPages));
    return [...pages].sort((a, b) => a - b);
  })();

  const getStatusBadge = (status) => {
    const label = getStatusLabel(status);
    switch (status) {
      case 'active':
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200">{label}</span>;
      case 'pending':
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-amber-100 text-amber-800 border border-amber-200">{label}</span>;
      case 'expelled':
      case 'suspended':
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-rose-100 text-rose-800 border border-rose-200">{label}</span>;
      default:
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-gray-100 text-gray-800">{label}</span>;
    }
  };

  const getPaymentBadge = (status) => {
    const label = getPaymentLabel(status);
    const key = PAYMENT_STATUS_KEYS[status];
    switch (key) {
      case 'paymentUpToDate':
        return <span className="text-emerald-600 font-semibold text-xs bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">{label}</span>;
      case 'paymentLate':
        return <span className="text-amber-600 font-semibold text-xs bg-amber-50 px-2 py-0.5 rounded border border-amber-200">{label}</span>;
      case 'paymentUnpaid':
        return <span className="text-rose-600 font-semibold text-xs bg-rose-50 px-2 py-0.5 rounded border border-rose-200">{label}</span>;
      default:
        return <span className="text-gray-600 font-medium text-xs">{label}</span>;
    }
  };

  const totalCount = kpis.total || 0;
  const regularizedCount = kpis.paidUp || 0;
  const pendingCount = kpis.pending || 0;
  const newThisMonth = kpis.newThisMonth || 0;
  const totalClassesCount = kpis.totalClasses || 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 glass-light p-6 rounded-2xl">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-gray-900">{t('students.dashboardTitle')}</h1>
            <span className="bg-primary/10 text-primary text-xs font-semibold px-2.5 py-1 rounded-full">
              {t('students.badge')}
            </span>
          </div>
          <p className="text-gray-500 text-sm mt-1">
            {canManageStudents ? t('students.lede') : t('students.ledeTeacher')}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <ExportMenu
            label={exporting ? t('students.exporting') : t('students.export')}
            exporting={exporting}
            onExport={handleExport}
            options={[
              { id: 'excel', label: t('students.exportExcel') },
              { id: 'pdf', label: t('students.exportPdf') },
              { id: 'word', label: t('students.exportWord') },
            ]}
          />
          {canManageStudents ? (
            <Link
              to="/students/new"
              className="bg-primary hover:bg-primary-hover text-white px-5 py-2.5 rounded-xl font-medium transition-all shadow-md shadow-primary/25 text-sm flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              {t('students.enrollStudent')}
            </Link>
          ) : null}
        </div>
      </div>

      {error && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 px-4 py-3 rounded-xl flex items-center justify-between text-sm">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600" />
            <span>{error}</span>
          </div>
          <button onClick={reloadAll} className="flex items-center gap-1 font-semibold text-amber-900 hover:underline">
            <RefreshCw className="w-3.5 h-3.5" /> {t('common.retry')}
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <KpiTile
          tone="#6366F1"
          icon={<Users size={22} />}
          loading={loading}
          delay={0}
          label={t('students.kpiTotal')}
          value={totalCount.toLocaleString(dateLocale)}
          sub={
            <span className="inline-flex items-center">
              <TrendingUp size={13} className="mr-1" />
              {t('students.newThisMonth', { count: newThisMonth })}
            </span>
          }
          subTone="#10B981"
        />

        <KpiTile
          tone="#10B981"
          icon={<UserCheck size={22} />}
          loading={loading}
          delay={0.07}
          label={t('students.kpiRegularized')}
          value={regularizedCount.toLocaleString(dateLocale)}
          sub={t('students.regularizedHint')}
          subTone="#94A3B8"
        />

        <KpiTile
          tone="#F59E0B"
          icon={<AlertCircle size={22} />}
          loading={loading}
          delay={0.14}
          label={t('students.kpiPendingPayment')}
          value={pendingCount}
          sub={
            <span className="inline-flex items-center">
              <Clock size={13} className="mr-1" />
              {t('students.openReceivables')}
            </span>
          }
          subTone="#D97706"
        />

        <KpiTile
          tone="#06B6D4"
          icon={<GraduationCap size={22} />}
          loading={loading}
          delay={0.21}
          label={t('students.kpiClassCount')}
          value={totalClassesCount}
          sub={t('students.activeInSchool')}
          subTone="#94A3B8"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Panel
          tone={CHART.primary}
          eyebrow={t('students.ratioEyebrow')}
          title={t('students.distributionByLevel')}
          subtitle={t('students.distributionByLevelSub')}
          className="lg:col-span-2"
          delay={0.06}
        >
          <div className="dp-chart" style={{ height: 260, minHeight: 240 }}>
            {classDistribution.length === 0 ? (
              <div className="flex h-full items-center justify-center text-sm text-slate-400">
                {t('students.noDistributionData', { defaultValue: 'Répartition en cours de calcul...' })}
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={classDistribution} margin={{ top: 10, right: 10, left: -12, bottom: 0 }} barCategoryGap="28%">
                  <CartesianGrid strokeDasharray="0" vertical={false} stroke={CHART.grid} />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={axisTick} dy={6} />
                  <YAxis axisLine={false} tickLine={false} tick={axisTick} />
                  <Tooltip
                    {...chartTooltipProps((value) => [`${value} ${t('dashboard.studentsTooltip')}`, t('students.headcountLabel')])}
                  />
                  <Bar dataKey="count" radius={CHART.barRadiusTop} barSize={CHART.barSize} maxBarSize={36}>
                    {classDistribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </Panel>

        <Panel
          tone="#EC4899"
          eyebrow={t('students.mixEyebrow')}
          title={t('students.genderRatio')}
          subtitle={t('students.genderRatioSub')}
          delay={0.12}
        >
          <div className="flex items-center justify-center relative" style={{ height: 180 }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={genderData}
                  cx="50%" cy="50%"
                  innerRadius={CHART.pieInner}
                  outerRadius={CHART.pieOuter}
                  paddingAngle={CHART.piePad}
                  dataKey="value"
                  stroke="#fff"
                  strokeWidth={3}
                >
                  {genderData.map((entry, index) => (
                    <Cell key={`gender-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip {...chartTooltipProps((value) => [`${value} ${t('dashboard.studentsTooltip')}`, t('common.total')])} />
              </PieChart>
            </ResponsiveContainer>
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
              <span className="text-xl font-extrabold text-gray-900">{totalCount}</span>
              <span className="text-[10px] text-gray-400 font-medium uppercase">{t('common.students')}</span>
            </div>
          </div>
          <div className="mt-4 space-y-2 border-t border-gray-100 pt-3">
            {genderData.length === 0 ? (
              <p className="text-xs text-gray-400 text-center">{t('common.noData')}</p>
            ) : genderData.map((g) => (
              <div key={g.code} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full" style={{ background: g.color }} />
                  <span className="text-gray-600 font-medium">{g.code === 'F' ? t('common.girls') : t('common.boys')}</span>
                </div>
                <span className="font-bold text-gray-900">
                  {g.value} ({totalCount > 0 ? Math.round((g.value / totalCount) * 100) : 0}%)
                </span>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <Panel
        tone="#2563EB"
        eyebrow={t('students.directoryEyebrow')}
        title={t('students.directoryTitle')}
        subtitle={t('students.directoryLede')}
        bodyClassName="dp-body--flush"
        delay={0.18}
        action={
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
              <Search className="h-4 w-4 text-gray-400" />
            </div>
            <input
              type="text"
              className="block w-full sm:w-72 pl-10 pr-4 py-2 border border-gray-200 rounded-xl focus:ring-primary focus:border-primary text-sm bg-white shadow-sm transition-all"
              placeholder={t('students.searchPlaceholder')}
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        }
      >
        <div className="flex flex-wrap items-center gap-3 pb-4">
          <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-xl px-3 py-1.5 shadow-sm">
            <Filter className="w-4 h-4 text-gray-400" />
            <span className="text-xs text-gray-500 font-medium">{t('students.filterClass')}</span>
            <Select
              className="text-xs font-semibold text-gray-800 bg-transparent focus:outline-none cursor-pointer"
              value={filterClass}
              onChange={(e) => setFilterClass(e.target.value)}
            >
              <option value={FILTER_ALL}>{t('students.allClasses')}</option>
              <option value="__pending__">
                ⏳ {t('students.pendingOrientationFilter', 'En attente d’orientation (Sans classe)')}
              </option>
              {classesList.map((cls, idx) => (
                <option key={idx} value={cls.nom || cls.name || cls}>{cls.nom || cls.name || cls}</option>
              ))}
            </Select>
          </div>

            <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-xl px-3 py-1.5 shadow-sm">
              <span className="text-xs text-gray-500 font-medium">{t('students.filterStatus')}</span>
              <Select
                className="text-xs font-semibold text-gray-800 bg-transparent focus:outline-none cursor-pointer"
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
              >
                <option value={FILTER_ALL}>{t('students.allStatuses')}</option>
                <option value="active">{t('students.statusEnrolled')}</option>
                <option value="pending">{t('students.statusPending')}</option>
                <option value="expelled">{t('students.statusExpelled')}</option>
              </Select>
            </div>

            <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-xl px-3 py-1.5 shadow-sm max-w-xs">
              <span className="text-xs text-gray-500 font-medium whitespace-nowrap">{t('students.filterPayment')}</span>
              <Select
                className="text-xs font-semibold text-gray-800 bg-transparent focus:outline-none cursor-pointer min-w-0 truncate"
                value={filterPayment}
                onChange={(e) => setFilterPayment(e.target.value)}
              >
                <option value={FILTER_ALL}>{t('students.allPaymentFilters')}</option>
                <option value="debtor">{t('students.paymentDebtors')}</option>
                <option value="clear">{t('students.paymentClear')}</option>
                <option value="inscription_unpaid">{t('students.inscriptionUnpaid')}</option>
                <option value="inscription_paid">{t('students.inscriptionPaid')}</option>
                <option value="unpaid">{t('students.paymentUnpaid')}</option>
                <option value="late">{t('students.paymentLate')}</option>
                {payableFees.map((fee) => (
                  <React.Fragment key={fee.id}>
                    <option value={`fee_unpaid:${fee.id}`}>
                      {t('students.feeUnpaid', { name: fee.display_name || fee.name })}
                    </option>
                    <option value={`fee_paid:${fee.id}`}>
                      {t('students.feePaid', { name: fee.display_name || fee.name })}
                    </option>
                  </React.Fragment>
                ))}
              </Select>
            </div>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50/80">
              <tr>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  {t('students.colMatricule')}
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  {t('students.colStudent')}
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  {t('students.colClass')}
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  {t('students.colFileStatus')}
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  {t('students.colTuition')}
                </th>
                <th scope="col" className="relative px-6 py-3.5 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  {t('common.actions')}
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-100">
              {loading ? (
                [1, 2, 3, 4, 5].map((k) => (
                  <tr key={k}>
                    <td className="px-6 py-4"><Skeleton w={90} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={140} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={80} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={60} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={70} h={16} /></td>
                    <td className="px-6 py-4 text-right"><Skeleton w={50} h={16} /></td>
                  </tr>
                ))
              ) : students.length > 0 ? (
                students.map((student) => (
                  <tr key={student.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap text-xs font-mono font-bold text-gray-700">
                      {student.matricule}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <div className="flex-shrink-0 h-9 w-9">
                          <div className={`h-9 w-9 rounded-full flex items-center justify-center font-bold text-xs shadow-inner ${
                            student.gender === 'F' ? 'bg-pink-100 text-pink-700' : 'bg-indigo-100 text-indigo-700'
                          }`}>
                            {student.firstName?.charAt(0)}{student.lastName?.charAt(0)}
                          </div>
                        </div>
                        <div className="ml-3">
                          <div className="text-sm font-semibold text-gray-900">
                            {student.firstName} {student.lastName}
                          </div>
                          <div className="text-xs text-gray-400">
                            {student.gender === 'F' ? t('common.female') : t('common.male')}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 font-medium">
                      {student.pendingOrientation ? (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300">
                          ⏳ {t('students.pendingOrientationShort', {
                            level: student.pendingOrientation.target_level_label || '',
                            defaultValue: `Admis en ${student.pendingOrientation.target_level_label || '—'} · En attente`,
                          })}
                        </span>
                      ) : (
                        student.class || t('common.notAssigned')
                      )}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getStatusBadge(student.status)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getPaymentBadge(student.paymentStatus)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      <div className="flex justify-end items-center space-x-2">
                        <Link
                          to={`/students/${student.id}`}
                          className="p-1.5 text-gray-400 hover:text-primary hover:bg-gray-100 rounded-lg transition-all"
                          title={t('students.viewProfile')}
                        >
                          <Eye className="w-4 h-4" />
                        </Link>
                        {canManageStudents ? (
                          <>
                            <Link
                              to={`/students/${student.id}/edit`}
                              className="p-1.5 text-gray-400 hover:text-emerald-600 hover:bg-gray-100 rounded-lg transition-all"
                              title={t('common.edit')}
                            >
                              <Edit className="w-4 h-4" />
                            </Link>
                            <button
                              type="button"
                              onClick={() => handleDelete(student)}
                              disabled={deletingId === student.id}
                              className="p-1.5 text-gray-400 hover:text-rose-600 hover:bg-gray-100 rounded-lg transition-all disabled:opacity-50"
                              title={t('common.delete')}
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" className="px-6 py-12 text-center text-gray-400 text-sm">
                    {t('students.emptySearch')}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="bg-white px-6 py-4 flex items-center justify-between border-t border-gray-100 text-xs text-gray-500">
          <div>
            {t('common.displayingRange', { from: rangeFrom, to: rangeTo, total: listTotal })}
          </div>
          <div className="flex gap-1 items-center">
            <button
              type="button"
              disabled={page <= 1 || loading}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-600 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {t('common.previous')}
            </button>
            {pageNumbers.map((n, idx) => {
              const prev = pageNumbers[idx - 1];
              const showEllipsis = prev != null && n - prev > 1;
              return (
                <React.Fragment key={n}>
                  {showEllipsis ? <span className="px-1 text-gray-400">…</span> : null}
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => setPage(n)}
                    className={
                      n === page
                        ? 'px-3 py-1.5 rounded-lg bg-primary text-white font-semibold'
                        : 'px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-600 transition-colors'
                    }
                  >
                    {n}
                  </button>
                </React.Fragment>
              );
            })}
            <button
              type="button"
              disabled={page >= totalPages || loading}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-600 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {t('common.next')}
            </button>
          </div>
        </div>
      </Panel>
    </div>
  );
};

export default StudentsList;
