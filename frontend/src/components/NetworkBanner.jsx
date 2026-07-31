import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { WifiOff, Wifi, RefreshCw, AlertTriangle } from 'lucide-react';
import { flushSyncQueue, getPendingActions } from '../services/db';

const NetworkBanner = () => {
  const { t } = useTranslation();
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [isSyncing, setIsSyncing] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);
  const [lastResult, setLastResult] = useState(null);
  const syncingRef = useRef(false);

  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      void checkPendingSync();
    };
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    void checkPendingSync();

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const checkPendingSync = async () => {
    try {
      const actions = await getPendingActions();
      setPendingCount(actions.length);
      if (navigator.onLine && actions.length > 0) {
        await syncData();
      }
    } catch (e) {
      console.error('IndexedDB read error:', e);
    }
  };

  const syncData = async () => {
    if (syncingRef.current || !navigator.onLine) return;
    syncingRef.current = true;
    setIsSyncing(true);
    setLastResult(null);
    try {
      const result = await flushSyncQueue();
      setPendingCount(result.remaining);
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

  if (isOnline && pendingCount === 0 && !isSyncing && !lastResult) return null;

  return (
    <div
      className={`w-full p-2 text-sm font-medium flex items-center justify-center transition-colors duration-300 z-50 ${
        !isOnline
          ? 'bg-amber-500 text-white'
          : isSyncing
            ? 'bg-blue-500 text-white'
            : lastResult === 'partial'
              ? 'bg-amber-600 text-white'
              : 'bg-green-500 text-white'
      }`}
    >
      {!isOnline ? (
        <>
          <WifiOff className="w-4 h-4 mr-2" />
          {t('network.offlineQueue')}
        </>
      ) : isSyncing ? (
        <>
          <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
          {t('network.syncingPending', { count: pendingCount })}
        </>
      ) : lastResult === 'partial' ? (
        <>
          <AlertTriangle className="w-4 h-4 mr-2" />
          {t('network.partialSync', { count: pendingCount })}
          <button type="button" className="ml-3 underline" onClick={() => void syncData()}>
            {t('common.retry')}
          </button>
        </>
      ) : pendingCount > 0 ? (
        <>
          <Wifi className="w-4 h-4 mr-2" />
          {t('network.pendingActions', { count: pendingCount })}
          <button type="button" className="ml-3 underline" onClick={() => void syncData()}>
            {t('common.sync')}
          </button>
        </>
      ) : lastResult === 'ok' ? (
        <>
          <Wifi className="w-4 h-4 mr-2" />
          {t('network.syncComplete')}
        </>
      ) : null}
    </div>
  );
};

export default NetworkBanner;
