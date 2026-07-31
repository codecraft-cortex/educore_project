import React from 'react';
import { useTranslation } from 'react-i18next';
import { Ticket } from 'lucide-react';
import { SaPageHeader } from './saShared';

const SuperAdminTickets = () => {
  const { t } = useTranslation();

  return (
    <div className="space-y-6">
      <SaPageHeader title={t('nav.saTickets')} subtitle={t('superadmin.ticketsLede')} />
      <div className="glass-panel p-10 text-center">
        <Ticket className="w-10 h-10 text-slate-500 mx-auto mb-4" aria-hidden="true" />
        <p className="text-slate-300 font-medium mb-2">{t('superadmin.ticketsSoon')}</p>
        <p className="text-slate-500 text-sm max-w-md mx-auto">{t('superadmin.ticketsHint')}</p>
      </div>
    </div>
  );
};

export default SuperAdminTickets;
