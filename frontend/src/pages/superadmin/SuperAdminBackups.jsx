import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Database } from 'lucide-react';
import { createBackup, listBackups } from '../../services/superadminService';
import { formatDate } from '../../utils/format';
import { SaError, SaLoading, SaMsg, SaPageHeader } from './saShared';

const TYPES = ['full', 'schools', 'finances'];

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

  if (loading) return <SaLoading />;

  return (
    <div className="space-y-6">
      <SaPageHeader
        title={t('nav.saBackups')}
        subtitle={t('superadmin.backupsLede')}
        actions={(
          <div className="flex flex-wrap gap-2 items-center">
            <select
              value={backupType}
              onChange={(e) => setBackupType(e.target.value)}
              className="bg-white border border-slate-200 text-slate-800 text-sm rounded-lg px-3 py-2"
            >
              {TYPES.map((type) => (
                <option key={type} value={type}>{type}</option>
              ))}
            </select>
            <button
              type="button"
              disabled={busy}
              onClick={handleBackup}
              className="flex items-center gap-2 bg-primary hover:bg-primary/90 disabled:opacity-60 text-white px-4 py-2 rounded-lg text-sm font-medium"
            >
              <Database className="w-4 h-4" />
              {t('superadmin.forceBackup')}
            </button>
          </div>
        )}
      />
      <SaError message={error} />
      <SaMsg message={msg} />

      {types.length > 0 && (
        <div className="glass-panel p-4 text-sm text-slate-600 space-y-1">
          {types.map((tp) => (
            <p key={tp.type}><span className="text-slate-800 font-medium">{tp.type}</span> — {tp.description}</p>
          ))}
        </div>
      )}

      <div className="glass-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-100">
                <th className="px-4 py-3 font-medium">{t('superadmin.backupFile')}</th>
                <th className="px-4 py-3 font-medium">{t('superadmin.backupSize')}</th>
                <th className="px-4 py-3 font-medium">{t('common.date')}</th>
              </tr>
            </thead>
            <tbody>
              {backups.map((b) => (
                <tr key={b.filename} className="border-b border-slate-100 text-slate-700">
                  <td className="px-4 py-3 font-mono text-xs text-slate-800">{b.filename}</td>
                  <td className="px-4 py-3">{Math.round((b.size_bytes || 0) / 1024)} Ko</td>
                  <td className="px-4 py-3">{formatDate(b.created_at)}</td>
                </tr>
              ))}
              {backups.length === 0 && (
                <tr>
                  <td colSpan={3} className="px-4 py-10 text-center text-slate-500">{t('superadmin.noBackups')}</td>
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
