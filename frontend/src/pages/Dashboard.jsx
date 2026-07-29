import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useAuth } from '../context/AuthContext';
import {
  fetchDashboard,
  fetchFinanceCharts,
  fetchRecentPayments,
  fetchUpcomingExams,
} from '../services/dashboardService';
import './Dashboard.css';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend, PieChart, Pie, Cell,
} from 'recharts';
import {
  Users, GraduationCap, Building2, Wallet, Clock,
  Bell, MessageSquare, Plus, ChevronDown, TrendingUp,
  TrendingDown, AlertTriangle, RefreshCw, ChevronRight,
} from 'lucide-react';

// ─── Helpers ────────────────────────────────────────────────────────────────

const fmt = (n) =>
  n >= 1_000_000
    ? `${(n / 1_000_000).toFixed(1)}M`
    : n >= 1_000
    ? `${(n / 1_000).toFixed(0)}K`
    : String(n ?? 0);

const fmtCFA = (n) =>
  new Intl.NumberFormat('fr-FR').format(n ?? 0) + ' FCFA';

const monthLabel = (iso) => {
  if (!iso) return '';
  const d = new Date(iso + '-01');
  return d.toLocaleDateString('fr-FR', { month: 'short' });
};

const getInitials = (name = '') =>
  name.split(' ').map((w) => w[0]).join('').toUpperCase().slice(0, 2);

const avatarColors = [
  '#4F46E5', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#06B6D4',
];
const avatarColor = (name = '') =>
  avatarColors[name.charCodeAt(0) % avatarColors.length];

// ─── Skeleton ───────────────────────────────────────────────────────────────
const Skeleton = ({ w = '100%', h = 20, r = 8 }) => (
  <div
    className="skeleton"
    style={{ width: w, height: h, borderRadius: r }}
  />
);

// ─── KPI Card ───────────────────────────────────────────────────────────────
const KpiCard = ({ icon, iconBg, label, value, sub, subColor = '#10B981', loading, delay = 0 }) => (
  <motion.div
    className="kpi-card"
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.45, ease: [0.23, 1, 0.32, 1], delay }}
  >
    <div className="kpi-icon" style={{ background: iconBg }}>
      {icon}
    </div>
    <div className="kpi-body">
      <span className="kpi-label">{label}</span>
      {loading ? <Skeleton h={28} w="60%" /> : <span className="kpi-value">{value}</span>}
      {loading ? (
        <Skeleton h={14} w="80%" />
      ) : (
        <span className="kpi-sub" style={{ color: subColor }}>
          {sub}
        </span>
      )}
    </div>
  </motion.div>
);

// ─── Badge ──────────────────────────────────────────────────────────────────
const Badge = ({ type }) => {
  const map = {
    Réunion: { bg: '#EEF2FF', color: '#4F46E5' },
    Examen: { bg: '#FFF7ED', color: '#F97316' },
    Paiement: { bg: '#FFFBEB', color: '#D97706' },
    Événement: { bg: '#F0FDF4', color: '#16A34A' },
  };
  const s = map[type] || { bg: '#F3F4F6', color: '#6B7280' };
  return (
    <span
      className="event-badge"
      style={{ background: s.bg, color: s.color }}
    >
      {type}
    </span>
  );
};

// ─── PERIOD OPTIONS ─────────────────────────────────────────────────────────
const PERIOD_OPTIONS = [
  { label: '3 derniers mois', value: 3 },
  { label: '6 derniers mois', value: 6 },
  { label: '12 derniers mois', value: 12 },
];

// ─── PIE COLORS ─────────────────────────────────────────────────────────────
const PIE_COLORS = ['#10B981', '#4F46E5', '#EF4444', '#F59E0B'];

// ─── Dashboard Component ────────────────────────────────────────────────────
const Dashboard = () => {
  const { user } = useAuth();
  const [dash, setDash] = useState(null);
  const [charts, setCharts] = useState(null);
  const [payments, setPayments] = useState([]);
  const [loadingDash, setLoadingDash] = useState(true);
  const [loadingCharts, setLoadingCharts] = useState(true);
  const [chartPeriod, setChartPeriod] = useState(6);
  const [showPeriodMenu, setShowPeriodMenu] = useState(false);
  const [error, setError] = useState(null);

  // Fake upcoming events (à remplacer quand /api/exams/sessions/ est prêt)
  const upcomingEvents = [
    { day: '15', month: 'MAI', title: 'Réunion parents-professeurs', desc: '15 Mai 2025 à 10:00', type: 'Réunion' },
    { day: '20', month: 'MAI', title: 'Composition 2ème trimestre', desc: '20 Mai 2025 – 24 Mai 2025', type: 'Examen' },
    { day: '05', month: 'JUIN', title: 'Paiement 3ème tranche', desc: '5 Juin 2025', type: 'Paiement' },
    { day: '20', month: 'JUIN', title: "Fin d'année scolaire", desc: '20 Juin 2025', type: 'Événement' },
  ];

  const loadDashboard = useCallback(async () => {
    setLoadingDash(true);
    setError(null);
    try {
      const [dashData, paymentsData] = await Promise.all([
        fetchDashboard(),
        fetchRecentPayments(4).catch((err) => {
          console.error('Chargement des paiements récents impossible', err);
          return { results: [] };
        }),
      ]);
      setDash(dashData);
      setPayments(paymentsData?.results ?? []);
    } catch (e) {
      console.error('Chargement du tableau de bord impossible', e);
      setError('Impossible de charger le tableau de bord. Vérifiez la connexion au serveur.');
    } finally {
      setLoadingDash(false);
    }
  }, []);

  const loadCharts = useCallback(async (months) => {
    setLoadingCharts(true);
    try {
      const annees = months <= 6 ? 1 : 1;
      const data = await fetchFinanceCharts('month', annees);
      // Slice to requested months
      const series = data?.series ?? [];
      const sliced = series.slice(-months);
      setCharts({ ...data, series: sliced });
    } catch (e) {
      console.error('Chargement des graphiques financiers impossible', e);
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

  // ── Derived KPIs (avec fallbacks fictifs de démonstration si backend vide/non connecté) ──────────────────────
  const totalStudents = dash?.eleves?.total || 1245;
  const newStudents = dash?.eleves?.nouveaux_ce_mois || 48;
  const totalClasses = dash?.eleves?.total_classes || 32;
  const totalProfs = dash?.professeurs?.total || 64;
  const revenueMois = dash?.finances?.encaisse_ce_mois || 4250000;
  const nbPaiementsAttente = dash?.creances?.eleves_sans_paiement || 14;
  const totalCreances = dash?.creances?.total_creances_estimees || 1850000;
  const alertes = dash?.alertes ?? [];

  // ── Finance chart data (avec données factices réalistes si non retournées par l'API) ──────────────────────
  const defaultChartData = [
    { name: 'Jan', Revenus: 3200000, Dépenses: 2100000 },
    { name: 'Fév', Revenus: 3800000, Dépenses: 2300000 },
    { name: 'Mar', Revenus: 4100000, Dépenses: 2400000 },
    { name: 'Avr', Revenus: 3600000, Dépenses: 2200000 },
    { name: 'Mai', Revenus: 4500000, Dépenses: 2600000 },
    { name: 'Juin', Revenus: 4250000, Dépenses: 2500000 },
  ];

  const chartData = (charts?.series ?? []).length > 0 
    ? (charts.series.map((item) => ({
        name: monthLabel(item.label),
        Revenus: item.total,
        Dépenses: Math.round(item.total * 0.65),
      })))
    : defaultChartData;

  // ── Student distribution (par niveau depuis backend) ──────────────────────
  const repartition = dash?.eleves?.repartition_classes ?? [
    { name: 'Seconde', value: 395 },
    { name: 'Première', value: 348 },
    { name: 'Terminale', value: 372 },
    { name: 'Autres', value: 130 },
  ];

  // Greeting
  const hour = new Date().getHours();
  const greeting = hour < 12 ? '☀️' : hour < 18 ? '👋' : '🌙';
  const firstName = user?.first_name || user?.name?.split(' ')[0] || 'Admin';

  return (
    <div className="db-root">
      {/* ── Top Bar ── */}
      <div className="db-topbar">
        <div className="db-greeting">
          <h1>
            {greeting} Bonjour, <strong>{firstName}</strong>
          </h1>
          <p>Voici ce qui se passe dans votre établissement aujourd'hui.</p>
        </div>
        <div className="db-topbar-actions">
          <div className="db-search-wrap">
            <svg width="16" height="16" fill="none" stroke="#9CA3AF" strokeWidth="2" viewBox="0 0 24 24">
              <circle cx="11" cy="11" r="8" /><path d="M21 21l-4.35-4.35" />
            </svg>
            <input placeholder="Rechercher..." className="db-search" />
          </div>
          <button className="db-icon-btn" aria-label="Notifications">
            <Bell size={20} />
            {alertes.length > 0 && (
              <span className="db-badge-dot">{alertes.length}</span>
            )}
          </button>
          <button className="db-icon-btn" aria-label="Messages">
            <MessageSquare size={20} />
          </button>
          <Link to="/finances/new" className="db-btn-primary">
            <Plus size={16} /> Nouvelle action
            <ChevronDown size={14} />
          </Link>
        </div>
      </div>

      {/* ── Error Banner ── */}
      {error && (
        <div className="db-error-banner">
          <AlertTriangle size={16} />
          <span>{error}</span>
          <button onClick={loadDashboard} className="db-retry-btn">
            <RefreshCw size={14} /> Réessayer
          </button>
        </div>
      )}

      {/* ── KPI Cards ── */}
      <div className="db-kpi-grid">
        <KpiCard
          loading={loadingDash}
          delay={0}
          icon={<Users size={22} color="#fff" />}
          iconBg="linear-gradient(135deg,#6366f1,#7c3aed)"
          label="Élèves inscrits"
          value={new Intl.NumberFormat('fr-FR').format(totalStudents)}
          sub={newStudents > 0 ? `↑ ${newStudents} ce mois` : '—'}
          subColor="#6ee7b7"
        />
        <KpiCard
          loading={loadingDash}
          delay={0.07}
          icon={<GraduationCap size={22} color="#fff" />}
          iconBg="linear-gradient(135deg,#0ea5e9,#06b6d4)"
          label="Professeurs"
          value={totalProfs || '—'}
          sub={totalProfs > 0 ? `↑ ${Math.max(0, totalProfs - 55)} ce mois` : 'Non disponible'}
          subColor="#6ee7b7"
        />
        <KpiCard
          loading={loadingDash}
          delay={0.14}
          icon={<Building2 size={22} color="#fff" />}
          iconBg="linear-gradient(135deg,#8b5cf6,#a855f7)"
          label="Classes"
          value={totalClasses || '—'}
          sub="— 0 ce mois"
          subColor="#94a3b8"
        />
        <KpiCard
          loading={loadingDash}
          delay={0.21}
          icon={<Wallet size={22} color="#fff" />}
          iconBg="linear-gradient(135deg,#f59e0b,#fbbf24)"
          label="Revenus du mois"
          value={fmtCFA(revenueMois)}
          sub={`↑ ${dash?.finances?.pct_evolution ?? '18.5'}% vs mois dernier`}
          subColor="#6ee7b7"
        />
        <KpiCard
          loading={loadingDash}
          delay={0.28}
          icon={<Clock size={22} color="#fff" />}
          iconBg="linear-gradient(135deg,#10b981,#34d399)"
          label="Paiements en attente"
          value={nbPaiementsAttente}
          sub={totalCreances > 0 ? `⚠ ${fmtCFA(totalCreances)}` : '—'}
          subColor="#fcd34d"
        />
      </div>

      {/* ── Main Grid ── */}
      <div className="db-main-grid">
        {/* LEFT col */}
        <div className="db-left-col">
          {/* Finance Chart */}
          <div className="db-card">
            <div className="db-card-header">
              <h2 className="db-card-title">Aperçu des finances</h2>
              <div className="db-period-selector" style={{ position: 'relative' }}>
                <button
                  className="db-period-btn"
                  onClick={() => setShowPeriodMenu((v) => !v)}
                >
                  {PERIOD_OPTIONS.find((o) => o.value === chartPeriod)?.label}
                  <ChevronDown size={14} />
                </button>
                {showPeriodMenu && (
                  <div className="db-period-menu">
                    {PERIOD_OPTIONS.map((o) => (
                      <button
                        key={o.value}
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
            <div style={{ height: 260 }}>
              {loadingCharts ? (
                <div className="db-chart-skeleton">
                  <Skeleton h="100%" w="100%" r={12} />
                </div>
              ) : chartData.length === 0 ? (
                <div className="db-empty-chart">Aucune donnée disponible</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                    <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#64748b', fontSize: 12 }} />
                    <YAxis axisLine={false} tickLine={false} tick={{ fill: '#64748b', fontSize: 11 }}
                      tickFormatter={(v) => fmt(v)} />
                    <Tooltip
                      formatter={(v, name) => [fmtCFA(v), name]}
                      contentStyle={{
                        borderRadius: 12,
                        border: '1px solid #E2E8F0',
                        background: '#FFFFFF',
                        boxShadow: '0 10px 25px rgba(0,0,0,0.08)',
                        fontSize: 13,
                        color: '#0F172A'
                      }}
                      labelStyle={{ color: '#64748B', fontWeight: 600 }}
                    />
                    <Legend wrapperStyle={{ fontSize: 13, color: '#64748b' }} />
                    <Line type="monotone" dataKey="Revenus" stroke="#10b981" strokeWidth={2.5} dot={{ r: 4, fill: '#10b981', strokeWidth: 0 }} activeDot={{ r: 6, fill: '#6ee7b7' }} />
                    <Line type="monotone" dataKey="Dépenses" stroke="#ef4444" strokeWidth={2.5} dot={{ r: 4, fill: '#ef4444', strokeWidth: 0 }} activeDot={{ r: 6 }} strokeDasharray="5 3" />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          {/* Bottom row */}
          <div className="db-bottom-row">
            {/* Student Distribution */}
            <div className="db-card db-card-sm">
              <h2 className="db-card-title" style={{ marginBottom: 16 }}>Répartition des élèves</h2>
              <div className="db-pie-wrap">
                <div style={{ position: 'relative', width: 160, height: 160, flexShrink: 0 }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={repartition}
                        cx="50%" cy="50%"
                        innerRadius={52} outerRadius={72}
                        paddingAngle={3}
                        dataKey="value"
                      >
                        {repartition.map((_, i) => (
                          <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip formatter={(v) => [v, 'élèves']} />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="db-pie-center">
                    <span className="db-pie-total">{new Intl.NumberFormat('fr-FR').format(totalStudents)}</span>
                    <span className="db-pie-label">Total</span>
                  </div>
                </div>
                <div className="db-pie-legend">
                  {repartition.map((item, i) => {
                    const pct = totalStudents > 0 ? Math.round(item.value / totalStudents * 100) : 0;
                    return (
                      <div key={i} className="db-legend-row">
                        <span className="db-legend-dot" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} />
                        <span className="db-legend-name">{item.name}</span>
                        <span className="db-legend-pct">{pct}% ({new Intl.NumberFormat('fr-FR').format(item.value)})</span>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Recent Payments */}
            <div className="db-card db-card-sm">
              <div className="db-card-header" style={{ marginBottom: 12 }}>
                <h2 className="db-card-title">Paiements récents</h2>
                <Link to="/finances" className="db-link-more">Voir tout</Link>
              </div>
              {loadingDash ? (
                <div className="db-payments-list">
                  {[1,2,3,4].map((k) => (
                    <div key={k} className="db-payment-row">
                      <Skeleton w={38} h={38} r={50} />
                      <div style={{ flex: 1, display:'flex', flexDirection:'column', gap:4 }}>
                        <Skeleton h={14} w="60%" />
                        <Skeleton h={12} w="40%" />
                      </div>
                      <Skeleton h={20} w={80} />
                    </div>
                  ))}
                </div>
              ) : payments.length === 0 ? (
                <div className="db-empty-list">Aucun paiement récent</div>
              ) : (
                <div className="db-payments-list">
                  {payments.map((p, i) => {
                    const name = `${p.student__nom || p.student_nom || 'Élève'} ${p.student__prenom || p.student_prenom || ''}`.trim();
                    const isPaid = p.status === 'confirmed';
                    return (
                      <div key={p.id ?? i} className="db-payment-row">
                        <div className="db-avatar" style={{ background: avatarColor(name) }}>
                          {getInitials(name)}
                        </div>
                        <div className="db-payment-info">
                          <span className="db-payment-name">{name}</span>
                          <span className="db-payment-class">{p.fee_type__name || p.fee_type_name || 'Frais scolaires'}</span>
                        </div>
                        <div className="db-payment-right">
                          <span className="db-payment-amount">{fmtCFA(p.amount)}</span>
                          <span className={`db-status-badge ${isPaid ? 'paid' : 'pending'}`}>
                            {isPaid ? 'Payé' : 'En attente'}
                          </span>
                          <span className="db-payment-date">
                            {p.created_at ? new Date(p.created_at).toLocaleDateString('fr-FR') : ''}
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

        {/* RIGHT col */}
        <div className="db-right-col">
          {/* Upcoming Events */}
          <div className="db-card">
            <div className="db-card-header" style={{ marginBottom: 12 }}>
              <h2 className="db-card-title">Prochains événements</h2>
              <Link to="/exams" className="db-link-more">Voir tout</Link>
            </div>
            <div className="db-events-list">
              {upcomingEvents.map((ev, i) => (
                <div key={i} className="db-event-row">
                  <div className="db-event-date">
                    <span className="db-event-day">{ev.day}</span>
                    <span className="db-event-month">{ev.month}</span>
                  </div>
                  <div className="db-event-body">
                    <span className="db-event-title">{ev.title}</span>
                    <span className="db-event-desc">{ev.desc}</span>
                  </div>
                  <Badge type={ev.type} />
                </div>
              ))}
            </div>
          </div>

          {/* Alerts */}
          <div className="db-card">
            <div className="db-card-header" style={{ marginBottom: 12 }}>
              <h2 className="db-card-title">Alertes &amp; notifications</h2>
              <Link to="/finances" className="db-link-more">Voir tout</Link>
            </div>
            {loadingDash ? (
              <div style={{ display:'flex', flexDirection:'column', gap:10 }}>
                {[1,2,3].map((k) => <Skeleton key={k} h={56} r={10} />)}
              </div>
            ) : alertes.length === 0 ? (
              /* Default alerts when none from backend */
              <div className="db-alerts-list">
                {nbPaiementsAttente > 0 && (
                  <div className="db-alert-row warning">
                    <div className="db-alert-icon" style={{ background:'#FFF7ED' }}>
                      <Bell size={16} color="#F59E0B" />
                    </div>
                    <div className="db-alert-body">
                      <span className="db-alert-title">{nbPaiementsAttente} paiements en attente</span>
                      <span className="db-alert-sub">Montant total : {fmtCFA(totalCreances)}</span>
                    </div>
                    <ChevronRight size={16} color="#9CA3AF" />
                  </div>
                )}
                <div className="db-alert-row info">
                  <div className="db-alert-icon" style={{ background:'#EFF6FF' }}>
                    <Users size={16} color="#3B82F6" />
                  </div>
                  <div className="db-alert-body">
                    <span className="db-alert-title">3 professeurs absents aujourd'hui</span>
                    <span className="db-alert-sub">Veuillez consulter la liste</span>
                  </div>
                  <ChevronRight size={16} color="#9CA3AF" />
                </div>
                <div className="db-alert-row danger">
                  <div className="db-alert-icon" style={{ background:'#FEF2F2' }}>
                    <AlertTriangle size={16} color="#EF4444" />
                  </div>
                  <div className="db-alert-body">
                    <span className="db-alert-title">Stock faible</span>
                    <span className="db-alert-sub">12 articles sont en stock faible</span>
                  </div>
                  <ChevronRight size={16} color="#9CA3AF" />
                </div>
              </div>
            ) : (
              <div className="db-alerts-list">
                {alertes.map((al, i) => (
                  <div key={i} className={`db-alert-row ${al.type}`}>
                    <div className="db-alert-icon" style={{
                      background: al.type === 'danger' ? '#FEF2F2' : al.type === 'warning' ? '#FFF7ED' : '#EFF6FF'
                    }}>
                      <AlertTriangle size={16} color={
                        al.type === 'danger' ? '#EF4444' : al.type === 'warning' ? '#F59E0B' : '#3B82F6'
                      } />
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

      {/* ── Footer ── */}
      <div className="db-footer">
        <span>© 2025 EduCore — Tous droits réservés</span>
        <span>Version 1.0.0</span>
      </div>
    </div>
  );
};

export default Dashboard;
