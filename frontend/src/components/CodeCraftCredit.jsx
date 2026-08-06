import React from 'react';
import { useTranslation } from 'react-i18next';
import './CodeCraftCredit.css';

/**
 * Shared “Conçu par CodeCraft Cortex” signature for landing + app shells.
 */
export default function CodeCraftCredit({ className = '' }) {
  const { t } = useTranslation();

  return (
    <p className={`ccc-credit ${className}`.trim()}>
      {t('common.designedBy')}{' '}
      <span className="ccc-credit-brand">CodeCraft Cortex</span>
    </p>
  );
}
