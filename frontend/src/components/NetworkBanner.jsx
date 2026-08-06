import React, { useState, useEffect, useRef } from 'react';
import { useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { WifiOff, Wifi, RefreshCw, AlertTriangle, ShieldAlert } from 'lucide-react';
import { getPendingActions } from '../services/db';
import {
  OFFLINE_SYNC_DONE_EVENT,
  SUBSCRIPTION_STATUS_EVENT,
  runReconnectSync,
} from '../services/offlineSync';
import { getAccessToken } from '../services/authStorage';

/** Pages marketing / auth — pas de bandeau licence école */
const PUBLIC_PATHS = new Set([
  '/',
  '/demo',
  '/references',
  '/login',
  '/login/platform',
  '/superadmin/login',
  '/forgot-password',
  '/register',
  '/payment/callback',
  '/unauthorized',
]);

function isPublicPath(pathname) {
  if (PUBLIC_PATHS.has(pathname)) return true;
  if (pathname.startsWith('/verify')) return true;
  return false;
}

const NetworkBanner = () => {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const publicPage = isPublicPath(pathname);
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [isSyncing, setIsSyncing] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);
  const [lastResult, setLastResult] = useState(null);
  const [license, setLicense] = useState(null);
  const syncingRef = useRef(false);

  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      if (!isPublicPath(window.location.pathname) && getAccessToken()) {
        void checkPendingSync();
      }
    };
    const handleOffline = () => setIsOnline(false);

    const onLicense = (e) => {
      if (isPublicPath(window.location.pathname)) return;
      setLicense(e.detail || null);
    };
    const onSyncDone = (e) => {
      const detail = e.detail;
      if (!detail) return;
      setPendingCount(detail.remaining ?? 0);
      setLastResult(detail.failed > 0 ? 'partial' : 'ok');
      if (detail.remaining === 0 && detail.failed === 0) {
        setTimeout(() => setLastResult(null), 2500);
      }
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    window.addEventListener(SUBSCRIPTION_STATUS_EVENT, onLicense);
    window.addEventListener(OFFLINE_SYNC_DONE_EVENT, onSyncDone);

    // Ne pas sonder l’abonnement école sur landing / auth
    if (!publicPage && getAccessToken()) {
      void checkPendingSync();
    } else {
      setLicense(null);
    }

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
      window.removeEventListener(SUBSCRIPTION_STATUS_EVENT, onLicense);
      window.removeEventListener(OFFLINE_SYNC_DONE_EVENT, onSyncDone);
    };
  }, [publicPage]);

  const checkPendingSync = async () => {
    try {
      const actions = await getPendingActions();
      setPendingCount(actions.length);
      if (navigator.onLine) {
        await syncData();
      }
    } catch (e) {
      console.error('IndexedDB read error:', e);
    }
  };

  const syncData = async () => {
    if (syncingRef.current || !navigator.onLine) return;
    if (isPublicPath(window.location.pathname)) return;
    syncingRef.current = true;
    setIsSyncing(true);
    setLastResult(null);
    try {
      const result = await runReconnectSync({ hydrate: true });
      setPendingCount(result.remaining);
      setLicense(result.license);
      setLastResult(result.failed > 0 ? 'partial' : 'ok');
      if (result.remaining === 0 && result.failed === 0) {
        setTimeout(() => setLastResult(null), 2500);
      }
    } catch (e) {
      console.error('Sync failed:', e);
      setLastResult('partial');
      const actions = await getPendingActions();
      setPendingCount(actions.length);
    } finally {
      setIsSyncing(false);
      syncingRef.current = false;
    }
  };

  const licenseBlocked = Boolean(
    !publicPage
    && license
    && (license.is_expired || (!license.ok && license.error))
    && !license.is_in_grace
    && !license.is_active,
  );

  if (publicPage) {
    return null;
  }

  if (
    isOnline
    && pendingCount === 0
    && !isSyncing
    && !lastResult
    && !licenseBlocked
  ) {
    return null;
  }

  return (
    <div
      className={`w-full p-2 text-sm font-medium flex items-center justify-center transition-colors duration-300 z-50 ${
        licenseBlocked
          ? 'bg-red-700 text-white'
          : !isOnline
            ? 'bg-amber-500 text-white'
            : isSyncing
              ? 'bg-blue-500 text-white'
              : lastResult === 'partial'
                ? 'bg-amber-600 text-white'
                : 'bg-green-500 text-white'
      }`}
    >
      {licenseBlocked ? (
        <>
          <ShieldAlert className="w-4 h-4 mr-2 shrink-0" />
          {t('network.subscriptionBlocked')}
        </>
      ) : !isOnline ? (
        <>
          <WifiOff className="w-4 h-4 mr-2 shrink-0" />
          {pendingCount > 0
            ? t('network.offlineQueueCount', { count: pendingCount })
            : t('network.offlineQueue')}
        </>
      ) : isSyncing ? (
        <>
          <RefreshCw className="w-4 h-4 mr-2 shrink-0 animate-spin" />
          {t('network.syncingPending', { count: pendingCount })}
        </>
      ) : lastResult === 'partial' ? (
        <>
          <AlertTriangle className="w-4 h-4 mr-2 shrink-0" />
          {t('network.partialSync', { count: pendingCount })}
          <button type="button" className="ml-3 underline" onClick={() => void syncData()}>
            {t('common.retry')}
          </button>
        </>
      ) : pendingCount > 0 ? (
        <>
          <Wifi className="w-4 h-4 mr-2 shrink-0" />
          {t('network.pendingActions', { count: pendingCount })}
          <button type="button" className="ml-3 underline" onClick={() => void syncData()}>
            {t('common.sync')}
          </button>
        </>
      ) : lastResult === 'ok' ? (
        <>
          <Wifi className="w-4 h-4 mr-2 shrink-0" />
          {t('network.syncComplete')}
        </>
      ) : null}
    </div>
  );
};

export default NetworkBanner;
