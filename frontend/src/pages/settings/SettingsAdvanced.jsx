import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Shield, Cloud, Database, Settings2, ClipboardList,
  Activity, Crown, ChevronRight, RefreshCw, Download,
  Wifi, WifiOff, Calendar, Clock, Globe, DollarSign,
  Mail, MessageSquare, Palette, CalendarDays, Check,
  Lock, Key, Smartphone, History, HardDrive, Zap,
} from 'lucide-react';
import { ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import './SettingsAdvanced.css';

// ─── Helpers ────────────────────────────────────────────────────────────────

const avatarColors = [
  '#4F46E5', '#10B981', '#F59E0B', '#8B5CF6', '#06B6D4', '#EF4444',
];
const avatarColor = (name = '') =>
  avatarColors[name.charCodeAt(0) % avatarColors.length];

const getInitials = (name = '') =>
  name.split(' ').map((w) => w[0]).join('').toUpperCase().slice(0, 2);

// ─── Toggle Switch ───────────────────────────────────────────────────────────
const Toggle = ({ checked, onChange, id }) => (
  <label className="sa-switch" htmlFor={id}>
    <input id={id} type="checkbox" checked={checked} onChange={onChange} />
    <span className="sa-switch-slider" />
  </label>
);

// ─── Security Score Donut ────────────────────────────────────────────────────
const SCORE_PCT = 96;
const scoreData = [
  { value: SCORE_PCT },
  { value: 100 - SCORE_PCT },
];
const SCORE_COLORS = ['#10B981', '#F1F5F9'];

const SecurityScore = () => (
  <div className="sa-card">
    <div className="sa-card-header">
      <div className="sa-card-icon" style={{ background: '#F0FDF4' }}>
        <Shield size={20} color="#10B981" />
      </div>
      <div className="sa-card-title-wrap">
        <h3 className="sa-card-title">Score de sécurité</h3>
      </div>
    </div>

    <div className="sa-score-wrap">
      <div className="sa-score-donut">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={scoreData}
              cx="50%" cy="50%"
              innerRadius={36} outerRadius={48}
              startAngle={90} endAngle={-270}
              dataKey="value"
              strokeWidth={0}
            >
              {scoreData.map((_, i) => (
                <Cell key={i} fill={SCORE_COLORS[i]} />
              ))}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
        <div className="sa-score-center">
          <span className="sa-score-pct">{SCORE_PCT}%</span>
          <span className="sa-score-label">Excellent</span>
        </div>
      </div>

      <div className="sa-score-checklist">
        {[
          'Authentification forte',
          'Chiffrement des données',
          'Sauvegardes à jour',
          'Sessions sécurisées',
          'Protection anti-intrusion',
        ].map((item) => (
          <div className="sa-score-check" key={item}>
            <span>
              <span className="sa-check-icon">
                <Check size={10} color="#FFFFFF" strokeWidth={3} />
              </span>
              {item}
            </span>
            <span className="sa-score-status">Actif</span>
          </div>
        ))}
      </div>
    </div>

    <button className="sa-score-link">
      <span>Voir le rapport de sécurité détaillé</span>
      <ChevronRight size={16} />
    </button>
  </div>
);

// ─── Cloud Sync Status ───────────────────────────────────────────────────────
const CloudSyncStatus = () => (
  <div className="sa-card">
    <div className="sa-card-header">
      <div className="sa-card-icon" style={{ background: '#EFF6FF' }}>
        <Cloud size={20} color="#2563EB" />
      </div>
      <div className="sa-card-title-wrap">
        <h3 className="sa-card-title">Statut de la synchronisation cloud</h3>
      </div>
      <span className="sa-card-badge blue">En temps réel</span>
    </div>

    <div className="sa-sync-list">
      {[
        { icon: <Wifi size={14} color="#64748B" />, key: 'Statut', val: 'Synchronisé', cls: 'green' },
        { icon: <Zap size={14} color="#64748B" />, key: 'Latence', val: '23 ms', cls: '' },
        { icon: <Activity size={14} color="#64748B" />, key: 'Disponibilité', val: '100%', cls: '' },
        { icon: <Clock size={14} color="#64748B" />, key: 'Dernière vérification', val: "Aujourd'hui à 08:45", cls: '' },
      ].map(({ icon, key, val, cls }) => (
        <div className="sa-sync-row" key={key}>
          <span className="sa-sync-key">{icon} {key}</span>
          <span className={`sa-sync-val ${cls}`}>{val}</span>
        </div>
      ))}
    </div>

    <button className="sa-sync-detail-link">
      <span>Voir les détails de synchronisation</span>
      <ChevronRight size={16} />
    </button>
  </div>
);

// ─── System Health ───────────────────────────────────────────────────────────
const SystemHealth = () => (
  <div className="sa-card">
    <div className="sa-card-header">
      <div className="sa-card-icon" style={{ background: '#FFF7ED' }}>
        <Activity size={20} color="#F59E0B" />
      </div>
      <div className="sa-card-title-wrap">
        <h3 className="sa-card-title">Santé du système</h3>
      </div>
    </div>

    <div className="sa-health-list">
      {[
        { icon: <Zap size={14} color="#64748B" />, key: 'Uptime du serveur', val: '99.98%', cls: 'green' },
        { icon: <Database size={14} color="#64748B" />, key: 'Base de données', val: 'Opérationnel', cls: 'green' },
        { icon: <HardDrive size={14} color="#64748B" />, key: 'Stockage', val: '78% utilisé', cls: 'amber' },
        { icon: <Clock size={14} color="#64748B" />, key: 'File d\'attente (Jobs)', val: '2 en attente', cls: 'amber' },
      ].map(({ icon, key, val, cls }) => (
        <div className="sa-health-row" key={key}>
          <span className="sa-health-key">{icon} {key}</span>
          <span className={`sa-health-val ${cls}`}>{val}</span>
        </div>
      ))}
    </div>

    <button className="sa-sync-detail-link" style={{ marginTop: 12 }}>
      <span>Voir tous les services</span>
      <ChevronRight size={16} />
    </button>
  </div>
);

// ─── Subscription Status ─────────────────────────────────────────────────────
const SubscriptionStatus = () => (
  <div className="sa-card">
    <div className="sa-card-header">
      <div className="sa-card-icon" style={{ background: '#FFFBEB' }}>
        <Crown size={20} color="#F59E0B" />
      </div>
      <div className="sa-card-title-wrap">
        <h3 className="sa-card-title">Statut de l'abonnement</h3>
      </div>
    </div>

    <div>
      {[
        { key: 'Plan actuel', val: 'Premium', cls: 'premium' },
        { key: 'Statut', val: 'Actif', cls: 'active' },
        { key: 'Prochain paiement', val: '10 Juin 2025', cls: '' },
      ].map(({ key, val, cls }) => (
        <div className="sa-sub-row" key={key}>
          <span className="sa-sub-key">{key}</span>
          <span className={`sa-sub-val ${cls}`}>{val}</span>
        </div>
      ))}
    </div>

    <Link to="/settings/subscription" className="sa-manage-link">
      <span>Gérer l'abonnement</span>
      <ChevronRight size={16} />
    </Link>
  </div>
);

// ─── Audit Log ───────────────────────────────────────────────────────────────
const AUDIT_EVENTS = [
  {
    dot: 'blue',
    event: 'Connexion utilisateur',
    desc: 'John Admin s\'est connecté au système',
    time: "Aujourd'hui 08:45",
    user: 'John Admin',
  },
  {
    dot: 'green',
    event: 'Paiement validé',
    desc: 'Paiement de 150 000 FCFA validé pour Bella Naomi',
    time: "Aujourd'hui 08:32",
    user: 'Marie Claire',
  },
  {
    dot: 'purple',
    event: 'Élève modifié',
    desc: 'Le profil de Leukam David a été mis à jour',
    time: "Aujourd'hui 08:15",
    user: 'John Admin',
  },
  {
    dot: 'amber',
    event: 'Bulletin généré',
    desc: 'Bulletin du 2ème trimestre généré pour 38 élèves',
    time: 'Hier 16:40',
    user: 'Thomas Ngué',
  },
  {
    dot: 'blue',
    event: 'Reçu imprimé',
    desc: 'Reçu n°RC-2025-00045 imprimé',
    time: 'Hier 16:10',
    user: 'Léa Mbianda',
  },
];

const AuditLog = () => (
  <div className="sa-card" style={{ gridColumn: '1 / -1' }}>
    <div className="sa-audit-header">
      <div>
        <h3 className="sa-audit-title">Journal d'audit</h3>
        <p className="sa-audit-subtitle">Consultez les activités importantes du système</p>
      </div>
      <Link to="/settings/audit" className="sa-audit-link">Voir tout</Link>
    </div>

    <div className="sa-audit-list">
      {AUDIT_EVENTS.map((ev, i) => (
        <div className="sa-audit-row" key={i}>
          <span className={`sa-audit-dot ${ev.dot}`} />
          <div
            className="sa-audit-avatar-fallback"
            style={{ background: avatarColor(ev.user) }}
          >
            {getInitials(ev.user)}
          </div>
          <div className="sa-audit-body">
            <span className="sa-audit-event">{ev.event}</span>
            <span className="sa-audit-desc">{ev.desc}</span>
          </div>
          <div className="sa-audit-meta">
            <span className="sa-audit-time">{ev.time}</span>
            <span className="sa-audit-user">{ev.user}</span>
          </div>
        </div>
      ))}
    </div>

    <button className="sa-audit-see-all">
      <span>Voir tous les journaux</span>
      <ChevronRight size={16} />
    </button>
  </div>
);

// ─── Config System ────────────────────────────────────────────────────────────
const CONFIG_ITEMS = [
  {
    icon: <CalendarDays size={18} color="#4F46E5" />,
    iconBg: '#EEF2FF',
    label: 'Année scolaire',
    value: '2024 - 2025',
    sub: 'En cours',
  },
  {
    icon: <Clock size={18} color="#0EA5E9" />,
    iconBg: '#E0F2FE',
    label: 'Fuseau horaire',
    value: '(UTC+1:00)',
    sub: 'Afrique/Douala',
  },
  {
    icon: <DollarSign size={18} color="#10B981" />,
    iconBg: '#D1FAE5',
    label: 'Devise',
    value: 'FCFA',
    sub: 'Franc CFA',
  },
  {
    icon: <Globe size={18} color="#8B5CF6" />,
    iconBg: '#EDE9FE',
    label: 'Langue',
    value: 'Français',
    sub: 'Langue par défaut',
  },
  {
    icon: <Mail size={18} color="#F59E0B" />,
    iconBg: '#FEF3C7',
    label: 'Serveur d\'email',
    value: 'smtp.educore.cm',
    sub: <span style={{ color: '#059669', fontWeight: 600 }}>Connecté</span>,
  },
  {
    icon: <MessageSquare size={18} color="#06B6D4" />,
    iconBg: '#CFFAFE',
    label: 'Passerelle SMS',
    value: 'MTN Momo',
    sub: <span style={{ color: '#059669', fontWeight: 600 }}>Connecté</span>,
  },
  {
    icon: <Palette size={18} color="#EC4899" />,
    iconBg: '#FCE7F3',
    label: 'Thème de l\'interface',
    value: 'Clair',
    sub: 'Thème actif',
  },
  {
    icon: <CalendarDays size={18} color="#64748B" />,
    iconBg: '#F1F5F9',
    label: 'Format de date',
    value: 'DD/MM/YYYY',
    sub: 'Format actuel',
  },
];

const ConfigSystem = () => (
  <div className="sa-card" style={{ gridColumn: '1 / -1' }}>
    <div className="sa-card-header">
      <div className="sa-card-icon" style={{ background: '#F1F5F9' }}>
        <Settings2 size={20} color="#475569" />
      </div>
      <div className="sa-card-title-wrap">
        <h3 className="sa-card-title">Configuration système</h3>
        <p className="sa-card-subtitle">Paramètres généraux de votre établissement</p>
      </div>
    </div>

    <div className="sa-config-grid">
      {CONFIG_ITEMS.map((item) => (
        <div className="sa-config-item" key={item.label}>
          <div className="sa-config-item-icon" style={{ background: item.iconBg }}>
            {item.icon}
          </div>
          <div className="sa-config-item-body">
            <span className="sa-config-item-label">{item.label}</span>
            <span className="sa-config-item-value">{item.value}</span>
            <span className="sa-config-item-sub">{item.sub}</span>
          </div>
        </div>
      ))}
    </div>

    <button className="sa-config-edit-btn">
      <Settings2 size={15} />
      Modifier la configuration système
    </button>
  </div>
);

// ─── Main Component ───────────────────────────────────────────────────────────
const SettingsAdvanced = () => {
  const [twoFA, setTwoFA] = useState(true);
  const [offlineMode, setOfflineMode] = useState(true);
  const [backupFreq, setBackupFreq] = useState('Quotidienne');

  return (
    <div className="sa-root">
      {/* ── Topbar ── */}
      <div className="sa-topbar">
        <div>
          <nav className="sa-breadcrumb">
            <Link to="/dashboard">Accueil</Link>
            <span className="sep">›</span>
            <Link to="/settings">Paramètres</Link>
            <span className="sep">›</span>
            <span className="current">Avancés, Hors-ligne &amp; Sécurité</span>
          </nav>
          <h1 className="sa-page-title">
            <span className="sa-page-icon">
              <Settings2 size={20} color="#FFFFFF" />
            </span>
            Paramètres avancés
          </h1>
        </div>
      </div>

      {/* ── Main 3-col Grid ── */}
      <div className="sa-main-grid">

        {/* ══ LEFT COL ══ */}
        <div className="sa-left-col">

          {/* Sécurité */}
          <div className="sa-card">
            <div className="sa-card-header">
              <div className="sa-card-icon" style={{ background: '#EEF2FF' }}>
                <Shield size={20} color="#4F46E5" />
              </div>
              <div className="sa-card-title-wrap">
                <h3 className="sa-card-title">Sécurité</h3>
                <p className="sa-card-subtitle">Gérez la sécurité et les accès à votre établissement</p>
              </div>
            </div>

            {/* 2FA */}
            <div className="sa-toggle-row">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Key size={14} color="#64748B" />
                <span className="sa-toggle-label">Authentification à deux facteurs (2FA)</span>
              </div>
              <Toggle id="2fa" checked={twoFA} onChange={() => setTwoFA(v => !v)} />
            </div>

            {/* Password Policy */}
            <div className="sa-toggle-row">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Lock size={14} color="#64748B" />
                <span className="sa-toggle-label">Politique de mot de passe</span>
              </div>
              <button className="sa-toggle-link">Fort (8+ caractères, chiffres, symboles) ›</button>
            </div>

            {/* Session Expiry */}
            <div className="sa-toggle-row">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Clock size={14} color="#64748B" />
                <span className="sa-toggle-label">Expiration de session</span>
              </div>
              <button className="sa-toggle-link">30 minutes d'inactivité ›</button>
            </div>

            {/* Authorized IPs */}
            <div className="sa-toggle-row">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Wifi size={14} color="#64748B" />
                <span className="sa-toggle-label">Adresses IP autorisées</span>
              </div>
              <button className="sa-toggle-link">3 IP configurées ›</button>
            </div>

            {/* Connection History */}
            <div className="sa-toggle-row">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <History size={14} color="#64748B" />
                <span className="sa-toggle-label">Historique des connexions</span>
              </div>
              <button className="sa-toggle-link">Voir l'historique</button>
            </div>

            {/* Connected Devices */}
            <div className="sa-toggle-row">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Smartphone size={14} color="#64748B" />
                <span className="sa-toggle-label">Appareils connectés</span>
              </div>
              <button className="sa-toggle-link">5 appareils actifs ›</button>
            </div>

            {/* Data Encryption */}
            <div className="sa-toggle-row">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Shield size={14} color="#64748B" />
                <span className="sa-toggle-label">Chiffrement des données</span>
              </div>
              <span className="sa-badge-value green">AES-256 Active</span>
            </div>
          </div>

          {/* Sauvegardes automatiques */}
          <div className="sa-card">
            <div className="sa-card-header">
              <div className="sa-card-icon" style={{ background: '#EFF6FF' }}>
                <Database size={20} color="#2563EB" />
              </div>
              <div className="sa-card-title-wrap">
                <h3 className="sa-card-title">Sauvegardes automatiques</h3>
                <p className="sa-card-subtitle">Protégez vos données avec des sauvegardes régulières</p>
              </div>
            </div>

            <div className="sa-field-row">
              <span className="sa-field-label">Fréquence de sauvegarde</span>
              <select
                className="sa-select"
                value={backupFreq}
                onChange={(e) => setBackupFreq(e.target.value)}
              >
                {['Quotidienne', 'Hebdomadaire', 'Mensuelle'].map(opt => (
                  <option key={opt}>{opt}</option>
                ))}
              </select>
            </div>

            <div className="sa-field-row">
              <span className="sa-field-label">Dernière sauvegarde</span>
              <span className="sa-field-value success">
                Aujourd'hui à 02:15
                <span className="sa-badge-value green">Réussie</span>
              </span>
            </div>

            <div className="sa-field-row">
              <span className="sa-field-label">Prochaine sauvegarde</span>
              <span className="sa-field-value">Dans 21h 45min</span>
            </div>

            <div className="sa-field-row">
              <span className="sa-field-label">Emplacement de stockage</span>
              <span className="sa-field-value muted">Cloud sécurisé (AWS S3)</span>
            </div>

            <div className="sa-field-row">
              <span className="sa-field-label">Rétention des sauvegardes</span>
              <span className="sa-field-value">30 jours</span>
            </div>

            <div className="sa-backup-btns">
              <button className="sa-btn-outline">
                <Download size={14} />
                Télécharger la dernière sauvegarde
              </button>
              <button className="sa-btn-outline">
                <RefreshCw size={14} />
                Restaurer une sauvegarde
              </button>
            </div>

            <div className="sa-backup-footer">
              <Check size={14} />
              Toutes vos données sont en sécurité — 4 sauvegardes disponibles
            </div>
          </div>
        </div>

        {/* ══ MIDDLE COL ══ */}
        <div className="sa-mid-col">

          {/* Mode hors-ligne */}
          <div className="sa-card">
            <div className="sa-card-header">
              <div className="sa-card-icon" style={{ background: '#F0FDF4' }}>
                <WifiOff size={20} color="#10B981" />
              </div>
              <div className="sa-card-title-wrap">
                <h3 className="sa-card-title">Mode hors-ligne</h3>
                <p className="sa-card-subtitle">Travaillez hors-ligne et synchronisez plus tard</p>
              </div>
              <Toggle
                id="offline"
                checked={offlineMode}
                onChange={() => setOfflineMode(v => !v)}
              />
            </div>

            {offlineMode && (
              <div className="sa-offline-banner">
                <div className="sa-offline-icon">
                  <WifiOff size={16} color="#FFFFFF" />
                </div>
                <div className="sa-offline-text">
                  <span className="sa-offline-title">Mode hors-ligne activé</span>
                  <span className="sa-offline-sub">L'application fonctionne actuellement hors-ligne</span>
                </div>
              </div>
            )}

            <div className="sa-info-row">
              <span className="sa-info-label">
                <span className="sa-info-dot green" />
                Statut de synchronisation
              </span>
              <span className="sa-info-value" style={{ color: '#059669' }}>Connecté au cloud</span>
            </div>

            <div className="sa-info-row">
              <span className="sa-info-label">
                <Clock size={13} color="#64748B" />
                Dernière synchronisation
              </span>
              <span className="sa-info-value">Aujourd'hui à 08:45</span>
            </div>

            <div className="sa-info-row" style={{ flexDirection: 'column', alignItems: 'stretch', gap: 8 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span className="sa-info-label">
                  <HardDrive size={13} color="#64748B" />
                  Stockage local utilisé
                </span>
                <span className="sa-info-value">2.45 Go / 5 Go (49%)</span>
              </div>
              <div className="sa-progress-bar-track">
                <div className="sa-progress-bar-fill" style={{ width: '49%' }} />
              </div>
            </div>

            <div className="sa-info-row" style={{ marginTop: 6 }}>
              <span className="sa-info-label">
                <RefreshCw size={13} color="#64748B" />
                Modifications en attente
              </span>
              <span className="sa-pending-badge">12 modifications</span>
            </div>

            <div className="sa-sync-btns">
              <button className="sa-btn-outline">
                <Download size={14} />
                Télécharger les données
              </button>
              <button className="sa-btn-primary">
                <RefreshCw size={14} />
                Synchroniser maintenant
              </button>
            </div>
          </div>

          {/* Journal d'audit — dans la colonne du milieu pour les petits écrans */}
          <div className="sa-card" style={{ '--audit-col': '1' }}>
            <div className="sa-audit-header">
              <div>
                <h3 className="sa-audit-title">Journal d'audit</h3>
                <p className="sa-audit-subtitle">Consultez les activités importantes du système</p>
              </div>
              <Link to="/settings/audit" className="sa-audit-link">Voir tout</Link>
            </div>

            <div className="sa-audit-list">
              {AUDIT_EVENTS.map((ev, i) => (
                <div className="sa-audit-row" key={i}>
                  <span className={`sa-audit-dot ${ev.dot}`} />
                  <div
                    className="sa-audit-avatar-fallback"
                    style={{ background: avatarColor(ev.user) }}
                  >
                    {getInitials(ev.user)}
                  </div>
                  <div className="sa-audit-body">
                    <span className="sa-audit-event">{ev.event}</span>
                    <span className="sa-audit-desc">{ev.desc}</span>
                  </div>
                  <div className="sa-audit-meta">
                    <span className="sa-audit-time">{ev.time}</span>
                    <span className="sa-audit-user">{ev.user}</span>
                  </div>
                </div>
              ))}
            </div>

            <button className="sa-audit-see-all">
              <span>Voir tous les journaux</span>
              <ChevronRight size={16} />
            </button>
          </div>
        </div>

        {/* ══ RIGHT COL ══ */}
        <div className="sa-right-col">
          <SecurityScore />
          <CloudSyncStatus />
          <SystemHealth />
          <SubscriptionStatus />
        </div>
      </div>

      {/* ── Config System (Full Width) ── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: 20 }}>
        <ConfigSystem />
      </div>

      {/* ── Footer ── */}
      <div className="sa-footer">
        <span>© 2025 EduCore — Tous droits réservés</span>
        <span>Version 1.0.0</span>
      </div>
    </div>
  );
};

export default SettingsAdvanced;
