import React from 'react';
import { useTranslation } from 'react-i18next';
import CodeCraftCredit from './CodeCraftCredit';
import './AppShellFooter.css';

const APP_VERSION = '1.0.0';

/**
 * Sticky shell footer for school + super-admin layouts.
 * Sits at the bottom of the main column (not mid-page).
 */
export default function AppShellFooter({ className = '' }) {
  const { t } = useTranslation();
  const year = new Date().getFullYear();

  return (
    <footer className={`app-shell-footer ${className}`.trim()}>
      <div className="app-shell-footer-meta">
        <span>{t('common.copyright', { year })}</span>
        <span className="app-shell-footer-sep" aria-hidden="true">
          ·
        </span>
        <span>{t('common.version', { version: APP_VERSION })}</span>
      </div>
      <CodeCraftCredit className="ccc-credit--shell" />
    </footer>
  );
}
