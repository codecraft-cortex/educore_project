import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useAuth } from '../context/AuthContext';
import {
  claimReferralBonus,
  fetchDashboard,
  fetchFinanceCharts,
  fetchRecentPayments,
  fetchUpcomingExams,
} from '../services/dashboardService';
import { dateLocaleFromI18n } from '../utils/format';
import { displayFirstName } from '../utils/userDisplay';
import { getDaypartGreeting } from '../utils/greeting';
import GlobalSearch from '../components/GlobalSearch';
import './Dashboard.css';
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend, PieChart, Pie, Cell,
} from 'recharts';
import {
  CHART, chartTooltipProps, axisTick,
} from '../components/charts/chartTheme';
import {
  Users, GraduationCap, Building2, Wallet, Clock,
  Plus, ChevronDown,
  AlertTriangle, RefreshCw, ChevronRight, Gift, Copy, Check, CalendarDays,
} from 'lucide-react';

const TeacherDashboard = React.lazy(() => import('./TeacherDashboard'));

function computeDaysRemaining(endIso) {
  if (!endIso) return null;
  const end = new Date(endIso);
  if (Number.isNaN(end.getTime())) return null;
  return Math.max(0, Math.floor((end.getTime() - Date.now()) / 86_400_000));
}

/** Open palm — reads as a friendly wave next to the greeting */
function WavingHandIcon({ size = 34, className = '' }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M10.2 14.2V8.6a1.85 1.85 0 0 1 3.7 0v4.4"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M13.9 12.8V6.4a1.85 1.85 0 0 1 3.7 0v7.2"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M17.6 13.6V7.5a1.85 1.85 0 1 1 3.7 0v8.1"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M21.3 15.4v-3.2a1.85 1.85 0 1 1 3.7 0v7.6c0 3.8-2.7 6.8-6.4 6.8h-2.1c-2.1 0-4.1-.9-5.5-2.5l-5.2-5.9a2.15 2.15 0 0 1 3.2-2.9l2.4 2.6V14.2"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

const fmt = (n) =>
  n >= 1_000_000
    ? `${(n / 1_000_000).toFixed(1)}M`
    : n >= 1_000
    ? `${(n / 1_000).toFixed(0)}K`
    : String(n ?? 0);

const getInitials = (name = '') =>
  name.split(' ').map((w) => w[0]).join('').toUpperCase().slice(0, 2);

const avatarColors = [
  '#4F46E5', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#06B6D4',
];
const avatarColor = (name = '') =>
  avatarColors[name.charCodeAt(0) % avatarColors.length];

const Skeleton = ({ w = '100%', h = 20, r = 8 }) => (
  <div className="skeleton" style={{ width: w, height: h, borderRadius: r }} />
);

const KpiCard = ({ icon, iconBg, label, value, sub, subColor = '#10B981', loading, delay = 0 }) => (
  <motion.div
    className="kpi-card"
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.45, ease: [0.23, 1, 0.32, 1], delay }}
  >
    <div className="kpi-icon" style={{ background: iconBg }}>{icon}</div>
    <div className="kpi-body">
      <span className="kpi-label">{label}</span>
      {loading ? <Skeleton h={28} w="60%" /> : <span className="kpi-value">{value}</span>}
      {loading ? <Skeleton h={14} w="80%" /> : (
        <span className="kpi-sub" style={{ color: subColor }}>{sub}</span>
      )}
    </div>
  </motion.div>
);

const EVENT_STYLES = {
  meeting: { bg: '#EEF2FF', color: '#4F46E5' },
  exam: { bg: '#FFF7ED', color: '#F97316' },
  payment: { bg: '#FFFBEB', color: '#D97706' },
  event: { bg: '#F0FDF4', color: '#16A34A' },
};

const EventBadge = ({ typeKey, label }) => {
  const s = EVENT_STYLES[typeKey] || { bg: '#F3F4F6', color: '#6B7280' };
  return (
    <span className="event-badge" style={{ background: s.bg, color: s.color }}>
      {label}
    </span>
  );
};

const PIE_COLORS = CHART.palette;

const SchoolAdminDashboard = () => {
  const { t, i18n } = useTranslation();
  const { user, effectiveRole } = useAuth();
  const locale = dateLocaleFromI18n(i18n.language);
  const isAccountant = effectiveRole === 'accountant';
  const canRecordPayment = effectiveRole === 'admin';

  const fmtCFA = useCallback(
    (n) => `${new Intl.NumberFormat(locale).format(n ?? 0)} FCFA`,
    [locale],
  );

  const monthLabel = useCallback(
    (iso) => {
      if (!iso) return '';
      const d = new Date(`${iso}-01`);
      return d.toLocaleDateString(locale, { month: 'short' });
    },
    [locale],
  );

  const periodOptions = useMemo(
    () => [
      { label: t('dashboard.period3m'), value: 3 },
      { label: t('dashboard.period6m'), value: 6 },
      { label: t('dashboard.period12m'), value: 12 },
    ],
    [t],
  );

  const eventTypeLabel = useCallback(
    (typeKey) => {
      const map = {
        meeting: t('dashboard.eventMeeting'),
        exam: t('dashboard.eventExam'),
        payment: t('dashboard.eventPayment'),
        event: t('dashboard.eventGeneric'),
      };
      return map[typeKey] || typeKey;
    },
    [t],
  );

  const [dash, setDash] = useState(null);
  const [charts, setCharts] = useState(null);
  const [payments, setPayments] = useState([]);
  const [upcomingEvents, setUpcomingEvents] = useState([]);
  const [loadingDash, setLoadingDash] = useState(true);
  const [loadingCharts, setLoadingCharts] = useState(true);
  const [chartPeriod, setChartPeriod] = useState(6);
  const [showPeriodMenu, setShowPeriodMenu] = useState(false);
  const [error, setError] = useState(null);
  const [claimBusy, setClaimBusy] = useState(false);
  const [claimMsg, setClaimMsg] = useState('');
  const [copiedCode, setCopiedCode] = useState(false);

  const loadDashboard = useCallback(async () => {
    setLoadingDash(true);
    setError(null);
    try {
      const [dashData, paymentsData, examsData] = await Promise.all([
        fetchDashboard(),
        fetchRecentPayments(4).catch(() => ({ results: [] })),
        fetchUpcomingExams().catch(() => ({ results: [] })),
      ]);
      setDash(dashData);
      setPayments(paymentsData?.results ?? []);
      const sessions = examsData?.results ?? (Array.isArray(examsData) ? examsData : []);
      const loc = dateLocaleFromI18n(i18n.language);
      setUpcomingEvents(
        sessions.slice(0, 5).map((s) => {
          const start = s.date_debut || s.start_date || s.date;
          const d = start ? new Date(start) : null;
          return {
            day: d ? String(d.getDate()).padStart(2, '0') : '—',
            month: d ? d.toLocaleDateString(loc, { month: 'short' }).toUpperCase() : '',
            title: s.nom || s.name || s.title || t('dashboard.examSession'),
            desc: d
              ? d.toLocaleDateString(loc, { day: 'numeric', month: 'long', year: 'numeric' })
              : '',
            typeKey: 'exam',
          };
        }),
      );
    } catch {
      setError(t('errors.loadDashboard'));
    } finally {
      setLoadingDash(false);
    }
  }, [i18n.language, t]);

  const loadCharts = useCallback(async (months) => {
    setLoadingCharts(true);
    try {
      const data = await fetchFinanceCharts('month', 1);
      const series = data?.series ?? [];
      setCharts({ ...data, series: series.slice(-months) });
    } catch {
      setCharts(null);
    } finally {
      setLoadingCharts(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    loadCharts(chartPeriod);
  }, [chartPeriod, loadCharts]);

  const totalStudents = dash?.eleves?.total ?? 0;
  const newStudents = dash?.eleves?.nouveaux_ce_mois ?? 0;
  const totalClasses = dash?.eleves?.total_classes ?? 0;
  const totalProfs = dash?.professeurs?.total ?? 0;
  const revenueMois = dash?.finances?.encaisse_ce_mois ?? 0;
  const nbPaiementsAttente = dash?.creances?.eleves_sans_paiement ?? 0;
  const totalCreances = dash?.creances?.total_creances_estimees ?? 0;
  const [alertes, setAlertes] = useState([]);
  useEffect(() => {
    setAlertes(dash?.alertes ?? []);
  }, [dash?.alertes]);

  useEffect(() => {
    let cancelled = false;
    const loadAlertes = async () => {
      try {
        const { fetchAlertes } = await import('../services/dashboardService');
        const data = await fetchAlertes();
        if (!cancelled) setAlertes(data?.alertes || []);
      } catch {
        /* keep current */
      }
    };
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') loadAlertes();
    }, 35000);
    const onVis = () => {
      if (document.visibilityState === 'visible') loadAlertes();
    };
    document.addEventListener('visibilitychange', onVis);
    return () => {
      cancelled = true;
      clearInterval(timer);
      document.removeEventListener('visibilitychange', onVis);
    };
  }, []);
  const referral = dash?.referral;
  const referralProgress = referral?.progress;
  const referralCount = referralProgress?.count ?? 0;
  const referralTarget = referralProgress?.target ?? 3;
  const referralPercent = referralProgress?.percent ?? 0;
  const canClaimBonus = Boolean(referral?.can_claim);
  const hasReferralBonus = Boolean(referral?.has_bonus || referralProgress?.unlocked);
  const showReferralPanel = dash?.role === 'admin' && referral;
  const subscription = dash?.abonnement;
  const [daysLeft, setDaysLeft] = useState(
    () => subscription?.days_remaining ?? null,
  );

  useEffect(() => {
    const refreshDays = () => {
      const fromEnd = computeDaysRemaining(subscription?.end_date);
      if (fromEnd != null) {
        setDaysLeft(fromEnd);
        return;
      }
      setDaysLeft(
        subscription?.days_remaining != null ? subscription.days_remaining : null,
      );
    };
    refreshDays();
    // Recalcule périodiquement (et au retour d’onglet) pour suivre n → n-1
    const id = window.setInterval(refreshDays, 60 * 60 * 1000);
    const onVisible = () => {
      if (document.visibilityState === 'visible') refreshDays();
    };
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      window.clearInterval(id);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [subscription?.end_date, subscription?.days_remaining]);

  const subStatus = subscription?.status || 'none';
  const graceLeft = subscription?.grace_days_left ?? 0;
  const endDateLabel = subscription?.end_date
    ? new Date(subscription.end_date).toLocaleDateString(locale, {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      })
    : null;

  const copyReferralCode = async () => {
    if (!referral?.code) return;
    try {
      await navigator.clipboard.writeText(referral.code);
      setCopiedCode(true);
      window.setTimeout(() => setCopiedCode(false), 2000);
    } catch {
      /* ignore */
    }
  };

  const handleClaimBonus = async () => {
    setClaimBusy(true);
    setClaimMsg('');
    try {
      const result = await claimReferralBonus();
      setClaimMsg(result.message || t('dashboard.referralClaimSuccess'));
      await loadDashboard();
    } catch (err) {
      setClaimMsg(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setClaimBusy(false);
    }
  };

  const revenueLabel = t('common.revenue');

  const chartData = (charts?.series ?? []).map((item) => ({
    name: monthLabel(item.label),
    [revenueLabel]: item.total,
  }));

  const repartition = dash?.eleves?.repartition_classes ?? [];
  const sexeMap = dash?.eleves?.repartition_sexe ?? {};
  const pieData =
    repartition.length > 0
      ? repartition
      : Object.entries(sexeMap).map(([k, v]) => ({
          name: k === 'F' ? t('common.girls') : k === 'M' ? t('common.boys') : k,
          value: v,
        }));

  const greetingText = getDaypartGreeting(t);
  const firstName = displayFirstName(user, t('nav.userFallback'));

  return (
    <div className="db-root">
      <div className="db-topbar">
        <div className="db-greeting">
          <h1>
            <WavingHandIcon className="db-greeting-icon" size={34} />
            <span>
              {greetingText}, <strong>{firstName}</strong>
            </span>
          </h1>
          <p>{t('dashboard.subtitle')}</p>
        </div>
        <div className="db-topbar-actions">
          <GlobalSearch
            className="db-search-wrap"
            inputClassName="db-search"
            placeholder={t('common.search')}
            compact
          />
          {canRecordPayment ? (
            <Link to="/finances/new" className="db-btn-primary">
              <Plus size={16} /> {t('dashboard.newAction')}
              <ChevronDown size={14} />
            </Link>
          ) : isAccountant ? (
            <Link to="/finances" className="db-btn-primary">
              <Wallet size={16} /> {t('nav.finances')}
            </Link>
          ) : null}
        </div>
      </div>

      {error && (
        <div className="db-error-banner">
          <AlertTriangle size={16} />
          <span>{error}</span>
          <button type="button" onClick={loadDashboard} className="db-retry-btn">
            <RefreshCw size={14} /> {t('common.retry')}
          </button>
        </div>
      )}

      {showReferralPanel ? (
        <motion.div
          className={`db-split-strip${canClaimBonus || hasReferralBonus ? ' is-ready' : ''}${subStatus === 'expired' || subStatus === 'grace' ? ' is-urgent' : ''}`}
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, ease: [0.23, 1, 0.32, 1] }}
        >
          <div className="db-split-pane db-split-pane--referral">
            <div className="db-split-head">
              <span className="db-split-icon" aria-hidden="true">
                <Gift size={16} />
              </span>
              <div className="db-split-titles">
                <h2>{t('dashboard.referralTitle')}</h2>
                <p>{t('dashboard.referralStripLede')}</p>
              </div>
            </div>
            <div className="db-split-body">
              {referral?.code ? (
                <button
                  type="button"
                  className="db-referral-code"
                  onClick={copyReferralCode}
                  title={t('common.copy')}
                >
                  <code>{referral.code}</code>
                  {copiedCode ? <Check size={14} /> : <Copy size={14} />}
                </button>
              ) : null}
              <div
                className="db-referral-meter"
                aria-label={t('common.referralsProgress', {
                  count: referralCount,
                  target: referralTarget,
                })}
              >
                <span className="db-referral-count">
                  {referralCount}
                  <small>/{referralTarget}</small>
                </span>
                <div className="db-referral-bar">
                  <span style={{ width: `${Math.min(100, referralPercent)}%` }} />
                </div>
              </div>
            </div>
            {(canClaimBonus || hasReferralBonus || claimMsg) ? (
              <div className="db-referral-actions">
                {canClaimBonus ? (
                  <button
                    type="button"
                    className="db-btn-primary db-referral-cta"
                    disabled={claimBusy}
                    onClick={handleClaimBonus}
                  >
                    <Gift size={14} />
                    {claimBusy ? t('dashboard.referralClaiming') : t('dashboard.referralClaimCta')}
                  </button>
                ) : null}
                {hasReferralBonus ? (
                  <Link
                    to="/settings?tab=subscription&months=12&promo=1"
                    className="db-btn-primary db-referral-cta"
                  >
                    {t('dashboard.referralEnjoyCta')}
                    <ChevronRight size={14} />
                  </Link>
                ) : null}
                {claimMsg ? <p className="db-referral-msg">{claimMsg}</p> : null}
              </div>
            ) : (
              <p className="db-split-foot">
                {t('common.referralsRemaining', {
                  count: referralProgress?.remaining ?? Math.max(0, referralTarget - referralCount),
                })}
              </p>
            )}
          </div>

          <div className="db-split-pane db-split-pane--sub">
            <div className="db-split-head">
              <span className="db-split-icon db-split-icon--sub" aria-hidden="true">
                <CalendarDays size={16} />
              </span>
              <div className="db-split-titles">
                <h2>{t('dashboard.subscriptionStripTitle')}</h2>
                <p>
                  {subStatus === 'active' && endDateLabel
                    ? t('dashboard.subscriptionEndsOn', { date: endDateLabel })
                    : subStatus === 'grace'
                      ? t('dashboard.subscriptionGraceHint')
                      : subStatus === 'expired'
                        ? t('dashboard.subscriptionExpiredHint')
                        : t('dashboard.subscriptionNoneHint')}
                </p>
              </div>
            </div>
            <div className="db-split-sub-metric">
              {subStatus === 'active' ? (
                <>
                  <span className="db-split-days">{daysLeft ?? '—'}</span>
                  <span className="db-split-days-label">
                    {t('dashboard.subscriptionDaysLeft', { count: daysLeft ?? 0 })}
                  </span>
                </>
              ) : null}
              {subStatus === 'grace' ? (
                <>
                  <span className="db-split-days is-warn">{graceLeft}</span>
                  <span className="db-split-days-label">
                    {t('dashboard.subscriptionGraceDays', { count: graceLeft })}
                  </span>
                </>
              ) : null}
              {subStatus === 'expired' || subStatus === 'none' ? (
                <>
                  <span className="db-split-days is-danger">0</span>
                  <span className="db-split-days-label">
                    {t('dashboard.subscriptionDaysLeft', { count: 0 })}
                  </span>
                </>
              ) : null}
            </div>
            <Link
              to="/settings?tab=subscription"
              className="db-split-renew"
            >
              {t('dashboard.subscriptionRenewCta')}
              <ChevronRight size={14} />
            </Link>
          </div>
        </motion.div>
      ) : null}

      <div className="db-kpi-grid">
        {isAccountant ? (
          <>
            <KpiCard
              loading={loadingDash}
              delay={0}
              icon={<Wallet size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#f59e0b,#fbbf24)"
              label={t('dashboard.kpiRevenue')}
              value={fmtCFA(revenueMois)}
              sub={revenueMois > 0 ? t('common.confirmedPayments') : t('common.noPayment')}
              subColor="#94a3b8"
            />
            <KpiCard
              loading={loadingDash}
              delay={0.07}
              icon={<Clock size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#10b981,#34d399)"
              label={t('dashboard.kpiPendingPayments')}
              value={nbPaiementsAttente}
              sub={totalCreances > 0 ? `⚠ ${fmtCFA(totalCreances)}` : t('common.upToDate')}
              subColor={totalCreances > 0 ? '#fcd34d' : '#94a3b8'}
            />
            <KpiCard
              loading={loadingDash}
              delay={0.14}
              icon={<GraduationCap size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#0ea5e9,#06b6d4)"
              label={t('dashboard.kpiTeachers')}
              value={totalProfs}
              sub={totalProfs > 0 ? t('common.teachersCount', { count: totalProfs }) : t('common.noTeacher')}
              subColor="#94a3b8"
            />
          </>
        ) : (
          <>
            <KpiCard
              loading={loadingDash}
              delay={0}
              icon={<Users size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#6366f1,#7c3aed)"
              label={t('dashboard.kpiStudents')}
              value={new Intl.NumberFormat(locale).format(totalStudents)}
              sub={newStudents > 0 ? t('common.newThisMonth', { count: newStudents }) : '—'}
              subColor="#6ee7b7"
            />
            <KpiCard
              loading={loadingDash}
              delay={0.07}
              icon={<GraduationCap size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#0ea5e9,#06b6d4)"
              label={t('dashboard.kpiTeachers')}
              value={totalProfs}
              sub={totalProfs > 0 ? t('common.teachersCount', { count: totalProfs }) : t('common.noTeacher')}
              subColor="#94a3b8"
            />
            <KpiCard
              loading={loadingDash}
              delay={0.14}
              icon={<Building2 size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#8b5cf6,#a855f7)"
              label={t('dashboard.kpiClasses')}
              value={totalClasses}
              sub={totalClasses > 0 ? t('common.classesActive', { count: totalClasses }) : t('common.noClass')}
              subColor="#94a3b8"
            />
            <KpiCard
              loading={loadingDash}
              delay={0.21}
              icon={<Wallet size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#f59e0b,#fbbf24)"
              label={t('dashboard.kpiRevenue')}
              value={fmtCFA(revenueMois)}
              sub={revenueMois > 0 ? t('common.confirmedPayments') : t('common.noPayment')}
              subColor="#94a3b8"
            />
            <KpiCard
              loading={loadingDash}
              delay={0.28}
              icon={<Clock size={22} color="#fff" />}
              iconBg="linear-gradient(135deg,#10b981,#34d399)"
              label={t('dashboard.kpiPendingPayments')}
              value={nbPaiementsAttente}
              sub={totalCreances > 0 ? `⚠ ${fmtCFA(totalCreances)}` : t('common.upToDate')}
              subColor={totalCreances > 0 ? '#fcd34d' : '#94a3b8'}
            />
          </>
        )}
      </div>

      <div className="db-main-grid">
        <div className="db-left-col">
          <div className="db-card">
            <div className="db-card-header">
              <h2 className="db-card-title">{t('dashboard.financeOverview')}</h2>
              <div className="db-period-selector">
                <button
                  type="button"
                  className="db-period-btn"
                  onClick={() => setShowPeriodMenu((v) => !v)}
                >
                  {periodOptions.find((o) => o.value === chartPeriod)?.label}
                  <ChevronDown size={14} />
                </button>
                {showPeriodMenu && (
                  <div className="db-period-menu">
                    {periodOptions.map((o) => (
                      <button
                        key={o.value}
                        type="button"
                        className={`db-period-option ${o.value === chartPeriod ? 'active' : ''}`}
                        onClick={() => { setChartPeriod(o.value); setShowPeriodMenu(false); }}
                      >
                        {o.label}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
            <div className="db-chart-body" style={{ height: 260 }}>
              {loadingCharts ? (
                <div className="db-chart-skeleton">
                  <Skeleton h="100%" w="100%" r={12} />
                </div>
              ) : chartData.length === 0 ? (
                <div className="db-empty-chart">{t('dashboard.noChartData')}</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
                    <defs>
                      <linearGradient id="dbRevenueFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor={CHART.primary} stopOpacity={0.35} />
                        <stop offset="100%" stopColor={CHART.primary} stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="0" stroke={CHART.grid} vertical={false} />
                    <XAxis dataKey="name" axisLine={false} tickLine={false} tick={axisTick} dy={6} />
                    <YAxis axisLine={false} tickLine={false} tick={axisTick} tickFormatter={(v) => fmt(v)} width={48} />
                    <Tooltip
                      {...chartTooltipProps((v, name) => [fmtCFA(v), name])}
                    />
                    <Legend wrapperStyle={{ fontSize: 12, color: CHART.axis }} />
                    <Area
                      type="monotone"
                      dataKey={revenueLabel}
                      stroke={CHART.primary}
                      strokeWidth={CHART.strokeWidth}
                      fill="url(#dbRevenueFill)"
                      dot={{ r: 3.5, fill: CHART.primary, strokeWidth: 0 }}
                      activeDot={{ r: 6, fill: CHART.primarySoft, stroke: CHART.primary, strokeWidth: 2 }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          <div className="db-bottom-row">
            <div className="db-card db-card-sm">
              <h2 className="db-card-title" style={{ marginBottom: 16 }}>{t('dashboard.studentDistribution')}</h2>
              {pieData.length === 0 ? (
                <div className="db-empty-list">{t('dashboard.noStudents')}</div>
              ) : (
                <div className="db-pie-wrap">
                  <div style={{ position: 'relative', width: 160, height: 160, flexShrink: 0 }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={pieData}
                          cx="50%"
                          cy="50%"
                          innerRadius={CHART.pieInner}
                          outerRadius={CHART.pieOuter}
                          paddingAngle={CHART.piePad}
                          dataKey="value"
                          stroke="#fff"
                          strokeWidth={3}
                        >
                          {pieData.map((_, i) => (
                            <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip {...chartTooltipProps((v) => [v, t('dashboard.studentsTooltip')])} />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="db-pie-center">
                      <span className="db-pie-total">{new Intl.NumberFormat(locale).format(totalStudents)}</span>
                      <span className="db-pie-label">{t('common.total')}</span>
                    </div>
                  </div>
                  <div className="db-pie-legend">
                    {pieData.map((item, i) => {
                      const pct = totalStudents > 0 ? Math.round((item.value / totalStudents) * 100) : 0;
                      return (
                        <div key={i} className="db-legend-row">
                          <span className="db-legend-dot" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} />
                          <span className="db-legend-name">{item.name}</span>
                          <span className="db-legend-pct">
                            {pct}% ({new Intl.NumberFormat(locale).format(item.value)})
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>

            <div className="db-card db-card-sm">
              <div className="db-card-header" style={{ marginBottom: 12 }}>
                <h2 className="db-card-title">{t('dashboard.recentPayments')}</h2>
                <Link to="/finances" className="db-link-more">{t('common.viewAll')}</Link>
              </div>
              {loadingDash ? (
                <div className="db-payments-list">
                  {[1, 2, 3, 4].map((k) => (
                    <div key={k} className="db-payment-row">
                      <Skeleton w={38} h={38} r={50} />
                      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 4 }}>
                        <Skeleton h={14} w="60%" />
                        <Skeleton h={12} w="40%" />
                      </div>
                      <Skeleton h={20} w={80} />
                    </div>
                  ))}
                </div>
              ) : payments.length === 0 ? (
                <div className="db-empty-list">{t('dashboard.noRecentPayments')}</div>
              ) : (
                <div className="db-payments-list">
                  {payments.map((p, i) => {
                    const name = `${p.student__nom || p.student_nom || t('dashboard.defaultStudent')} ${p.student__prenom || p.student_prenom || ''}`.trim();
                    const isPaid = p.status === 'confirmed';
                    return (
                      <div key={p.id ?? i} className="db-payment-row">
                        <div className="db-avatar" style={{ background: avatarColor(name) }}>
                          {getInitials(name)}
                        </div>
                        <div className="db-payment-info">
                          <span className="db-payment-name">{name}</span>
                          <span className="db-payment-class">
                            {p.fee_type__name || p.fee_type_name || t('dashboard.schoolFees')}
                          </span>
                        </div>
                        <div className="db-payment-right">
                          <span className="db-payment-amount">{fmtCFA(p.amount)}</span>
                          <span className={`db-status-badge ${isPaid ? 'paid' : 'pending'}`}>
                            {isPaid ? t('common.paid') : t('common.pending')}
                          </span>
                          <span className="db-payment-date">
                            {p.created_at ? new Date(p.created_at).toLocaleDateString(locale) : ''}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="db-right-col">
          <div className="db-card">
            <div className="db-card-header" style={{ marginBottom: 12 }}>
              <h2 className="db-card-title">{t('dashboard.upcomingEvents')}</h2>
              <Link to="/exams" className="db-link-more">{t('common.viewAll')}</Link>
            </div>
            <div className="db-events-list">
              {loadingDash ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {[1, 2, 3].map((k) => <Skeleton key={k} h={56} r={10} />)}
                </div>
              ) : upcomingEvents.length === 0 ? (
                <div className="db-empty-list">{t('dashboard.noUpcomingExams')}</div>
              ) : (
                upcomingEvents.map((ev, i) => (
                  <div key={i} className="db-event-row">
                    <div className="db-event-date">
                      <span className="db-event-day">{ev.day}</span>
                      <span className="db-event-month">{ev.month}</span>
                    </div>
                    <div className="db-event-body">
                      <span className="db-event-title">{ev.title}</span>
                      <span className="db-event-desc">{ev.desc}</span>
                    </div>
                    <EventBadge typeKey={ev.typeKey} label={eventTypeLabel(ev.typeKey)} />
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="db-card">
            <div className="db-card-header" style={{ marginBottom: 12 }}>
              <h2 className="db-card-title">{t('dashboard.alerts')}</h2>
              <Link to="/finances" className="db-link-more">{t('common.viewAll')}</Link>
            </div>
            {loadingDash ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {[1, 2, 3].map((k) => <Skeleton key={k} h={56} r={10} />)}
              </div>
            ) : alertes.length === 0 ? (
              <div className="db-empty-list">{t('dashboard.noAlerts')}</div>
            ) : (
              <div className="db-alerts-list">
                {alertes.map((al, i) => (
                  <div key={i} className={`db-alert-row ${al.type}`}>
                    <div
                      className="db-alert-icon"
                      style={{
                        background: al.type === 'danger' ? '#FEF2F2' : al.type === 'warning' ? '#FFF7ED' : '#EFF6FF',
                      }}
                    >
                      <AlertTriangle
                        size={16}
                        color={al.type === 'danger' ? '#EF4444' : al.type === 'warning' ? '#F59E0B' : '#3B82F6'}
                      />
                    </div>
                    <div className="db-alert-body">
                      <span className="db-alert-title">{al.title}</span>
                      <span className="db-alert-sub">{al.message}</span>
                    </div>
                    <ChevronRight size={16} color="#9CA3AF" />
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

    </div>
  );
};

export default function Dashboard() {
  const { effectiveRole } = useAuth();
  if (effectiveRole === 'teacher' || effectiveRole === 'surveillant') {
    return (
      <React.Suspense fallback={<div className="flex items-center justify-center min-h-[40vh] text-slate-500 text-sm">Chargement…</div>}>
        <TeacherDashboard />
      </React.Suspense>
    );
  }
  return <SchoolAdminDashboard />;
}
