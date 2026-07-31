import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Shield, Server, Database, Key, CheckCircle, XCircle, Search, Power } from 'lucide-react';

const mockSchools = [
  { id: 1, name: 'Lycée Classique', tenant: 'lycee-classique', status: 'active', expiry: '2025-10-15', plan: 'Pro' },
  { id: 2, name: 'Collège Bilingue', tenant: 'college-bilingue', status: 'inactive', expiry: '2023-05-10', plan: 'Standard' },
  { id: 3, name: 'Institut Jean Paul', tenant: 'institut-jp', status: 'active', expiry: '2024-01-20', plan: 'Premium' },
];

const SuperAdminDashboard = () => {
  const { t } = useTranslation();
  const [searchTerm, setSearchTerm] = useState('');

  const getStatusBadge = (status) => {
    return status === 'active'
      ? (
        <span className="px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800 flex items-center w-max">
          <CheckCircle className="w-3 h-3 mr-1" /> {t('common.active')}
        </span>
      )
      : (
        <span className="px-2 py-1 text-xs font-semibold rounded-full bg-red-100 text-red-800 flex items-center w-max">
          <XCircle className="w-3 h-3 mr-1" /> {t('common.inactive')}
        </span>
      );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gray-900 rounded-2xl p-8 text-white relative overflow-hidden">
        <div className="absolute top-0 right-0 -mt-10 -mr-10 w-40 h-40 bg-primary/30 rounded-full blur-3xl"></div>
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between">
          <div className="flex items-center mb-4 md:mb-0">
            <div className="w-14 h-14 bg-white/10 rounded-xl flex items-center justify-center mr-4 backdrop-blur-sm border border-white/20">
              <Shield className="w-8 h-8 text-white" />
            </div>
            <div>
              <h1 className="text-3xl font-bold">{t('superadmin.title')}</h1>
              <p className="text-gray-300 mt-1">{t('superadmin.lede')}</p>
            </div>
          </div>
          <button className="bg-red-500 hover:bg-red-600 text-white px-5 py-2.5 rounded-lg font-medium transition-colors shadow-lg flex items-center">
            <Power className="w-5 h-5 mr-2" />
            {t('superadmin.globalMaintenance')}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* System Status */}
        <div className="space-y-6">
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
            <h3 className="font-bold text-gray-900 mb-4 flex items-center">
              <Server className="w-5 h-5 mr-2 text-primary" />
              {t('superadmin.systemStatus')}
            </h3>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-gray-600">{t('superadmin.cpuLoad')}</span>
                  <span className="font-medium text-gray-900">24%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-green-500 h-2 rounded-full" style={{ width: '24%' }}></div>
                </div>
              </div>
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-gray-600">{t('superadmin.ramUsage')}</span>
                  <span className="font-medium text-gray-900">68%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-yellow-500 h-2 rounded-full" style={{ width: '68%' }}></div>
                </div>
              </div>
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-gray-600">{t('superadmin.diskStorage')}</span>
                  <span className="font-medium text-gray-900">45%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-primary h-2 rounded-full" style={{ width: '45%' }}></div>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
            <h3 className="font-bold text-gray-900 mb-4 flex items-center">
              <Database className="w-5 h-5 mr-2 text-secondary" />
              {t('superadmin.backups')}
            </h3>
            <p className="text-sm text-gray-500 mb-4">{t('superadmin.lastBackup')}</p>
            <button className="w-full bg-secondary/10 text-secondary hover:bg-secondary/20 font-bold py-2.5 rounded-lg transition-colors border border-secondary/20">
              {t('superadmin.forceBackup')}
            </button>
          </div>
        </div>

        {/* Schools List */}
        <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="p-4 border-b border-gray-200 flex flex-col sm:flex-row justify-between items-center bg-gray-50 gap-4">
            <h2 className="text-lg font-bold text-gray-900">{t('superadmin.schoolsTitle')}</h2>
            <div className="relative w-full sm:w-64">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Search className="h-4 w-4 text-gray-400" />
              </div>
              <input
                type="text"
                className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                placeholder={t('superadmin.searchSchool')}
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-white">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('superadmin.colSchool')}</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('settings.subdomain')}</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('superadmin.colPlan')}</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('superadmin.colStatus')}</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('superadmin.colExpiry')}</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-100">
                {mockSchools.map((school) => (
                  <tr key={school.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap font-bold text-gray-900">{school.name}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{school.tenant}.educore.cm</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-primary">{school.plan}</td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getStatusBadge(school.status)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{school.expiry}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-right">
                      <button className="text-sm bg-white border border-gray-300 text-gray-700 px-3 py-1.5 rounded hover:bg-gray-50 shadow-sm font-medium flex items-center ml-auto">
                        <Key className="w-4 h-4 mr-1" /> {t('settings.manageSubscription')}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminDashboard;
