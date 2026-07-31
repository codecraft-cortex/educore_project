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
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import CurrencySelector from '../../components/CurrencySelector';
import LanguageSelector from '../../components/LanguageSelector';
import { useCurrencyPreference } from '../../hooks/useCurrencyPreference';
import { useLanguagePreference } from '../../hooks/useLanguagePreference';
import {
  fetchSchoolProfile,
  fetchSubscription,
} from '../../services/dashboardService';
import { flushSyncQueue, getPendingActions } from '../../services/db';
import { dateLocaleFromI18n, formatDate } from '../../utils/format';
import './SettingsAdvanced.css';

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
  if (!sub) return { label: t('settings.subStatusUnknown'), tone: 'muted' };
  if (sub.is_expired) return { label: t('settings.subStatusExpired'), tone: 'danger' };
  if (sub.is_in_grace_period) return { label: t('settings.subStatusGrace'), tone: 'warn' };
  if (sub.is_currently_active || sub.is_active) return { label: t('settings.subStatusActive'), tone: 'ok' };
  return { label: t('settings.subStatusInactive'), tone: 'muted' };
}

function SettingsAdvanced() {
  const { t, i18n } = useTranslation();
  const { currencyCode, setCurrency } = useCurrencyPreference();
  const { languageCode, setLanguage } = useLanguagePreference();
  const dateLocale = dateLocaleFromI18n(i18n.language);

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
    setLoading(true);
    setLoadError('');
    Promise.all([fetchSchoolProfile(), fetchSubscription()])
      .then(([profile, subPayload]) => {
        if (cancelled) return;
        setSchool(profile || null);
        setSubscription(subPayload?.subscription || subPayload || null);
      })
      .catch(() => {
        if (!cancelled) setLoadError(t('errors.loadSchoolData'));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleSync = async () => {
    if (!navigator.onLine || isSyncing) return;
    setIsSyncing(true);
    setSyncMessage('');
    try {
      const result = await flushSyncQueue();
      setPendingCount(result.remaining);
      const now = new Date().toISOString();
      if (result.synced > 0 && result.failed === 0) {
        writeLastSync(now);
        setLastSyncAt(now);
      }
      if (result.failed > 0) {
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

  return (
    <div className="sa-root">
      <header className="sa-topbar">
        <div>
          <nav className="sa-breadcrumb" aria-label="Breadcrumb">
            <Link to="/dashboard">{t('settings.breadcrumbHome')}</Link>
            <span className="sep">›</span>
            <Link to="/settings">{t('settings.breadcrumbSettings')}</Link>
            <span className="sep">›</span>
            <span className="current">{t('settings.breadcrumbAdvanced')}</span>
          </nav>
          <h1 className="sa-page-title">
            <span className="sa-page-icon" aria-hidden="true">
              <Settings2 size={22} color="#FFFFFF" />
            </span>
            {t('settings.advancedTitle')}
          </h1>
          <p className="sa-page-lede">
            {t('settings.advancedLede')}
          </p>
        </div>
      </header>

      {loadError ? (
        <div className="sa-banner sa-banner--warn" role="alert">
          <AlertCircle size={18} />
          <span>{loadError}</span>
        </div>
      ) : null}

      <div className="sa-grid">
        {/* Offline sync */}
        <section className="sa-card sa-card--hero">
          <div className="sa-card-header">
            <div
              className={`sa-card-icon ${isOnline ? 'sa-card-icon--green' : 'sa-card-icon--amber'}`}
            >
              {isOnline ? <Wifi size={22} /> : <WifiOff size={22} />}
            </div>
            <div className="sa-card-title-wrap">
              <h2 className="sa-card-title">{t('settings.offlineSyncTitle')}</h2>
              <p className="sa-card-subtitle">
                {t('settings.offlineSyncSub')}
              </p>
            </div>
            <span
              className={`sa-badge ${isOnline ? 'sa-badge--ok' : 'sa-badge--warn'}`}
            >
              {isOnline ? t('common.online') : t('common.offline')}
            </span>
          </div>

          <div className="sa-stat-row">
            <div className="sa-stat">
              <span className="sa-stat-label">{t('settings.queueLabel')}</span>
              <span className="sa-stat-value">
                {t('settings.pendingCount', { count: pendingCount })}
              </span>
            </div>
            <div className="sa-stat">
              <span className="sa-stat-label">{t('settings.lastSync')}</span>
              <span className="sa-stat-value">
                {lastSyncAt ? formatSyncWhen(lastSyncAt, dateLocale) : '—'}
              </span>
            </div>
          </div>

          {pendingCount > 0 ? (
            <div className="sa-banner sa-banner--info">
              <CloudOff size={16} />
              <span>
                {t('common.pendingChanges', { count: pendingCount })}
              </span>
            </div>
          ) : null}

          <div className="sa-card-actions">
            <button
              type="button"
              className="sa-btn sa-btn-primary"
              onClick={handleSync}
              disabled={!isOnline || isSyncing}
            >
              <RefreshCw
                size={18}
                className={isSyncing ? 'sa-spin' : undefined}
              />
              {isSyncing ? t('common.syncing') : t('settings.syncNow')}
            </button>
          </div>
          {syncMessage ? (
            <p className="sa-hint" role="status">
              {syncMessage}
            </p>
          ) : null}
        </section>

        {/* Subscription */}
        <section className="sa-card">
          <div className="sa-card-header">
            <div className="sa-card-icon sa-card-icon--amber">
              <Crown size={22} />
            </div>
            <div className="sa-card-title-wrap">
              <h2 className="sa-card-title">{t('settings.subscriptionCardTitle')}</h2>
              <p className="sa-card-subtitle">{t('settings.subscriptionCardSub')}</p>
            </div>
            <span className={`sa-badge sa-badge--${subTone.tone}`}>
              {loading ? '…' : subTone.label}
            </span>
          </div>

          {loading ? (
            <p className="sa-hint">{t('common.loading')}</p>
          ) : subscription ? (
            <dl className="sa-kv">
              <div>
                <dt>{t('common.plan')}</dt>
                <dd>{subscription.plan_display || subscription.plan || '—'}</dd>
              </div>
              <div>
                <dt>{t('settings.periodEnd')}</dt>
                <dd>{formatDate(subscription.end_date, dateLocale)}</dd>
              </div>
              <div>
                <dt>{t('settings.daysLeft')}</dt>
                <dd>
                  {subscription.is_in_grace_period
                    ? t('common.graceDays', { count: subscription.grace_days_remaining ?? '—' })
                    : t('common.daysShort', { count: subscription.days_remaining ?? '—' })}
                </dd>
              </div>
              {subscription.loyalty_active ? (
                <div>
                  <dt>{t('settings.loyalty')}</dt>
                  <dd>{t('settings.loyaltyActive')}</dd>
                </div>
              ) : null}
            </dl>
          ) : (
            <p className="sa-hint">{t('settings.noSubscription')}</p>
          )}

          <Link to="/settings?tab=subscription" className="sa-link-row">
            <span>{t('settings.manageSubscription')}</span>
            <ChevronRight size={18} />
          </Link>
        </section>

        {/* School snapshot */}
        <section className="sa-card">
          <div className="sa-card-header">
            <div className="sa-card-icon sa-card-icon--blue">
              <Building2 size={22} />
            </div>
            <div className="sa-card-title-wrap">
              <h2 className="sa-card-title">{t('settings.schoolCardTitle')}</h2>
              <p className="sa-card-subtitle">{t('settings.schoolCardSub')}</p>
            </div>
          </div>

          {loading ? (
            <p className="sa-hint">{t('common.loading')}</p>
          ) : school ? (
            <dl className="sa-kv">
              <div>
                <dt>{t('common.name')}</dt>
                <dd>{school.name || '—'}</dd>
              </div>
              <div>
                <dt>{t('settings.subdomain')}</dt>
                <dd>{school.subdomain || '—'}</dd>
              </div>
              <div>
                <dt>{t('settings.schoolYear')}</dt>
                <dd>{school.current_year || '—'}</dd>
              </div>
              <div>
                <dt>{t('settings.city')}</dt>
                <dd>{school.city || '—'}</dd>
              </div>
              {school.is_early_adopter ? (
                <div>
                  <dt>{t('settings.earlyAdopter')}</dt>
                  <dd>{t('common.yes')}</dd>
                </div>
              ) : null}
              {school.eligible_for_promo_annual ? (
                <div>
                  <dt>{t('settings.annualPromoEligible')}</dt>
                  <dd>{t('settings.eligible')}</dd>
                </div>
              ) : null}
            </dl>
          ) : (
            <p className="sa-hint">{t('settings.schoolProfileUnavailable')}</p>
          )}

          <Link to="/settings?tab=school" className="sa-link-row">
            <span>{t('settings.editSchoolInfo')}</span>
            <ChevronRight size={18} />
          </Link>
        </section>

        {/* Referral */}
        <section className="sa-card">
          <div className="sa-card-header">
            <div className="sa-card-icon sa-card-icon--violet">
              <Gift size={22} />
            </div>
            <div className="sa-card-title-wrap">
              <h2 className="sa-card-title">{t('settings.referralTitle')}</h2>
              <p className="sa-card-subtitle">
                {t('settings.referralSub')}
              </p>
            </div>
          </div>

          {school?.referral_code ? (
            <>
              <div className="sa-referral-code">
                <code>{school.referral_code}</code>
                <button
                  type="button"
                  className="sa-btn sa-btn-ghost"
                  onClick={copyReferral}
                >
                  {copied ? <Check size={16} /> : <Copy size={16} />}
                  {copied ? t('common.copied') : t('common.copy')}
                </button>
              </div>
              {progress ? (
                <div className="sa-progress-block">
                  <div className="sa-progress-meta">
                    <span>
                      {t('common.referralsProgress', {
                        count: progress.count ?? school.referral_count ?? 0,
                        target: progress.target ?? 3,
                      })}
                    </span>
                    <span>{progress.percent ?? 0}%</span>
                  </div>
                  <div className="sa-progress-bar" aria-hidden="true">
                    <span
                      style={{
                        width: `${Math.min(100, progress.percent ?? 0)}%`,
                      }}
                    />
                  </div>
                  {progress.unlocked || school.has_referral_bonus ? (
                    <p className="sa-hint sa-hint--ok">{t('settings.referralBonusUnlocked')}</p>
                  ) : (
                    <p className="sa-hint">
                      {t('common.referralsRemaining', {
                        count: progress.remaining ?? Math.max(0, 3 - (progress.count || 0)),
                      })}
                    </p>
                  )}
                </div>
              ) : null}
            </>
          ) : (
            <p className="sa-hint">{t('settings.referralCodeUnavailable')}</p>
          )}
        </section>

        {/* Interface language — FR/EN only; local languages paused */}
        <section className="sa-card">
          <div className="sa-card-header">
            <div className="sa-card-title-wrap">
              <h2 className="sa-card-title">{t('settings.languageTitle')}</h2>
              <p className="sa-card-subtitle">{t('settings.languageSubtitle')}</p>
            </div>
          </div>
          <LanguageSelector
            value={languageCode}
            onChange={setLanguage}
            label={t('common.language')}
          />
        </section>

        {/* Display currency */}
        <section className="sa-card">
          <div className="sa-card-header">
            <div className="sa-card-title-wrap">
              <h2 className="sa-card-title">{t('settings.currencyTitle')}</h2>
              <p className="sa-card-subtitle">{t('settings.currencySubtitle')}</p>
            </div>
          </div>
          <CurrencySelector
            value={currencyCode}
            onChange={setCurrency}
            label={t('common.currency')}
          />
        </section>

        {/* Shortcuts */}
        <section className="sa-card sa-card--span">
          <div className="sa-card-header">
            <div className="sa-card-title-wrap">
              <h2 className="sa-card-title">{t('settings.shortcutsTitle')}</h2>
              <p className="sa-card-subtitle">
                {t('settings.shortcutsSub')}
              </p>
            </div>
          </div>
          <div className="sa-shortcuts">
            <Link to="/settings?tab=profile" className="sa-shortcut">
              <Lock size={18} />
              <span>{t('settings.shortcutPassword')}</span>
              <ChevronRight size={16} />
            </Link>
            <Link to="/settings?tab=school" className="sa-shortcut">
              <Building2 size={18} />
              <span>{t('settings.shortcutSchool')}</span>
              <ChevronRight size={16} />
            </Link>
            <Link to="/settings?tab=users" className="sa-shortcut">
              <Users size={18} />
              <span>{t('settings.shortcutUsers')}</span>
              <ChevronRight size={16} />
            </Link>
            <Link to="/settings?tab=profile" className="sa-shortcut">
              <User size={18} />
              <span>{t('settings.shortcutProfile')}</span>
              <ChevronRight size={16} />
            </Link>
          </div>
          <p className="sa-coming-soon">
            {t('settings.comingSoon')}
          </p>
        </section>
      </div>
    </div>
  );
}

export default SettingsAdvanced;
