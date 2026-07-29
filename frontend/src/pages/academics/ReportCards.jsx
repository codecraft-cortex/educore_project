import React, { useState } from 'react';
import { ArrowLeft, Settings, Filter, FileText, CheckCircle, Download, FileSignature } from 'lucide-react';
import { Link } from 'react-router-dom';

const mockClasses = [
  { id: 1, name: 'Terminale C', students: 35, generated: 35, status: 'Prêt' },
  { id: 2, name: 'Terminale D', students: 42, generated: 42, status: 'Signé' },
  { id: 3, name: 'Première C', students: 38, generated: 0, status: 'En attente' },
  { id: 4, name: 'Seconde A', students: 45, generated: 20, status: 'En cours' },
];

const ReportCards = () => {
  const [term, setTerm] = useState('Trimestre 1');

  const getStatusBadge = (status) => {
    switch (status) {
      case 'Signé': return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800 flex items-center"><CheckCircle className="w-3 h-3 mr-1" /> Signé</span>;
      case 'Prêt': return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-blue-100 text-blue-800">Prêt pour signature</span>;
      case 'En cours': return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-yellow-100 text-yellow-800">Génération...</span>;
      case 'En attente': return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-gray-100 text-gray-800">Notes incomplètes</span>;
      default: return null;
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div className="flex items-center space-x-4">
          <Link 
            to="/academics"
            className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Bulletins & Signatures</h1>
            <p className="text-gray-500 text-sm mt-1">Générez et validez les bulletins trimestriels.</p>
          </div>
        </div>
        <div className="flex space-x-3">
          <button className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center">
            <Settings className="w-4 h-4 mr-2" />
            Paramètres des bulletins
          </button>
        </div>
      </div>

      {/* Control Panel */}
      <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex flex-wrap gap-6 items-center justify-between">
        <div className="flex items-center space-x-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Période d'évaluation</label>
            <select
              value={term}
              onChange={(e) => setTerm(e.target.value)}
              className="block w-48 px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
            >
              <option value="Trimestre 1">Trimestre 1</option>
              <option value="Trimestre 2">Trimestre 2</option>
              <option value="Trimestre 3">Trimestre 3</option>
            </select>
          </div>
          <button className="mt-6 bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center h-[38px]">
            <Filter className="w-4 h-4 mr-2" />
            Filtrer
          </button>
        </div>
        
        <div className="bg-primary/5 p-4 rounded-lg border border-primary/20 flex items-center">
          <FileSignature className="w-8 h-8 text-primary mr-4" />
          <div>
            <p className="text-sm text-gray-600">Signature électronique (Directeur)</p>
            <p className="font-bold text-primary">Certificat Valide</p>
          </div>
        </div>
      </div>

      {/* Classes List */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {mockClasses.map((cls) => (
          <div key={cls.id} className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-md transition-shadow">
            <div className="p-6 border-b border-gray-100">
              <div className="flex justify-between items-start mb-4">
                <h3 className="text-lg font-bold text-gray-900">{cls.name}</h3>
                {getStatusBadge(cls.status)}
              </div>
              
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Effectif total:</span>
                  <span className="font-medium text-gray-900">{cls.students} élèves</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Bulletins générés:</span>
                  <span className="font-medium text-gray-900">{cls.generated} / {cls.students}</span>
                </div>
                
                {/* Progress bar */}
                <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                  <div 
                    className={`h-2 rounded-full ${cls.generated === cls.students ? 'bg-green-500' : 'bg-primary'}`} 
                    style={{ width: `${(cls.generated / cls.students) * 100}%` }}
                  ></div>
                </div>
              </div>
            </div>
            
            <div className="bg-gray-50 p-4 flex justify-between items-center">
              {cls.status === 'En attente' ? (
                <button className="w-full text-center text-sm font-medium text-gray-500 bg-gray-200 py-2 rounded-lg cursor-not-allowed">
                  Notes incomplètes
                </button>
              ) : cls.status === 'Prêt' ? (
                <div className="flex space-x-2 w-full">
                  <button className="flex-1 bg-white border border-gray-300 text-gray-700 py-2 rounded-lg hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center justify-center">
                    <FileText className="w-4 h-4 mr-1" /> Aperçu
                  </button>
                  <button className="flex-1 bg-primary text-white py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center justify-center">
                    <FileSignature className="w-4 h-4 mr-1" /> Signer
                  </button>
                </div>
              ) : cls.status === 'Signé' ? (
                <button className="w-full bg-white border border-green-500 text-green-600 py-2 rounded-lg hover:bg-green-50 transition-colors shadow-sm text-sm flex items-center justify-center font-medium">
                  <Download className="w-4 h-4 mr-2" />
                  Télécharger le lot (PDF)
                </button>
              ) : (
                <button className="w-full text-center text-sm font-medium text-yellow-600 bg-yellow-50 py-2 rounded-lg">
                  Génération en cours...
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ReportCards;
