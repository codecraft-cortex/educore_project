import React, { useState } from 'react';
import { ArrowLeft, ChevronLeft, ChevronRight, Filter } from 'lucide-react';
import { Link } from 'react-router-dom';

const ExamCalendar = () => {
  const [selectedClass, setSelectedClass] = useState('Toutes');
  
  const days = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'];
  const hours = ['08:00', '10:00', '12:00', '14:00', '16:00'];

  // Données fictives d'emploi du temps
  const timetable = [
    { id: 1, day: 'Lundi', time: '08:00', subject: 'Mathématiques', class: 'Terminale C', room: 'Salle 12', teacher: 'M. Tamo', type: 'Examen' },
    { id: 2, day: 'Lundi', time: '10:00', subject: 'Physique', class: 'Terminale C', room: 'Labo 1', teacher: 'Mme. Njoya', type: 'Examen' },
    { id: 3, day: 'Mardi', time: '08:00', subject: 'Français', class: 'Toutes Classes', room: 'Salles 1-10', teacher: 'Divers', type: 'Examen' },
    { id: 4, day: 'Mercredi', time: '14:00', subject: 'SVT', class: 'Terminale D', room: 'Labo 2', teacher: 'M. Kamga', type: 'Examen' },
  ];

  const getEvent = (day, time) => {
    return timetable.find(e => e.day === day && e.time === time && (selectedClass === 'Toutes' || e.class === selectedClass));
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div className="flex items-center space-x-4">
          <Link 
            to="/exams"
            className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Emploi du temps</h1>
          </div>
        </div>
        
        <div className="flex items-center space-x-4 bg-white p-2 rounded-lg shadow-sm border border-gray-100">
          <button className="p-1 hover:bg-gray-100 rounded text-gray-600"><ChevronLeft className="w-5 h-5" /></button>
          <span className="font-medium text-sm text-gray-900">12 Nov - 17 Nov 2023</span>
          <button className="p-1 hover:bg-gray-100 rounded text-gray-600"><ChevronRight className="w-5 h-5" /></button>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-100 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <Filter className="w-5 h-5 text-gray-400" />
          <select
            value={selectedClass}
            onChange={(e) => setSelectedClass(e.target.value)}
            className="block w-48 px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
          >
            <option value="Toutes">Toutes les classes</option>
            <option value="Terminale C">Terminale C</option>
            <option value="Terminale D">Terminale D</option>
            <option value="Première C">Première C</option>
          </select>
        </div>
      </div>

      {/* Calendar Grid */}
      <div className="bg-white shadow-sm rounded-xl border border-gray-100 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200 table-fixed">
            <thead className="bg-gray-50">
              <tr>
                <th className="w-20 px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider border-r border-gray-200">
                  Heure
                </th>
                {days.map(day => (
                  <th key={day} className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider border-r border-gray-200 last:border-r-0 w-48">
                    {day}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {hours.map(hour => (
                <tr key={hour}>
                  <td className="px-4 py-6 whitespace-nowrap text-sm text-gray-500 font-medium text-center border-r border-gray-200 bg-gray-50/50">
                    {hour}
                  </td>
                  {days.map(day => {
                    const event = getEvent(day, hour);
                    return (
                      <td key={`${day}-${hour}`} className="p-2 border-r border-gray-200 last:border-r-0 h-24 relative align-top hover:bg-gray-50 transition-colors cursor-pointer group">
                        {event ? (
                          <div className="h-full bg-primary/10 border-l-4 border-primary rounded p-2 text-left">
                            <p className="text-xs font-bold text-primary mb-1 line-clamp-1">{event.subject}</p>
                            <p className="text-[10px] text-gray-600 font-medium">{event.class}</p>
                            <p className="text-[10px] text-gray-500 mt-1">{event.room} • {event.teacher}</p>
                          </div>
                        ) : (
                          <div className="w-full h-full opacity-0 group-hover:opacity-100 flex items-center justify-center">
                            <span className="text-xs text-gray-400 font-medium">+ Ajouter</span>
                          </div>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ExamCalendar;
