import React, { useState } from 'react';
import { ArrowLeft, Search, Save, BookOpen, Check } from 'lucide-react';
import { Link } from 'react-router-dom';

const mockStudents = [
  { id: 1, matricule: 'MAT-23-01', name: 'Jean Dupont', cc: 14, examen: 12 },
  { id: 2, matricule: 'MAT-23-02', name: 'Marie Curie', cc: 18, examen: 16 },
  { id: 3, matricule: 'MAT-23-03', name: 'Albert Einstein', cc: 15, examen: 19 },
  { id: 4, matricule: 'MAT-23-04', name: 'Isaac Newton', cc: 12, examen: 14 },
  { id: 5, matricule: 'MAT-23-05', name: 'Ada Lovelace', cc: 16, examen: 17 },
];

const GradesEntry = () => {
  const [selectedClass, setSelectedClass] = useState('Terminale C');
  const [selectedSubject, setSelectedSubject] = useState('Mathématiques');
  const [selectedTerm, setSelectedTerm] = useState('Trimestre 1');
  const [grades, setGrades] = useState(mockStudents);
  const [isSaved, setIsSaved] = useState(false);

  const handleGradeChange = (id, field, value) => {
    let numValue = parseFloat(value);
    if (isNaN(numValue) && value !== '') return;
    if (numValue > 20) numValue = 20;
    if (numValue < 0) numValue = 0;

    setGrades(grades.map(s => s.id === id ? { ...s, [field]: value === '' ? '' : numValue } : s));
    setIsSaved(false);
  };

  const calculateAverage = (cc, examen) => {
    if (cc === '' || examen === '') return '-';
    return ((parseFloat(cc) + parseFloat(examen) * 2) / 3).toFixed(2);
  };

  const handleSave = () => {
    // Simulation API
    setTimeout(() => {
      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 3000);
    }, 500);
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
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
            <h1 className="text-2xl font-bold text-gray-900">Saisie des Notes</h1>
          </div>
        </div>
        <button 
          onClick={handleSave}
          className={`px-5 py-2.5 rounded-lg font-medium transition-colors shadow-sm text-sm flex items-center ${isSaved ? 'bg-green-500 text-white hover:bg-green-600' : 'bg-primary text-white hover:bg-primary-hover'}`}
        >
          {isSaved ? <Check className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
          {isSaved ? 'Sauvegardé !' : 'Enregistrer les notes'}
        </button>
      </div>

      {/* Filters Configuration */}
      <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex flex-wrap gap-6 items-end">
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
          <label className="block text-sm font-medium text-gray-700 mb-1">Matière</label>
          <select
            value={selectedSubject}
            onChange={(e) => setSelectedSubject(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
          >
            <option value="Mathématiques">Mathématiques</option>
            <option value="Physique-Chimie">Physique-Chimie</option>
            <option value="SVT">SVT</option>
            <option value="Français">Français</option>
          </select>
        </div>
        
        <div className="flex-1 min-w-[200px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">Période</label>
          <select
            value={selectedTerm}
            onChange={(e) => setSelectedTerm(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
          >
            <option value="Trimestre 1">Trimestre 1</option>
            <option value="Trimestre 2">Trimestre 2</option>
            <option value="Trimestre 3">Trimestre 3</option>
          </select>
        </div>

        <button className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center h-[38px]">
          <Search className="w-4 h-4 mr-2" />
          Charger la grille
        </button>
      </div>

      {/* Info Bar */}
      <div className="bg-blue-50 border border-blue-100 rounded-lg p-4 flex items-center">
        <BookOpen className="w-5 h-5 text-blue-500 mr-3" />
        <p className="text-sm text-blue-800">
          Vous saisissez actuellement les notes de <strong>{selectedSubject}</strong> pour la classe de <strong>{selectedClass}</strong> ({selectedTerm}). La moyenne est calculée avec un coefficient 1 pour le CC et 2 pour l'Examen.
        </p>
      </div>

      {/* Grades Grid */}
      <div className="bg-white shadow-sm rounded-xl border border-gray-100 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-32">Matricule</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Nom de l'élève</th>
                <th scope="col" className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider w-32">Contrôle Continu (/20)</th>
                <th scope="col" className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider w-32">Examen (/20)</th>
                <th scope="col" className="px-6 py-3 text-center text-xs font-medium text-primary uppercase tracking-wider w-32 bg-primary/5">Moyenne</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {grades.map((student) => (
                <tr key={student.id} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{student.matricule}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{student.name}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-center">
                    <input 
                      type="number" 
                      min="0" max="20" step="0.5"
                      value={student.cc}
                      onChange={(e) => handleGradeChange(student.id, 'cc', e.target.value)}
                      className="w-20 px-2 py-1 text-center border border-gray-300 rounded focus:ring-primary focus:border-primary text-sm font-medium"
                    />
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-center">
                    <input 
                      type="number" 
                      min="0" max="20" step="0.5"
                      value={student.examen}
                      onChange={(e) => handleGradeChange(student.id, 'examen', e.target.value)}
                      className="w-20 px-2 py-1 text-center border border-gray-300 rounded focus:ring-primary focus:border-primary text-sm font-medium"
                    />
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-center bg-primary/5">
                    <span className={`text-sm font-bold ${calculateAverage(student.cc, student.examen) >= 10 ? 'text-green-600' : 'text-red-600'}`}>
                      {calculateAverage(student.cc, student.examen)}
                    </span>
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

export default GradesEntry;
