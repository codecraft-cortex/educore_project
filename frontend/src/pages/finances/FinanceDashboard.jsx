import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  CreditCard, 
  TrendingUp, 
  TrendingDown, 
  Search, 
  Filter, 
  Download, 
  Plus, 
  FileText, 
  XCircle 
} from 'lucide-react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts';

const mockTransactions = [
  { id: 1, ref: 'TRX-2023-001', date: '26 Juil 2023', student: 'Jean Dupont', amount: '50 000 FCFA', type: 'Inscription', method: 'Espèces', status: 'Validé' },
  { id: 2, ref: 'TRX-2023-002', date: '25 Juil 2023', student: 'Marie Curie', amount: '25 000 FCFA', type: 'Scolarité (T1)', method: 'Mobile Money', status: 'Validé' },
  { id: 3, ref: 'TRX-2023-003', date: '24 Juil 2023', student: 'Albert Einstein', amount: '15 000 FCFA', type: 'Tenue Scolaire', method: 'Espèces', status: 'Annulé' },
  { id: 4, ref: 'TRX-2023-004', date: '23 Juil 2023', student: 'Isaac Newton', amount: '25 000 FCFA', type: 'Scolarité (T1)', method: 'Virement', status: 'Validé' },
];

const revenueData = [
  { name: 'Lun', amount: 120000 },
  { name: 'Mar', amount: 80000 },
  { name: 'Mer', amount: 150000 },
  { name: 'Jeu', amount: 90000 },
  { name: 'Ven', amount: 210000 },
  { name: 'Sam', amount: 45000 },
  { name: 'Dim', amount: 0 },
];

const FinanceDashboard = () => {
  const [searchTerm, setSearchTerm] = useState('');
  
  const getStatusBadge = (status) => {
    if (status === 'Validé') return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800">Validé</span>;
    if (status === 'Annulé') return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-red-100 text-red-800">Annulé</span>;
    return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-gray-100 text-gray-800">{status}</span>;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Finances & Reçus</h1>
          <p className="text-gray-500 text-sm mt-1">Gérez les encaissements, suivez les transactions et générez les reçus.</p>
        </div>
        <div className="flex space-x-3">
          <Link to="/finances/types" className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center">
            Types de frais
          </Link>
          <Link to="/finances/new" className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center">
            <Plus className="w-4 h-4 mr-2" />
            Nouveau Paiement
          </Link>
        </div>
      </div>

      {/* KPI & Chart Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 space-y-6">
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-500">Recettes du mois</p>
                <h3 className="text-3xl font-bold text-gray-900 mt-2">1.8M <span className="text-lg text-gray-500">FCFA</span></h3>
              </div>
              <div className="w-12 h-12 bg-green-50 rounded-full flex items-center justify-center text-green-500">
                <CreditCard className="w-6 h-6" />
              </div>
            </div>
            <div className="mt-4 flex items-center text-sm">
              <span className="text-green-500 font-medium flex items-center">
                <TrendingUp className="w-4 h-4 mr-1" />
                +15%
              </span>
              <span className="text-gray-400 ml-2">vs mois précédent</span>
            </div>
          </div>
          
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-500">Impayés estimés</p>
                <h3 className="text-3xl font-bold text-gray-900 mt-2">450K <span className="text-lg text-gray-500">FCFA</span></h3>
              </div>
              <div className="w-12 h-12 bg-red-50 rounded-full flex items-center justify-center text-red-500">
                <TrendingDown className="w-6 h-6" />
              </div>
            </div>
            <div className="mt-4 flex items-center text-sm">
              <span className="text-red-500 font-medium flex items-center">
                <TrendingUp className="w-4 h-4 mr-1" />
                +2%
              </span>
              <span className="text-gray-400 ml-2">vs mois précédent</span>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 lg:col-span-2">
          <h3 className="text-lg font-bold text-gray-900 mb-4">Évolution des recettes (7 derniers jours)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={revenueData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorAmount" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10B981" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#10B981" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
                <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{fill: '#6B7280', fontSize: 12}} />
                <YAxis axisLine={false} tickLine={false} tick={{fill: '#6B7280', fontSize: 12}} width={60} />
                <Tooltip />
                <Area type="monotone" dataKey="amount" stroke="#10B981" strokeWidth={3} fillOpacity={1} fill="url(#colorAmount)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Transactions List */}
      <div className="bg-white shadow-sm rounded-xl border border-gray-100 overflow-hidden">
        <div className="p-4 border-b border-gray-200 flex flex-col sm:flex-row justify-between items-center gap-4">
          <h3 className="text-lg font-bold text-gray-900">Transactions Récentes</h3>
          <div className="flex space-x-3 w-full sm:w-auto">
            <div className="relative flex-1 sm:w-64">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Search className="h-4 w-4 text-gray-400" />
              </div>
              <input
                type="text"
                className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
                placeholder="Chercher une référence..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
            <button className="bg-white border border-gray-300 text-gray-700 px-3 py-2 rounded-lg hover:bg-gray-50 transition-colors shadow-sm flex items-center">
              <Filter className="w-4 h-4" />
            </button>
            <button className="bg-white border border-gray-300 text-gray-700 px-3 py-2 rounded-lg hover:bg-gray-50 transition-colors shadow-sm flex items-center">
              <Download className="w-4 h-4" />
            </button>
          </div>
        </div>
        
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Référence</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Élève</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Motif</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Montant</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Statut</th>
                <th scope="col" className="relative px-6 py-3"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {mockTransactions.map((trx) => (
                <tr key={trx.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-primary">
                    {trx.ref}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {trx.date}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-medium">
                    {trx.student}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {trx.type} <span className="text-xs text-gray-400 block">{trx.method}</span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-bold text-gray-900">
                    {trx.amount}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {getStatusBadge(trx.status)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <div className="flex justify-end space-x-3">
                      <button className="text-gray-400 hover:text-primary transition-colors flex items-center" title="Télécharger le reçu">
                        <FileText className="w-5 h-5" />
                      </button>
                      {trx.status === 'Validé' && (
                        <button className="text-gray-400 hover:text-red-500 transition-colors flex items-center" title="Annuler la transaction">
                          <XCircle className="w-5 h-5" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default FinanceDashboard;
