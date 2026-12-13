import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Database, HardDrive, Clock, ShieldCheck, Building2, Wallet, Loader2, Play, FileArchive,
} from 'lucide-react';
import { createBackup, listBackups } from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import { KPICard, SaError, SaLoading, SaMsg, SaPageHeader } from './saShared';

const SCOPE_META = {
  full: {
    icon: Database,
    accent: 'text-amber-400',
    border: 'border-amber-500/50 bg-amber-500/10',
    fallback: 'Sauvegarde complète de la base PostgreSQL',
  },
  schools: {
    icon: Building2,
    accent: 'text-sky-400',
    border: 'border-sky-500/50 bg-sky-500/10',
    fallback: 'Écoles, classes et comptes utilisateurs',
  },
  finances: {
    icon: Wallet,
    accent: 'text-emerald-400',
    border: 'border-emerald-500/50 bg-emerald-500/10',
    fallback: 'Transactions financières et abonnements',
  },
};

const formatSize = (bytes) => {
  const b = Number(bytes) || 0;
  if (b >= 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(2)} Mo`;
  return `${Math.max(1, Math.round(b / 1024))} Ko`;
};

const SuperAdminBackups = () => {
  const { t } = useTranslation();
  const [backups, setBackups] = useState([]);
  const [types, setTypes] = useState([]);
  const [backupType, setBackupType] = useState('full');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [msg, setMsg] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await listBackups();
      setBackups(data.backups || []);
      setTypes(data.types_disponibles || []);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadSuperadmin'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleBackup = async () => {
    setBusy(true);
    setMsg('');
    setError('');
    try {
      const result = await createBackup(backupType);
      if (result.success) {
        setMsg(result.message || t('superadmin.backupSuccess'));
      } else {
        setError(result.error || result.message || t('errors.loadFailed'));
      }
      await load();
    } catch (err) {
      setError(err.response?.data?.error || err.response?.data?.message || t('errors.loadFailed'));
    } finally {
      setBusy(false);
    }
  };

  const totalBytes = useMemo(
    () => backups.reduce((acc, b) => acc + (Number(b.size_bytes) || 0), 0),
    [backups],
  );
  const lastBackup = backups[0];

  const scopeList = useMemo(() => {
    if (types.length > 0) return types;
    return [
      { type: 'full', description: SCOPE_META.full.fallback },
      { type: 'schools', description: SCOPE_META.schools.fallback },
      { type: 'finances', description: SCOPE_META.finances.fallback },
    ];
  }, [types]);

  if (loading) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saBackups')}
        subtitle={t('superadmin.backupsLede')}
        actions={(
          <button
            type="button"
            disabled={busy}
            onClick={handleBackup}
            className="inline-flex items-center gap-2 bg-amber-500 hover:bg-amber-400 disabled:opacity-60 text-slate-950 px-4 py-2.5 rounded-xl text-sm font-extrabold shadow-lg shadow-amber-500/20 transition-all cursor-pointer"
          >
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            <span>{t('superadmin.forceBackup')} ({backupType})</span>
          </button>
        )}
      />

      <SaError message={error} />
      <SaMsg message={msg} />

      {/* Telemetry summary strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KPICard
          icon={FileArchive}
          label="Snapshots"
          value={backups.length}
          sub="PostgreSQL · pg_dump"
          color="bg-amber-500"
        />
        <KPICard
          icon={HardDrive}
          label="Stockage utilisé"
          value={backups.length > 0 ? formatSize(totalBytes) : '0 Ko'}
          sub="Archives locales chiffrées"
          color="bg-sky-500"
        />
        <KPICard
          icon={Clock}
          label="Dernière sauvegarde"
          value={lastBackup ? formatDate(lastBackup.created_at) : '—'}
          sub={lastBackup ? lastBackup.filename : 'Aucun snapshot récent'}
          color="bg-emerald-500"
        />
      </div>

      {/* Interactive Scope Selector */}
      <div className="sa-cp-panel p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">
              BACKUP PROFILE
            </p>
            <h2 className="text-sm font-bold text-slate-100 mt-0.5">
              Sélectionnez le périmètre de sauvegarde
            </h2>
          </div>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-mono text-emerald-400 bg-emerald-500/10 border border-emerald-500/25 px-2.5 py-1 rounded-md">
            <ShieldCheck className="w-3.5 h-3.5" />
            READY
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
          {scopeList.map((tp) => {
            const meta = SCOPE_META[tp.type] || SCOPE_META.full;
            const Icon = meta.icon;
            const selected = backupType === tp.type;
            return (
              <button
                key={tp.type}
                type="button"
                onClick={() => setBackupType(tp.type)}
                className={`text-left rounded-xl p-4 border transition-all cursor-pointer ${
                  selected
                    ? `${meta.border} shadow-md`
                    : 'border-slate-800 bg-[#080D18] hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="font-mono text-xs font-extrabold uppercase tracking-wider text-slate-100">
                    {tp.type}
                  </span>
                  <Icon className={`w-4 h-4 ${meta.accent}`} />
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">
                  {tp.description || meta.fallback}
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Snapshots History Table */}
      <div className="sa-cp-panel overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800/80 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-100">Historique des sauvegardes</h2>
          <span className="font-mono text-[11px] text-slate-400">{backups.length} fichier(s)</span>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-[11px] font-mono uppercase tracking-wider text-slate-400 bg-[#080D18] border-b border-slate-800">
                <th className="px-5 py-3 font-semibold">{t('superadmin.backupFile')}</th>
                <th className="px-5 py-3 font-semibold">{t('superadmin.backupSize')}</th>
                <th className="px-5 py-3 font-semibold">{t('common.date')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {backups.map((b) => (
                <tr key={b.filename} className="hover:bg-slate-800/35 transition-colors">
                  <td className="px-5 py-3.5 font-mono text-xs text-amber-300">{b.filename}</td>
                  <td className="px-5 py-3.5 font-mono text-xs text-slate-300">{formatSize(b.size_bytes)}</td>
                  <td className="px-5 py-3.5 text-xs text-slate-400">{formatDate(b.created_at)}</td>
                </tr>
              ))}
              {backups.length === 0 && (
                <tr>
                  <td colSpan={3} className="px-6 py-14 text-center">
                    <div className="flex flex-col items-center gap-2.5">
                      <div className="w-11 h-11 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-center text-slate-500">
                        <Database className="w-5 h-5" />
                      </div>
                      <p className="text-sm font-semibold text-slate-300">{t('superadmin.noBackups')}</p>
                      <p className="text-xs text-slate-500 max-w-md">
                        Choisissez un périmètre ci-dessus puis cliquez sur « {t('superadmin.forceBackup')} » pour générer un snapshot PostgreSQL.
                      </p>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminBackups;
