import React, { useState, useEffect } from 'react';
import { WifiOff, Wifi, RefreshCw } from 'lucide-react';
import { getPendingActions } from '../services/db';

const NetworkBanner = () => {
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [isSyncing, setIsSyncing] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);

  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      checkPendingSync();
    };
    
    const handleOffline = () => {
      setIsOnline(false);
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    // Initial check for pending items if offline
    checkPendingSync();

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
        syncData();
      }
    } catch (e) {
      console.error('Erreur lecture IndexedDB:', e);
    }
  };

  const syncData = async () => {
    setIsSyncing(true);
    // Simuler une synchronisation
    setTimeout(() => {
      setIsSyncing(false);
      setPendingCount(0); // Supposons que la synchro a marché (en prod on viderait la table)
    }, 2000);
  };

  if (isOnline && pendingCount === 0 && !isSyncing) return null;

  return (
    <div className={`w-full p-2 text-sm font-medium flex items-center justify-center transition-colors duration-300 z-50 ${
      !isOnline ? 'bg-amber-500 text-white' : 
      isSyncing ? 'bg-blue-500 text-white' : 
      'bg-green-500 text-white'
    }`}>
      {!isOnline ? (
        <>
          <WifiOff className="w-4 h-4 mr-2" />
          Mode hors-ligne. Vos modifications sont sauvegardées localement.
        </>
      ) : isSyncing ? (
        <>
          <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
          Synchronisation avec le serveur... ({pendingCount} actions)
        </>
      ) : pendingCount > 0 ? (
        <>
          <Wifi className="w-4 h-4 mr-2" />
          Connecté. Synchronisation terminée !
        </>
      ) : null}
    </div>
  );
};

export default NetworkBanner;
