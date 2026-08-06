import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Unauthorized = () => {
  const { t } = useTranslation();
  const { user } = useAuth();

  const isPlatformAdmin = user?.role === 'super_admin';
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 px-4 text-center">
      <ShieldAlert className="w-12 h-12 text-amber-500 mb-4" aria-hidden="true" />
      <h1 className="text-2xl font-semibold text-slate-900 mb-2">{t('unauthorized.title')}</h1>
      <p className="text-slate-600 mb-6 max-w-md">{t('unauthorized.message')}</p>
      <div className="flex flex-wrap items-center justify-center gap-3">
        {isPlatformAdmin ? (
          <Link
            to="/superadmin"
            className="inline-flex items-center rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            {t('unauthorized.goSuperadmin', { defaultValue: 'Console superadmin' })}
          </Link>
        ) : null}
        <Link
          to="/dashboard"
          className="inline-flex items-center rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
        >
          {t('common.backToDashboard')}
        </Link>
        <Link
          to="/"
          className="inline-flex items-center rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          {t('common.backToHome')}
        </Link>
      </div>
    </div>
  );
};

export default Unauthorized;
