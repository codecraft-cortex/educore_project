import React, { useEffect, useState, useMemo, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import {
  History,
  Shield,
  Key,
  Users,
  CreditCard,
  Search,
  RefreshCw,
  Download,
  AlertTriangle,
  CheckCircle,
  Eye,
  Filter,
  Lock,
  Calendar,
  Layers,
  ArrowUpDown,
} from 'lucide-react';
import api from '../../services/api';
import './AuditLogs.css';

const formatAuditSummary = (summary, isEn) => {
  if (!summary) return '—';
  if (!isEn) return summary;
  return summary
    .replace(/^Connexion réussie\s*:/i, 'Successful login:')
    .replace(/^Connexion réussie support\s*:/i, 'Support login:')
    .replace(/^Paiement créé\s*:/i, 'Payment created:')
    .replace(/^Reçu annulé\s*:/i, 'Receipt canceled:')
    .replace(/^Échec mot de passe sensible\s*:/i, 'Failed sensitive password:')
    .replace(/^Action confirmée avec mot de passe\s*:/i, 'Action confirmed with password:')
    .replace(/^Création utilisateur\s*:/i, 'User created:')
    .replace(/^Suppression utilisateur\s*:/i, 'User deleted:')
    .replace(/^Mise à jour utilisateur\s*:/i, 'User updated:')
    .replace(/^Promotion appliquée\s*:/i, 'Promotion applied:');
};

const formatAuditRole = (role, isEn) => {
  if (!role) return '';
  if (!isEn) return role;
  const map = {
    Administrateur: 'Administrator',
    Admin: 'Admin',
    Enseignant: 'Teacher',
    Comptable: 'Accountant',
    Secrétaire: 'Secretary',
    Superadmin: 'Superadmin',
    Proviseur: 'Principal',
    Surveillant: 'Discipline Master',
    Parent: 'Parent',
    Élève: 'Student',
  };
  return map[role] || role;
};

export default function AuditLogs() {
  const { t, i18n } = useTranslation();
  const isEn = i18n.language?.startsWith('en');

  const [logs, setLogs] = useState([]);
  const [stats, setStats] = useState({
    total_events: 0,
    today_events: 0,
    login_events: 0,
    finance_events: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedLog, setSelectedLog] = useState(null);

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (selectedCategory !== 'all') {
        params.category = selectedCategory;
      }
      if (searchQuery.trim()) {
        params.search = searchQuery.trim();
      }
      const res = await api.get('/audit-logs/', { params });
      setLogs(res.data?.results || []);
      if (res.data?.stats) {
        setStats(res.data.stats);
      }
    } catch (err) {
      console.error('Failed to load audit logs:', err);
      setError(
        isEn
          ? 'Failed to load audit records. Please try again.'
          : 'Impossible de charger le journal d’audit. Veuillez réessayer.',
      );
    } finally {
      setLoading(false);
    }
  }, [selectedCategory, searchQuery, isEn]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchLogs();
    }, 250);
    return () => clearTimeout(timer);
  }, [fetchLogs]);

  const categories = [
    { id: 'all', label: isEn ? 'All events' : 'Tous les événements', icon: Layers },
    { id: 'logins', label: isEn ? 'User logins' : 'Connexions utilisateurs', icon: Key },
    { id: 'finances', label: isEn ? 'Finances & Receipts' : 'Finances & Reçus', icon: CreditCard },
    { id: 'security', label: isEn ? 'Security & Passwords' : 'Sécurité & Mots de passe', icon: Shield },
    { id: 'academic', label: isEn ? 'Academic & Grades' : 'Pédagogie & Notes', icon: Users },
  ];

  const getActionBadge = (action) => {
    switch (action) {
      case 'user_login':
        return { label: isEn ? 'Login' : 'Connexion', color: 'blue' };
      case 'sa_impersonation':
        return { label: isEn ? 'Support Login' : 'Connexion Support', color: 'purple' };
      case 'cancel_transaction_receipt':
        return { label: isEn ? 'Receipt Canceled' : 'Reçu annulé', color: 'red' };
      case 'payment_created':
        return { label: isEn ? 'Payment' : 'Paiement', color: 'green' };
      case 'sensitive_action_confirmed':
        return { label: isEn ? 'Password Verified' : 'Action confirmée', color: 'amber' };
      case 'sensitive_action_failed_password':
        return { label: isEn ? 'Password Failed' : 'Échec mot de passe', color: 'red' };
      case 'user_created':
        return { label: isEn ? 'User Created' : 'Compte créé', color: 'green' };
      case 'user_deleted':
        return { label: isEn ? 'User Deleted' : 'Compte supprimé', color: 'red' };
      default:
        return { label: action.replace(/_/g, ' '), color: 'slate' };
    }
  };

  const handleExportCSV = () => {
    if (!logs.length) return;
    const headers = ['ID', 'Date', 'Utilisateur', 'Role', 'Action', 'Resume', 'IP'];
    const rows = logs.map((l) => [
      l.id,
      l.created_at,
      l.actor_name || l.actor_username || 'Système',
      l.actor_role || '',
      l.action,
      `"${(l.summary || '').replace(/"/g, '""')}"`,
      l.ip || '',
    ]);
    const csvContent = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `journal_audit_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="audit-root">
      {/* Header section */}
      <header className="audit-header">
        <div className="audit-header-copy">
          <div className="audit-badge-pill">
            <Shield size={14} />
            <span>{isEn ? 'Security & Compliance' : 'Sécurité & Traçabilité'}</span>
          </div>
          <h1 className="audit-title">
            {isEn ? 'Audit Logs & Login Tracing' : 'Journal d’Audit & Connexions'}
          </h1>
          <p className="audit-subtitle">
            {isEn
              ? 'Real-time traceability of user connections, financial operations, and security-sensitive actions in your school.'
              : 'Traçabilité en temps réel des connexions de vos collaborateurs, des opérations financières et des actions sensibles de votre établissement.'}
          </p>
        </div>
        <div className="audit-header-actions">
          <button
            type="button"
            className="audit-btn audit-btn-outline"
            onClick={fetchLogs}
            disabled={loading}
          >
            <RefreshCw size={15} className={loading ? 'audit-spin' : ''} />
            <span>{isEn ? 'Refresh' : 'Actualiser'}</span>
          </button>
          <button
            type="button"
            className="audit-btn audit-btn-primary"
            onClick={handleExportCSV}
            disabled={!logs.length}
          >
            <Download size={15} />
            <span>{isEn ? 'Export CSV' : 'Exporter CSV'}</span>
          </button>
        </div>
      </header>

      {/* Metric stats cards */}
      <div className="audit-stats-grid">
        <div className="audit-stat-card">
          <div className="audit-stat-icon is-blue">
            <History size={20} />
          </div>
          <div>
            <span className="audit-stat-label">
              {isEn ? 'Total Logged Events' : 'Total des événements'}
            </span>
            <strong className="audit-stat-value">{stats.total_events}</strong>
          </div>
        </div>

        <div className="audit-stat-card">
          <div className="audit-stat-icon is-emerald">
            <Key size={20} />
          </div>
          <div>
            <span className="audit-stat-label">
              {isEn ? 'Recorded Logins' : 'Connexions enregistrées'}
            </span>
            <strong className="audit-stat-value">{stats.login_events}</strong>
          </div>
        </div>

        <div className="audit-stat-card">
          <div className="audit-stat-icon is-amber">
            <CreditCard size={20} />
          </div>
          <div>
            <span className="audit-stat-label">
              {isEn ? 'Financial Operations' : 'Opérations financières'}
            </span>
            <strong className="audit-stat-value">{stats.finance_events}</strong>
          </div>
        </div>

        <div className="audit-stat-card">
          <div className="audit-stat-icon is-purple">
            <Calendar size={20} />
          </div>
          <div>
            <span className="audit-stat-label">
              {isEn ? 'Events Today' : 'Événements aujourd’hui'}
            </span>
            <strong className="audit-stat-value">{stats.today_events}</strong>
          </div>
        </div>
      </div>

      {/* Filter and search toolbar */}
      <div className="audit-toolbar">
        <div className="audit-categories" role="tablist">
          {categories.map((c) => {
            const Icon = c.icon;
            const active = selectedCategory === c.id;
            return (
              <button
                key={c.id}
                type="button"
                role="tab"
                aria-selected={active}
                className={`audit-category-tab ${active ? 'is-active' : ''}`}
                onClick={() => setSelectedCategory(c.id)}
              >
                <Icon size={15} />
                <span>{c.label}</span>
              </button>
            );
          })}
        </div>

        <div className="audit-search-wrap">
          <Search size={16} className="audit-search-icon" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={isEn ? 'Search by user, IP, summary...' : 'Filtrer par utilisateur, IP, résumé...'}
            className="audit-search-input"
          />
        </div>
      </div>

      {/* Error notice */}
      {error ? (
        <div className="audit-alert-error" role="alert">
          <AlertTriangle size={18} />
          <span>{error}</span>
        </div>
      ) : null}

      {/* Data table */}
      <div className="audit-table-card">
        {loading && !logs.length ? (
          <div className="audit-empty-state">
            <RefreshCw size={28} className="audit-spin" />
            <p>{isEn ? 'Loading audit logs...' : 'Chargement du journal d’audit...'}</p>
          </div>
        ) : !logs.length ? (
          <div className="audit-empty-state">
            <History size={36} className="audit-empty-icon" />
            <h3>{isEn ? 'No records found' : 'Aucun événement trouvé'}</h3>
            <p>
              {isEn
                ? 'No activity matches your active category or search query.'
                : 'Aucune action ne correspond à cette catégorie ou recherche.'}
            </p>
          </div>
        ) : (
          <div className="audit-table-responsive">
            <table className="audit-table">
              <thead>
                <tr>
                  <th>{isEn ? 'Date & Time' : 'Date & Heure'}</th>
                  <th>{isEn ? 'User & Role' : 'Utilisateur & Rôle'}</th>
                  <th>{isEn ? 'Event' : 'Événement'}</th>
                  <th>{isEn ? 'Summary / Action' : 'Résumé de l’action'}</th>
                  <th>{isEn ? 'IP Address' : 'Adresse IP'}</th>
                  <th className="audit-th-actions">{isEn ? 'Details' : 'Détails'}</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log) => {
                  const badge = getActionBadge(log.action);
                  const dateStr = log.created_at
                    ? new Date(log.created_at).toLocaleString(isEn ? 'en-US' : 'fr-FR', {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                        second: '2-digit',
                      })
                    : '—';

                  return (
                    <tr key={log.id} className="audit-table-row">
                      <td className="audit-cell-date">
                        <span className="audit-date-str">{dateStr}</span>
                      </td>

                      <td className="audit-cell-user">
                        <div className="audit-user-info">
                          <strong className="audit-user-name">
                            {log.actor_name || log.actor_username || (isEn ? 'System' : 'Système')}
                          </strong>
                          {log.actor_username && log.actor_name !== log.actor_username ? (
                            <span className="audit-user-login">@{log.actor_username}</span>
                          ) : null}
                          {log.actor_role ? (
                            <span className="audit-user-role-badge">
                              {formatAuditRole(log.actor_role, isEn)}
                            </span>
                          ) : null}
                        </div>
                      </td>

                      <td className="audit-cell-event">
                        <span className={`audit-badge is-${badge.color}`}>
                          {badge.label}
                        </span>
                      </td>

                      <td className="audit-cell-summary">
                        <p className="audit-summary-text" title={log.summary}>
                          {formatAuditSummary(log.summary, isEn)}
                        </p>
                      </td>

                      <td className="audit-cell-ip">
                        <code className="audit-ip-code">{log.ip || '—'}</code>
                      </td>

                      <td className="audit-cell-actions">
                        {log.diff && Object.keys(log.diff).length > 0 ? (
                          <button
                            type="button"
                            className="audit-view-btn"
                            onClick={() => setSelectedLog(log)}
                            title={isEn ? 'View technical diff' : 'Voir les détails techniques'}
                          >
                            <Eye size={15} />
                          </button>
                        ) : (
                          <span className="audit-view-empty">—</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Details modal */}
      {selectedLog ? (
        <div className="audit-modal-overlay" onClick={() => setSelectedLog(null)}>
          <div
            className="audit-details-modal"
            role="dialog"
            aria-modal="true"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="audit-modal-head">
              <h3>
                {isEn ? 'Audit Record Details' : 'Détails de l’événement d’audit'} #{selectedLog.id}
              </h3>
              <button
                type="button"
                className="audit-modal-close"
                onClick={() => setSelectedLog(null)}
              >
                ✕
              </button>
            </div>
            <div className="audit-modal-body">
              <div className="audit-modal-meta">
                <p>
                  <strong>{isEn ? 'Action:' : 'Action :'}</strong> {selectedLog.action}
                </p>
                <p>
                  <strong>{isEn ? 'User:' : 'Utilisateur :'}</strong>{' '}
                  {selectedLog.actor_name || selectedLog.actor_username || 'Système'}
                </p>
                <p>
                  <strong>{isEn ? 'Date:' : 'Date :'}</strong> {selectedLog.created_at}
                </p>
                <p>
                  <strong>{isEn ? 'IP Address:' : 'Adresse IP :'}</strong> {selectedLog.ip || '—'}
                </p>
                <p>
                  <strong>{isEn ? 'Summary:' : 'Résumé :'}</strong> {selectedLog.summary}
                </p>
              </div>
              <div className="audit-modal-diff">
                <h4>{isEn ? 'Recorded Payload / Diff' : 'Données enregistrées (Payload)'}</h4>
                <pre>{JSON.stringify(selectedLog.diff, null, 2)}</pre>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
