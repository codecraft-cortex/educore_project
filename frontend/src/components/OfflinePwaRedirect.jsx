import { useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { isOffline, isPwaInstalled } from '../utils/pwa';

/** Routes marketing / publiques hors login école — redirigées hors-ligne en PWA. */
const REDIRECT_FROM = new Set([
  '/',
  '/demo',
  '/references',
  '/register',
  '/login/platform',
  '/superadmin/login',
]);

/**
 * PWA installée + hors-ligne → login école (/login).
 * L'app shell reste utilisable ; le login API lui nécessite le réseau.
 */
export default function OfflinePwaRedirect() {
  const navigate = useNavigate();
  const { pathname } = useLocation();

  useEffect(() => {
    const maybeRedirect = () => {
      if (!isPwaInstalled() || !isOffline()) return;
      if (!REDIRECT_FROM.has(pathname)) return;
      navigate('/login', { replace: true });
    };

    maybeRedirect();
    window.addEventListener('offline', maybeRedirect);
    return () => window.removeEventListener('offline', maybeRedirect);
  }, [navigate, pathname]);

  return null;
}
