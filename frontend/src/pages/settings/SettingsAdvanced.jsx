import Select from '../../components/Select';
import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Settings2,
  Wifi,
  WifiOff,
  RefreshCw,
  CloudOff,
  Crown,
  Building2,
  Gift,
  Copy,
  Check,
  User,
  Users,
  Lock,
  ChevronRight,
  AlertCircle,
  Bell,
  Sparkles,
  Send,
  Calendar,
  Globe,
  Coins,
  ShieldCheck,
  CheckCircle2,
  Info,
  GraduationCap,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import CurrencySelector from '../../components/CurrencySelector';
import LanguageSelector from '../../components/LanguageSelector';
import { useCurrencyPreference } from '../../hooks/useCurrencyPreference';
import { useLanguagePreference } from '../../hooks/useLanguagePreference';
import { useAuth } from '../../context/AuthContext';
import {
  createSchoolNotification,
  fetchSchoolProfile,
  fetchSubscription,
} from '../../services/dashboardService';
import { getPendingActions } from '../../services/db';
import { runReconnectSync, isLicenseBlocked } from '../../services/offlineSync';
import { dateLocaleFromI18n, formatDate } from '../../utils/format';

const LAST_SYNC_KEY = 'educore:lastSyncAt:v1';

function readLastSync() {
  try {
    return localStorage.getItem(LAST_SYNC_KEY);
  } catch {
    return null;
  }
}

function writeLastSync(iso) {
  try {
    localStorage.setItem(LAST_SYNC_KEY, iso);
  } catch {
    /* ignore */
  }
}

function formatSyncWhen(value, locale) {
  if (!value) return '—';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleString(locale, {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function subscriptionStatus(sub, t) {
  if (!sub) return { label: t('settings.subStatusUnknown'), tone: 'muted', bg: 'bg-slate-100 text-slate-700' };
  if (sub.is_expired) return { label: t('settings.subStatusExpired'), tone: 'danger', bg: 'bg-rose-100 text-rose-800' };
  if (sub.is_in_grace_period) return { label: t('settings.subStatusGrace'), tone: 'warn', bg: 'bg-amber-100 text-amber-800' };
  if (sub.is_currently_active || sub.is_active) return { label: t('settings.subStatusActive'), tone: 'ok', bg: 'bg-emerald-100 text-emerald-800' };
  return { label: t('settings.subStatusInactive'), tone: 'muted', bg: 'bg-slate-100 text-slate-700' };
}

function SettingsAdvanced() {
  const { t, i18n } = useTranslation();
  const { effectiveRole } = useAuth();
  const isAdmin = effectiveRole === 'admin';
  const { currencyCode, setCurrency } = useCurrencyPreference();
  const { languageCode, setLanguage } = useLanguagePreference();
  const dateLocale = dateLocaleFromI18n(i18n.language);

  const [notifForm, setNotifForm] = useState({
    title: '',
    message: '',
    type: 'info',
  });
  const [notifBusy, setNotifBusy] = useState(false);
  const [notifMsg, setNotifMsg] = useState('');

  const [isOnline, setIsOnline] = useState(
    typeof navigator !== 'undefined' ? navigator.onLine : true,
  );
  const [pendingCount, setPendingCount] = useState(0);
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState('');
  const [lastSyncAt, setLastSyncAt] = useState(() => readLastSync());

  const [school, setSchool] = useState(null);
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [copied, setCopied] = useState(false);

  const refreshPending = useCallback(async () => {
    try {
      const actions = await getPendingActions();
      setPendingCount(actions.length);
    } catch {
      setPendingCount(0);
    }
  }, []);

  useEffect(() => {
    const onOnline = () => {
      setIsOnline(true);
      void refreshPending();
    };
    const onOffline = () => setIsOnline(false);

    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    void refreshPending();

    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, [refreshPending]);

  useEffect(() => {
    let cancelled = false;
    async function loadData() {
      setLoading(true);
      setLoadError('');
      try {
        const [sch, sub] = await Promise.all([
          fetchSchoolProfile().catch(() => null),
          fetchSubscription().catch(() => null),
        ]);
        if (cancelled) return;
        setSchool(sch);
        setSubscription(sub?.subscription || sub);
      } catch {
        if (!cancelled) setLoadError(t('errors.loadFailed'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void loadData();
    return () => {
      cancelled = true;
    };
  }, [t]);

  const handleSync = async () => {
    if (!navigator.onLine || isSyncing) return;
    setIsSyncing(true);
    setSyncMessage('');
    try {
      const result = await runReconnectSync({ hydrate: true });
      setPendingCount(result.remaining);
      const now = new Date().toISOString();
      if (result.synced > 0 && result.failed === 0) {
        writeLastSync(now);
        setLastSyncAt(now);
      }
      if (isLicenseBlocked(result.license)) {
        setSyncMessage(t('network.subscriptionBlocked'));
      } else if (result.failed > 0) {
        setSyncMessage(
          t('settings.syncPartialResult', {
            synced: result.synced,
            failed: result.failed,
            remaining: result.remaining,
          }),
        );
      } else if (result.synced === 0 && result.remaining === 0) {
        writeLastSync(now);
        setLastSyncAt(now);
        setSyncMessage(t('settings.syncEmpty'));
      } else {
        writeLastSync(now);
        setLastSyncAt(now);
        setSyncMessage(t('common.actionsSynced', { count: result.synced }));
      }
    } catch {
      setSyncMessage(t('errors.syncFailed'));
      await refreshPending();
    } finally {
      setIsSyncing(false);
    }
  };

  const copyReferral = async () => {
    if (!school?.referral_code) return;
    try {
      await navigator.clipboard.writeText(school.referral_code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      /* ignore */
    }
  };

  const subTone = subscriptionStatus(subscription, t);
  const progress = school?.referral_progress;

  const handleComposeNotification = async (e) => {
    e.preventDefault();
    if (!notifForm.title.trim() || !notifForm.message.trim()) return;
    setNotifBusy(true);
    setNotifMsg('');
    try {
      await createSchoolNotification({
        title: notifForm.title.trim(),
        message: notifForm.message.trim(),
        type: notifForm.type,
        code: 'SCHOOL_NOTICE',
      });
      setNotifForm({ title: '', message: '', type: 'info' });
      setNotifMsg(t('settings.notifComposeSuccess'));
    } catch (err) {
      setNotifMsg(err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setNotifBusy(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12 animate-fadeIn">
      {/* ── Breadcrumb & Header ──────────────────────────────────── */}
      <div className="pb-2 border-b border-slate-200/80">
        <nav className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 mb-2.5">
          <Link to="/dashboard" className="hover:text-primary transition-colors">
            {t('settings.breadcrumbHome')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5 text-slate-300" />
          <Link to="/settings" className="hover:text-primary transition-colors">
            {t('settings.breadcrumbSettings')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5 text-slate-300" />
          <span className="text-slate-800 font-bold">
            {t('settings.breadcrumbAdvanced')}
          </span>
        </nav>

        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-50/90 border border-indigo-200/70 text-xs font-bold text-indigo-700 tracking-wide mb-2 uppercase">
              <Settings2 className="w-3.5 h-3.5" />
              {t('settings.badgeSystem', 'Système & Diagnostics')}
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              {t('settings.advancedTitle')}
            </h1>
            <p className="text-sm text-slate-500 mt-1 max-w-2xl">
              {t('settings.advancedLede')}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <span className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-bold border shadow-2xs ${
              isOnline
                ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                : 'bg-amber-50 text-amber-800 border-amber-200'
            }`}>
              <span className={`w-2 h-2 rounded-full ${isOnline ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'}`} />
              <span>{isOnline ? t('settings.networkOnline', 'Réseau connecté') : t('settings.networkOffline', 'Mode hors-ligne')}</span>
            </span>
          </div>
        </div>
      </div>

      {loadError ? (
        <div className="flex items-center gap-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-2xl px-4 py-3 text-sm shadow-xs animate-fadeIn">
          <AlertCircle className="w-5 h-5 text-rose-600 shrink-0" />
          <span className="font-medium">{loadError}</span>
        </div>
      ) : null}

      {/* ── Offline Synchronization Hero Card ──────────────────────── */}
      <section className="bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-slate-100">
          <div className="flex items-center gap-4">
            <div className={`w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 shadow-sm ${
              isOnline ? 'bg-emerald-500/10 text-emerald-600' : 'bg-amber-500/10 text-amber-600'
            }`}>
              {isOnline ? <Wifi className="w-6 h-6" /> : <WifiOff className="w-6 h-6" />}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-bold text-slate-900 tracking-tight">
                  {t('settings.offlineSyncTitle')}
                </h2>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                  isOnline ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
                }`}>
                  {isOnline ? t('common.online') : t('common.offline')}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">{t('settings.offlineSyncSub')}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleSync}
            disabled={!isOnline || isSyncing}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-primary text-white font-bold text-xs sm:text-sm hover:bg-primary-hover shadow-xs shadow-primary/20 transition-all disabled:opacity-50 cursor-pointer"
          >
            <RefreshCw className={`w-4 h-4 ${isSyncing ? 'animate-spin' : ''}`} />
            <span>{isSyncing ? t('common.syncing') : t('settings.syncNow')}</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-5">
          <div className="p-4 rounded-xl bg-slate-50/70 border border-slate-200/80 flex items-center justify-between">
            <div>
              <span className="block text-xs font-semibold text-slate-500 uppercase tracking-wide">
                {t('settings.queueLabel')}
              </span>
              <span className="text-lg font-extrabold text-slate-900 mt-0.5 block">
                {t('settings.pendingActionsCount', { count: pendingCount, defaultValue: `${pendingCount} actions` })}
              </span>
            </div>
            <div className={`w-9 h-9 rounded-xl flex items-center justify-center font-bold text-xs ${
              pendingCount > 0 ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-800'
            }`}>
              {pendingCount > 0 ? <CloudOff className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-50/70 border border-slate-200/80 flex items-center justify-between">
            <div>
              <span className="block text-xs font-semibold text-slate-500 uppercase tracking-wide">
                {t('settings.lastSync')}
              </span>
              <span className="text-sm font-bold text-slate-900 mt-0.5 block">
                {lastSyncAt ? formatSyncWhen(lastSyncAt, dateLocale) : '—'}
              </span>
            </div>
            <div className="w-9 h-9 rounded-xl bg-blue-100 text-blue-800 flex items-center justify-center font-bold">
              <Calendar className="w-4 h-4" />
            </div>
          </div>
        </div>

        {syncMessage && (
          <div className="mt-4 p-3.5 rounded-xl bg-blue-50 border border-blue-200 text-blue-800 text-xs font-semibold flex items-center gap-2 animate-fadeIn">
            <Info className="w-4 h-4 shrink-0" />
            <span>{syncMessage}</span>
          </div>
        )}
      </section>

      {/* ── Card Grid ────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {/* Card 1: Subscription */}
        <section className="bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl p-5 shadow-sm flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-amber-500/10 text-amber-600 flex items-center justify-center">
                  <Crown className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-sm font-bold text-slate-900">{t('settings.subscriptionCardTitle')}</h2>
                  <p className="text-[11px] text-slate-400">{t('settings.subscriptionCardSub')}</p>
                </div>
              </div>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${subTone.bg}`}>
                {loading ? '…' : subTone.label}
              </span>
            </div>

            {loading ? (
              <p className="text-xs text-slate-400">{t('common.loading')}</p>
            ) : subscription ? (
              <div className="space-y-2 p-3.5 rounded-xl bg-slate-50/70 border border-slate-200/70 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-500">{t('common.plan')}</span>
                  <span className="font-bold text-slate-900">{subscription.plan_display || subscription.plan || '—'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{t('settings.periodEnd')}</span>
                  <span className="font-semibold text-slate-800">{formatDate(subscription.end_date, dateLocale)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{t('settings.daysLeft')}</span>
                  <span className="font-extrabold text-primary">
                    {subscription.is_in_grace_period
                      ? t('common.graceDays', { count: subscription.grace_days_remaining ?? '—' })
                      : t('common.daysShort', { count: subscription.days_remaining ?? '—' })}
                  </span>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-400">{t('settings.noSubscription')}</p>
            )}
          </div>

          <Link
            to="/settings?tab=subscription"
            className="mt-4 flex items-center justify-between text-xs font-bold text-primary hover:text-primary-hover p-2 rounded-xl hover:bg-blue-50/60 transition-colors"
          >
            <span>{t('settings.manageSubscription')}</span>
            <ChevronRight className="w-4 h-4" />
          </Link>
        </section>

        {/* Card 2: School Snapshot */}
        <section className="bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl p-5 shadow-sm flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-primary flex items-center justify-center">
                <Building2 className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-900">{t('settings.schoolCardTitle')}</h2>
                <p className="text-[11px] text-slate-400">{t('settings.schoolCardSub')}</p>
              </div>
            </div>

            {loading ? (
              <p className="text-xs text-slate-400">{t('common.loading')}</p>
            ) : school ? (
              <div className="space-y-2 p-3.5 rounded-xl bg-slate-50/70 border border-slate-200/70 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-500">{t('common.name')}</span>
                  <span className="font-bold text-slate-900 truncate max-w-[160px]">{school.name || '—'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{t('settings.subdomain')}</span>
                  <span className="font-mono font-semibold text-slate-700">{school.subdomain || '—'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{t('settings.schoolYear')}</span>
                  <span className="font-bold text-slate-900">{school.current_year || '—'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">{t('settings.city')}</span>
                  <span className="font-semibold text-slate-700">{school.city || '—'}</span>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-400">{t('settings.schoolProfileUnavailable')}</p>
            )}
          </div>

          <Link
            to="/settings?tab=school"
            className="mt-4 flex items-center justify-between text-xs font-bold text-primary hover:text-primary-hover p-2 rounded-xl hover:bg-blue-50/60 transition-colors"
          >
            <span>{t('settings.editSchoolInfo')}</span>
            <ChevronRight className="w-4 h-4" />
          </Link>
        </section>

        {/* Card 3: Referral */}
        <section className="bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl p-5 shadow-sm flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-violet-500/10 text-violet-600 flex items-center justify-center">
                <Gift className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-900">{t('settings.referralTitle')}</h2>
                <p className="text-[11px] text-slate-400">{t('settings.referralSub')}</p>
              </div>
            </div>

            {school?.referral_code ? (
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-xl bg-violet-50/60 border border-violet-200/70">
                  <span className="font-mono font-extrabold text-sm text-violet-900 tracking-wider">
                    {school.referral_code}
                  </span>
                  <button
                    type="button"
                    onClick={copyReferral}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white border border-violet-200 text-violet-700 text-xs font-bold hover:bg-violet-50 transition-colors shadow-2xs"
                  >
                    {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                    <span>{copied ? t('common.copied') : t('common.copy')}</span>
                  </button>
                </div>

                {progress && (
                  <div className="space-y-1.5">
                    <div className="flex justify-between text-[11px] font-semibold text-slate-500">
                      <span>{t('settings.progression', 'Progression')}</span>
                      <span>{progress.percent ?? 0}%</span>
                    </div>
                    <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-violet-500 to-indigo-600 rounded-full transition-all duration-500"
                        style={{ width: `${Math.min(100, progress.percent ?? 0)}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-xs text-slate-400">{t('settings.referralCodeUnavailable')}</p>
            )}
          </div>

          <Link
            to="/settings?tab=subscription"
            className="mt-4 flex items-center justify-between text-xs font-bold text-primary hover:text-primary-hover p-2 rounded-xl hover:bg-blue-50/60 transition-colors"
          >
            <span>{t('settings.detailsRewards', 'Détails & récompenses')}</span>
            <ChevronRight className="w-4 h-4" />
          </Link>
        </section>

        {/* Card 4: Global Preferences (Language + Currency) */}
        <section className="bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl p-5 shadow-sm md:col-span-2 lg:col-span-3">
          <div className="flex items-center gap-2 mb-4">
            <Globe className="w-4 h-4 text-primary" />
            <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              {t('settings.regionalPreferences', 'Préférences Régionales & Affichage')}
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-slate-50/70 border border-slate-200/70 space-y-2">
              <div>
                <span className="block text-xs font-bold text-slate-800">{t('settings.languageTitle')}</span>
                <p className="text-[11px] text-slate-500">{t('settings.languageSubtitle')}</p>
              </div>
              <div className="pt-1">
                <LanguageSelector
                  compact
                  value={languageCode}
                  onChange={setLanguage}
                  label={t('common.language')}
                />
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-50/70 border border-slate-200/70 space-y-2">
              <div>
                <span className="block text-xs font-bold text-slate-800">{t('settings.currencyTitle')}</span>
                <p className="text-[11px] text-slate-500">{t('settings.currencySubtitle')}</p>
              </div>
              <div className="pt-1">
                <CurrencySelector
                  value={currencyCode}
                  onChange={setCurrency}
                  label={t('common.currency')}
                />
              </div>
            </div>
          </div>
        </section>

        {/* Card 5 (Admin): In-App Announcement Composer */}
        {isAdmin && (
          <section className="bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl p-6 shadow-sm md:col-span-2 lg:col-span-3 space-y-4">
            <div className="flex items-center gap-3 pb-3 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-amber-500/10 text-amber-600 flex items-center justify-center">
                <Bell className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-900">{t('settings.notifComposeTitle')}</h2>
                <p className="text-xs text-slate-500">{t('settings.notifComposeSub')}</p>
              </div>
            </div>

            <form onSubmit={handleComposeNotification} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    {t('settings.notifTitle')} *
                  </label>
                  <input
                    required
                    value={notifForm.title}
                    onChange={(e) => setNotifForm((f) => ({ ...f, title: e.target.value }))}
                    className="block w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                    placeholder={t('settings.notifTitlePlaceholder', 'Ex: Assemblée générale des enseignants vendredi')}
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    {t('settings.notifType')}
                  </label>
                  <Select
                    value={notifForm.type}
                    onChange={(e) => setNotifForm((f) => ({ ...f, type: e.target.value }))}
                    className="block w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary"
                  >
                    <option value="info">{t('settings.notifTypeInfo')}</option>
                    <option value="warning">{t('settings.notifTypeWarning')}</option>
                    <option value="danger">{t('settings.notifTypeDanger')}</option>
                  </Select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  {t('settings.notifMessage')} *
                </label>
                <textarea
                  required
                  rows={3}
                  value={notifForm.message}
                  onChange={(e) => setNotifForm((f) => ({ ...f, message: e.target.value }))}
                  className="block w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                  placeholder={t('settings.notifMsgPlaceholder', "Rédigez le texte de l'annonce affichée sur tous les portails de votre école...")}
                />
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                {notifMsg ? (
                  <p className="text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-3 py-1.5 rounded-lg animate-fadeIn">
                    {notifMsg}
                  </p>
                ) : <span />}

                <button
                  type="submit"
                  disabled={notifBusy}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary text-white font-bold text-xs sm:text-sm hover:bg-primary-hover shadow-xs shadow-primary/20 transition-all disabled:opacity-50 cursor-pointer"
                >
                  <Send className="w-4 h-4" />
                  <span>{notifBusy ? t('common.loading') : t('settings.notifComposeSend')}</span>
                </button>
              </div>
            </form>
          </section>
        )}

        {/* Card 6: Quick Navigation Shortcuts */}
        <section className="bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl p-6 shadow-sm md:col-span-2 lg:col-span-3 space-y-4">
          <div>
            <h2 className="text-sm font-bold text-slate-900 tracking-tight">{t('settings.shortcutsTitle')}</h2>
            <p className="text-xs text-slate-500 mt-0.5">{t('settings.shortcutsSub')}</p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {[
              { to: '/settings?tab=profile', label: t('settings.shortcutPassword'), icon: Lock, color: 'text-blue-600 bg-blue-50' },
              { to: '/settings?tab=school', label: t('settings.shortcutSchool'), icon: Building2, color: 'text-indigo-600 bg-indigo-50' },
              { to: '/settings?tab=users', label: t('settings.shortcutUsers'), icon: Users, color: 'text-amber-600 bg-amber-50' },
              { to: '/settings?tab=classes', label: t('settings.tabClasses'), icon: GraduationCap, color: 'text-emerald-600 bg-emerald-50' },
            ].map((shortcut) => {
              const Icon = shortcut.icon;
              return (
                <Link
                  key={shortcut.to}
                  to={shortcut.to}
                  className="group flex items-center justify-between p-3.5 rounded-xl border border-slate-200/80 bg-slate-50/50 hover:bg-white hover:border-primary/40 hover:shadow-xs transition-all"
                >
                  <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-lg ${shortcut.color} transition-transform group-hover:scale-105`}>
                      <Icon className="w-4 h-4" />
                    </div>
                    <span className="text-xs font-bold text-slate-800 group-hover:text-primary transition-colors">
                      {shortcut.label}
                    </span>
                  </div>
                  <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-primary group-hover:translate-x-0.5 transition-all" />
                </Link>
              );
            })}
          </div>

          <p className="text-[11px] text-slate-400">
            {t('settings.opsTip')}
          </p>
        </section>
      </div>
    </div>
  );
}

export default SettingsAdvanced;
