import React, { useState } from 'react';
import { ArrowLeft, Search, Save, Calendar as CalendarIcon, Filter } from 'lucide-react';
import { Link } from 'react-router-dom';

const mockStudents = [
  { id: 1, name: 'Jean Dupont', status: 'Présent' },
  { id: 2, name: 'Marie Curie', status: 'Présent' },
  { id: 3, name: 'Albert Einstein', status: 'Présent' },
  { id: 4, name: 'Isaac Newton', status: 'Présent' },
  { id: 5, name: 'Ada Lovelace', status: 'Présent' },
];

const AttendanceTracking = () => {
  const [selectedClass, setSelectedClass] = useState('Terminale C');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);
  const [students, setStudents] = useState(mockStudents);

  const handleStatusChange = (id, newStatus) => {
    setStudents(students.map(s => s.id === id ? { ...s, status: newStatus } : s));
  };

  const markAll = (status) => {
    setStudents(students.map(s => ({ ...s, status })));
  };

  const getStatusColor = (status) => {
    switch(status) {
      case 'Présent': return 'bg-green-100 text-green-800 border-green-200';
      case 'Absent': return 'bg-red-100 text-red-800 border-red-200';
      case 'Retard': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Link 
            to="/academics"
            className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Pointage des Présences</h1>
          </div>
        </div>
        <button className="bg-primary text-white px-5 py-2.5 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center">
          <Save className="w-4 h-4 mr-2" />
          Enregistrer l'appel
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-100 flex flex-wrap gap-4 items-end">
        <div className="flex-1 min-w-[200px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">Classe</label>
          <select
            value={selectedClass}
            onChange={(e) => setSelectedClass(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
          >
            <option value="Terminale C">Terminale C</option>
            <option value="Terminale D">Terminale D</option>
            <option value="Première C">Première C</option>
          </select>
        </div>
        
        <div className="flex-1 min-w-[200px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">Date</label>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
          />
        </div>

        <button className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center h-[38px]">
          <Filter className="w-4 h-4 mr-2" />
          Charger la liste
        </button>
      </div>

      {/* Action Bar */}
      <div className="flex justify-between items-center bg-gray-50 p-4 rounded-lg border border-gray-200">
        <div className="text-sm text-gray-600 font-medium">
          Effectif: {students.length} élèves
        </div>
        <div className="space-x-2">
          <button onClick={() => markAll('Présent')} className="text-xs px-3 py-1.5 bg-white border border-green-200 text-green-700 rounded-md hover:bg-green-50 font-medium transition-colors">Tous Présents</button>
          <button onClick={() => markAll('Absent')} className="text-xs px-3 py-1.5 bg-white border border-red-200 text-red-700 rounded-md hover:bg-red-50 font-medium transition-colors">Tous Absents</button>
        </div>
      </div>

      {/* Students List */}
      <div className="bg-white shadow-sm rounded-xl border border-gray-100 overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-16">N°</th>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Nom de l'élève</th>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider text-center">Statut Actuel</th>
              <th scope="col" className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">Action</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {students.map((student, index) => (
              <tr key={student.id} className="hover:bg-gray-50">
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{index + 1}</td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <div className="flex items-center">
                    <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-xs mr-3">
                      {student.name.substring(0, 2).toUpperCase()}
                    </div>
                    <span className="text-sm font-medium text-gray-900">{student.name}</span>
                  </div>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-center">
                  <span className={`px-3 py-1 inline-flex text-xs leading-5 font-semibold rounded-full border ${getStatusColor(student.status)}`}>
                    {student.status}
                  </span>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-center">
                  <div className="inline-flex rounded-md shadow-sm" role="group">
                    <button
                      type="button"
                      onClick={() => handleStatusChange(student.id, 'Présent')}
                      className={`px-3 py-1.5 text-xs font-medium border rounded-l-lg ${student.status === 'Présent' ? 'bg-green-500 text-white border-green-500' : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'}`}
                    >
                      Présent
                    </button>
                    <button
                      type="button"
                      onClick={() => handleStatusChange(student.id, 'Retard')}
                      className={`px-3 py-1.5 text-xs font-medium border-t border-b ${student.status === 'Retard' ? 'bg-yellow-500 text-white border-yellow-500' : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'}`}
                    >
                      Retard
                    </button>
                    <button
                      type="button"
                      onClick={() => handleStatusChange(student.id, 'Absent')}
                      className={`px-3 py-1.5 text-xs font-medium border rounded-r-lg ${student.status === 'Absent' ? 'bg-red-500 text-white border-red-500' : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'}`}
                    >
                      Absent
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default AttendanceTracking;
