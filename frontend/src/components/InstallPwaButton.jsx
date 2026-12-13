import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Download } from 'lucide-react';

/**
 * Bouton « Installer comme app » (PWA).
 * Le navigateur n'agit que si l'app est installable : on capte
 * beforeinstallprompt pour proposer l'installation avec un CTA visible,
 * plutôt que de dépendre uniquement de la petite flèche native.
 */
export const InstallPwaButton = () => {
  const { t } = useTranslation();
  const [promptEvent, setPromptEvent] = useState(null);
  const [installed, setInstalled] = useState(() => (
    window.matchMedia?.('(display-mode: standalone)').matches
    || window.navigator.standalone === true
  ));

  useEffect(() => {
    if (installed) return undefined;
    const onPrompt = (e) => {
      e.preventDefault();
      setPromptEvent(e);
    };
    const onInstalled = () => {
      setInstalled(true);
      setPromptEvent(null);
    };
    window.addEventListener('beforeinstallprompt', onPrompt);
    window.addEventListener('appinstalled', onInstalled);
    return () => {
      window.removeEventListener('beforeinstallprompt', onPrompt);
      window.removeEventListener('appinstalled', onInstalled);
    };
  }, [installed]);

  if (installed || !promptEvent) return null;

  return (
    <button
      type="button"
      className="ml-install"
      title={t('nav.installApp')}
      aria-label={t('nav.installApp')}
      onClick={async () => {
        promptEvent.prompt();
        setPromptEvent(null);
        await promptEvent.userChoice?.catch?.(() => null);
      }}
    >
      <Download size={15} aria-hidden="true" />
      <span className="ml-install-label">{t('nav.installApp')}</span>
    </button>
  );
};

export default InstallPwaButton;
