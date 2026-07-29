import React from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, UserCheck, FileSignature, TrendingDown, ClipboardList } from 'lucide-react';

const AcademicsDashboard = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Espace Pédagogie</h1>
        <p className="text-gray-500 text-sm mt-1">Gérez les présences, les notes et éditez les bulletins.</p>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-500">Taux d'absentéisme global</p>
            <h3 className="text-2xl font-bold text-gray-900 mt-1">4.2%</h3>
            <div className="mt-1 flex items-center text-sm">
              <span className="text-green-500 font-medium flex items-center">
                <TrendingDown className="w-4 h-4 mr-1" />
                -0.5%
              </span>
              <span className="text-gray-400 ml-2">ce mois</span>
            </div>
          </div>
          <div className="w-12 h-12 bg-red-50 rounded-full flex items-center justify-center text-red-500">
            <UserCheck className="w-6 h-6" />
          </div>
        </div>
        
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-500">Notes saisies (T1)</p>
            <h3 className="text-2xl font-bold text-gray-900 mt-1">68%</h3>
            <p className="text-xs text-gray-400 mt-2">En attente de 4 classes</p>
          </div>
          <div className="w-12 h-12 bg-blue-50 rounded-full flex items-center justify-center text-blue-500">
            <ClipboardList className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-500">Bulletins générés</p>
            <h3 className="text-2xl font-bold text-gray-900 mt-1">12 / 18</h3>
            <p className="text-xs text-gray-400 mt-2">Classes complétées</p>
          </div>
          <div className="w-12 h-12 bg-secondary/10 rounded-full flex items-center justify-center text-secondary">
            <FileSignature className="w-6 h-6" />
          </div>
        </div>
      </div>

      {/* Quick Actions Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 mt-8">
        <Link to="/academics/attendance" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-primary/10 text-primary rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <UserCheck className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">Pointage des Présences</h3>
          <p className="text-sm text-gray-500">Faire l'appel, marquer les absences et les retards par classe.</p>
        </Link>
        
        <Link to="/academics/grades" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-blue-100 text-blue-600 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <BookOpen className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">Saisie des Notes</h3>
          <p className="text-sm text-gray-500">Entrer les notes par matière pour un trimestre ou une évaluation.</p>
        </Link>
        
        <Link to="/academics/reports" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-secondary/10 text-secondary rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <FileSignature className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">Bulletins & Signatures</h3>
          <p className="text-sm text-gray-500">Générer les bulletins PDF, valider et signer électroniquement.</p>
        </Link>
      </div>
    </div>
  );
};

export default AcademicsDashboard;
