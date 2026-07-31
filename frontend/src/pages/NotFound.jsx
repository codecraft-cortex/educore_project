import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Home } from 'lucide-react';

const NotFound = () => {
  const { t } = useTranslation();

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center items-center px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8 text-center">
        <div>
          <h1 className="text-9xl font-extrabold text-primary opacity-20">404</h1>
          <h2 className="mt-6 text-3xl font-bold text-gray-900 tracking-tight sm:text-4xl">
            {t('notFound.title')}
          </h2>
          <p className="mt-4 text-lg text-gray-500">{t('notFound.message')}</p>
        </div>
        <div className="mt-8">
          <Link
            to="/"
            className="inline-flex items-center justify-center px-5 py-3 border border-transparent text-base font-medium rounded-lg text-white bg-primary hover:bg-primary-hover shadow-md transition-colors"
          >
            <Home className="w-5 h-5 mr-2" />
            {t('common.backToHome')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export default NotFound;
