import React from 'react';
import { Package, AlertTriangle, ArrowUpRight, ArrowDownRight, ShoppingCart, Plus } from 'lucide-react';

const mockStocks = [
  { id: 1, item: 'Tenue Scolaire (Taille M)', category: 'Vêtements', quantity: 15, threshold: 20, status: 'Alerte', price: '15,000 FCFA' },
  { id: 2, item: 'Tenue de Sport', category: 'Vêtements', quantity: 45, threshold: 20, status: 'Normal', price: '10,000 FCFA' },
  { id: 3, item: 'Rame de Papier A4', category: 'Fournitures', quantity: 3, threshold: 10, status: 'Critique', price: '3,500 FCFA' },
  { id: 4, item: 'Marqueurs (Boîte)', category: 'Fournitures', quantity: 30, threshold: 10, status: 'Normal', price: '5,000 FCFA' },
];

const StockDashboard = () => {
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Gestion des Stocks</h1>
          <p className="text-gray-500 text-sm mt-1">Suivez les tenues, fournitures et gérez les alertes de rupture.</p>
        </div>
        <div className="flex space-x-3">
          <button className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center">
            <ShoppingCart className="w-4 h-4 mr-2" />
            Vente / Sortie
          </button>
          <button className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center">
            <Plus className="w-4 h-4 mr-2" />
            Nouvelle Entrée
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Alerts and Summary */}
        <div className="lg:col-span-1 space-y-6">
          <div className="bg-red-50 border border-red-200 rounded-xl p-6 shadow-sm">
            <div className="flex items-center mb-4">
              <AlertTriangle className="w-6 h-6 text-red-500 mr-2" />
              <h3 className="font-bold text-red-800 text-lg">Alertes de Rupture</h3>
            </div>
            <ul className="space-y-3">
              <li className="flex justify-between items-center text-sm">
                <span className="text-red-700 font-medium">Rame de Papier A4</span>
                <span className="bg-red-200 text-red-800 px-2 py-0.5 rounded text-xs font-bold">3 restants</span>
              </li>
              <li className="flex justify-between items-center text-sm">
                <span className="text-amber-700 font-medium">Tenue Scolaire (Taille M)</span>
                <span className="bg-amber-200 text-amber-800 px-2 py-0.5 rounded text-xs font-bold">15 restants</span>
              </li>
            </ul>
            <button className="mt-4 w-full bg-red-100 text-red-700 font-medium py-2 rounded-lg hover:bg-red-200 transition-colors text-sm">
              Générer bon de commande
            </button>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
            <h3 className="font-bold text-gray-900 mb-4">Mouvements Récents</h3>
            <div className="space-y-4">
              <div className="flex items-start">
                <div className="bg-green-100 p-2 rounded-full mr-3 text-green-600 mt-0.5">
                  <ArrowUpRight className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-900">+50 Tenues de Sport</p>
                  <p className="text-xs text-gray-500">Aujourd'hui à 10:23 • Fournisseur ABC</p>
                </div>
              </div>
              <div className="flex items-start">
                <div className="bg-red-100 p-2 rounded-full mr-3 text-red-600 mt-0.5">
                  <ArrowDownRight className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-900">-2 Tenues Scolaires (M)</p>
                  <p className="text-xs text-gray-500">Hier à 14:05 • Vente Élève (MAT-2023-001)</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Inventory Table */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 lg:col-span-2 overflow-hidden">
          <div className="p-4 border-b border-gray-200 flex justify-between items-center bg-gray-50">
            <h2 className="text-lg font-bold text-gray-900 flex items-center">
              <Package className="w-5 h-5 mr-2 text-primary" />
              Inventaire Global
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-white">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Article</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Catégorie</th>
                  <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Quantité</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Prix Unitaire</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Actions</th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-100">
                {mockStocks.map((item) => (
                  <tr key={item.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap font-medium text-gray-900">{item.item}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.category}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-center">
                      <span className={`px-2 py-1 font-bold rounded-full text-xs ${item.status === 'Critique' ? 'bg-red-100 text-red-800' : item.status === 'Alerte' ? 'bg-amber-100 text-amber-800' : 'bg-green-100 text-green-800'}`}>
                        {item.quantity}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-700">{item.price}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm">
                      <button className="text-primary hover:underline font-medium">Modifier</button>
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

export default StockDashboard;
