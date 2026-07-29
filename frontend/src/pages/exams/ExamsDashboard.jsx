import React, { useState } from 'react';
import { Calendar as CalendarIcon, Clock, AlertTriangle, FileText, Plus, Search } from 'lucide-react';
import { Link } from 'react-router-dom';

const mockSessions = [
  { id: 1, title: 'Examen Blanc N°1', date: '12 Nov - 15 Nov 2023', classes: ['Tle C', 'Tle D'], status: 'Planifié' },
  { id: 2, title: 'Séquence 3', date: '05 Jan - 08 Jan 2024', classes: ['Toutes'], status: 'Brouillon' },
  { id: 3, title: 'Évaluations Trimestre 2', date: '15 Mar - 20 Mar 2024', classes: ['Toutes'], status: 'Brouillon' },
];

const mockConflicts = [
  { id: 1, type: 'Salle', message: 'Salle Polyvalente réservée deux fois le 12 Nov à 08h00 (Maths Tle C et Physique Tle D)' },
  { id: 2, type: 'Surveillant', message: 'M. Kamga est assigné à deux salles différentes le 13 Nov à 10h00' },
];

const ExamsDashboard = () => {
  const [searchTerm, setSearchTerm] = useState('');

  const getStatusBadge = (status) => {
    switch (status) {
      case 'Planifié': return <span className="px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">Planifié</span>;
      case 'Brouillon': return <span className="px-2 py-1 text-xs font-semibold rounded-full bg-gray-100 text-gray-800">Brouillon</span>;
      case 'En cours': return <span className="px-2 py-1 text-xs font-semibold rounded-full bg-blue-100 text-blue-800">En cours</span>;
      default: return null;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Examens & Emploi du temps</h1>
          <p className="text-gray-500 text-sm mt-1">Gérez les sessions d'examens, générez les emplois du temps et détectez les conflits.</p>
        </div>
        <div className="flex space-x-3">
          <Link to="/exams/timetable" className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center">
            <Clock className="w-4 h-4 mr-2" />
            Emploi du temps
          </Link>
          <button className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center">
            <Plus className="w-4 h-4 mr-2" />
            Nouvelle Session
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Sessions List */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="p-4 border-b border-gray-200 flex justify-between items-center bg-gray-50">
              <h2 className="text-lg font-bold text-gray-900 flex items-center">
                <CalendarIcon className="w-5 h-5 mr-2 text-primary" />
                Sessions d'examens
              </h2>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Search className="h-4 w-4 text-gray-400" />
                </div>
                <input
                  type="text"
                  className="block w-64 pl-10 pr-3 py-1.5 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                  placeholder="Rechercher une session..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
            </div>
            
            <div className="divide-y divide-gray-100">
              {mockSessions.map((session) => (
                <div key={session.id} className="p-4 hover:bg-gray-50 transition-colors">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-bold text-gray-900 text-lg">{session.title}</h3>
                      <p className="text-sm text-gray-500 mt-1 flex items-center">
                        <Clock className="w-4 h-4 mr-1 text-gray-400" />
                        {session.date}
                      </p>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {session.classes.map((cls, idx) => (
                          <span key={idx} className="bg-gray-100 text-gray-600 text-xs px-2 py-1 rounded border border-gray-200">
                            {cls}
                          </span>
                        ))}
                      </div>
                    </div>
                    <div className="flex flex-col items-end space-y-3">
                      {getStatusBadge(session.status)}
                      <button className="text-sm font-medium text-primary hover:underline">Gérer les épreuves</button>
                      <button className="text-sm font-medium text-secondary hover:underline flex items-center">
                        <FileText className="w-4 h-4 mr-1" /> Convocations (PDF)
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Conflicts & Actions */}
        <div className="space-y-6">
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="p-4 border-b border-gray-200 bg-red-50 flex items-center">
              <AlertTriangle className="w-5 h-5 mr-2 text-red-500" />
              <h2 className="text-lg font-bold text-red-700">Conflits détectés</h2>
              <span className="ml-auto bg-red-100 text-red-800 text-xs font-bold px-2 py-1 rounded-full">{mockConflicts.length}</span>
            </div>
            <div className="divide-y divide-gray-100">
              {mockConflicts.map((conflict) => (
                <div key={conflict.id} className="p-4">
                  <span className="text-xs font-bold text-red-500 uppercase tracking-wider mb-1 block">
                    Conflit de {conflict.type}
                  </span>
                  <p className="text-sm text-gray-700">{conflict.message}</p>
                  <button className="mt-2 text-sm text-primary font-medium hover:underline">Résoudre</button>
                </div>
              ))}
              {mockConflicts.length === 0 && (
                <div className="p-6 text-center text-gray-500 text-sm">
                  Aucun conflit d'horaire ou de salle détecté.
                </div>
              )}
            </div>
          </div>

          <div className="bg-gradient-to-br from-gray-900 to-gray-800 rounded-xl shadow-sm p-6 text-white relative overflow-hidden">
            <div className="absolute top-0 right-0 -mt-4 -mr-4 w-24 h-24 bg-white/10 rounded-full blur-xl"></div>
            <h3 className="font-bold text-lg mb-2 relative z-10">Export global</h3>
            <p className="text-sm text-gray-300 mb-4 relative z-10">
              Générez le planning hebdomadaire de tout l'établissement au format Excel.
            </p>
            <button className="w-full bg-white text-gray-900 font-medium py-2 rounded-lg hover:bg-gray-100 transition-colors shadow-sm text-sm relative z-10">
              Télécharger l'Emploi du temps (XLSX)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ExamsDashboard;
