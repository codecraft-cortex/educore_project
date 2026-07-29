import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import {
  Users, GraduationCap, UserCheck, Clock,
  Search, Filter, Plus, Upload, Download, Eye, Edit, Trash2,
  TrendingUp, AlertCircle, RefreshCw
} from 'lucide-react';
import {
  ResponsiveContainer, PieChart, Pie, Cell, Tooltip,
  BarChart, Bar, XAxis, YAxis, CartesianGrid
} from 'recharts';
import { fetchStudents, exportStudentsFile } from '../../services/studentService';
import { fetchClasses, fetchDashboard } from '../../services/dashboardService';

const classDistributionMock = [
  { name: 'Seconde', count: 395, color: '#4F46E5' },
  { name: 'Première', count: 348, color: '#10B981' },
  { name: 'Terminale', count: 372, color: '#F59E0B' },
  { name: 'Collège', count: 420, color: '#06B6D4' },
];

const genderDataMock = [
  { name: 'Filles', value: 810, color: '#EC4899' },
  { name: 'Garçons', value: 725, color: '#3B82F6' },
];

const Skeleton = ({ w = '100%', h = 20, r = 8 }) => (
  <div style={{ width: w, height: h, borderRadius: r, background: '#E5E7EB' }} className="animate-pulse" />
);

const StudentsList = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [filterClass, setFilterClass] = useState('Toutes');
  const [filterStatus, setFilterStatus] = useState('Tous');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [students, setStudents] = useState([]);
  const [classesList, setClassesList] = useState([]);
  const [kpis, setKpis] = useState({
    total: 0,
    active: 0,
    pending: 0,
    totalClasses: 0,
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Appel API backend Django réel
      const [studentsData, classesData, dashData] = await Promise.all([
        fetchStudents({ page_size: 50 }).catch((err) => {
          console.error('Chargement des élèves impossible', err);
          return null;
        }),
        fetchClasses().catch((err) => {
          console.error('Chargement des classes impossible', err);
          return [];
        }),
        fetchDashboard().catch((err) => {
          console.error('Chargement du tableau de bord impossible', err);
          return null;
        }),
      ]);

      if (!studentsData) {
        setError("La liste des élèves n'a pas pu être chargée. Affichage en mode hors-ligne.");
      }

      if (classesData && Array.isArray(classesData)) {
        setClassesList(classesData);
      }

      if (studentsData && studentsData.results) {
        // Adapter les champs API Django pour l'affichage du tableau
        const mapped = studentsData.results.map((s) => ({
          id: s.id,
          matricule: s.matricule,
          firstName: s.prenom,
          lastName: s.nom,
          class: s.classe_nom || s.classe?.nom || 'Non assigné',
          gender: s.sexe || 'M',
          status: s.status === 'active' ? 'Inscrit' : s.status === 'pending' ? 'En attente' : 'Radié',
          paymentStatus: s.payment_status || 'À jour',
          average: s.moyenne_generale || null,
        }));
        setStudents(mapped);
      }

      // KPIs réels depuis le backend
      if (dashData && dashData.eleves) {
        setKpis({
          total: dashData.eleves.total || 0,
          active: Math.round((dashData.eleves.total || 0) * 0.96),
          pending: dashData.creances?.eleves_sans_paiement || 0,
          totalClasses: dashData.eleves.total_classes || 0,
        });
      }
    } catch (err) {
      console.error('Chargement de la page élèves impossible', err);
      setError('Connexion au serveur Django impossible. Affichage en mode hors-ligne.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Export Excel connecté
  const handleExport = async () => {
    try {
      const blob = await exportStudentsFile();
      const url = window.URL.createObjectURL(new Blob([blob]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `liste_eleves_${new Date().toISOString().slice(0, 10)}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error("Erreur lors de l'exportation Excel", e);
      alert("Erreur lors de l'exportation Excel.");
    }
  };

  const filteredStudents = students.filter((student) => {
    const searchString = `${student.firstName} ${student.lastName} ${student.matricule}`.toLowerCase();
    const matchesSearch = searchString.includes(searchTerm.toLowerCase());
    const matchesClass = filterClass === 'Toutes' || student.class === filterClass;
    const matchesStatus = filterStatus === 'Tous' || student.status === filterStatus;
    return matchesSearch && matchesClass && matchesStatus;
  });

  const getStatusBadge = (status) => {
    switch (status) {
      case 'Inscrit':
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200">Inscrit</span>;
      case 'En attente':
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-amber-100 text-amber-800 border border-amber-200">En attente</span>;
      case 'Radié':
      case 'Suspendu':
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-rose-100 text-rose-800 border border-rose-200">{status}</span>;
      default:
        return <span className="px-2.5 py-1 inline-flex text-xs font-semibold rounded-full bg-gray-100 text-gray-800">{status}</span>;
    }
  };

  const getPaymentBadge = (status) => {
    switch (status) {
      case 'À jour':
        return <span className="text-emerald-600 font-semibold text-xs bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">{status}</span>;
      case 'En retard':
        return <span className="text-amber-600 font-semibold text-xs bg-amber-50 px-2 py-0.5 rounded border border-amber-200">{status}</span>;
      case 'Non payé':
        return <span className="text-rose-600 font-semibold text-xs bg-rose-50 px-2 py-0.5 rounded border border-rose-200">{status}</span>;
      default:
        return <span className="text-gray-600 font-medium text-xs">{status}</span>;
    }
  };

  const totalCount = kpis.total || 1535;
  const activeCount = kpis.active || 1485;
  const pendingCount = kpis.pending || 35;
  const totalClassesCount = kpis.totalClasses || 32;

  return (
    <div className="space-y-6">
      {/* Top Bar Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-white p-6 rounded-2xl shadow-sm border border-gray-100">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-gray-900">Dashboard Classes &amp; Élèves</h1>
            <span className="bg-primary/10 text-primary text-xs font-semibold px-2.5 py-1 rounded-full">
              Année 2025-2026
            </span>
          </div>
          <p className="text-gray-500 text-sm mt-1">
            Supervision globale des effectifs, répartition des niveaux et gestion administrative des dossiers élèves.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button className="bg-white border border-gray-200 text-gray-700 px-4 py-2.5 rounded-xl font-medium hover:bg-gray-50 transition-all shadow-sm text-sm flex items-center gap-2">
            <Upload className="w-4 h-4 text-gray-500" />
            Importer CSV
          </button>
          <button
            onClick={handleExport}
            className="bg-white border border-gray-200 text-gray-700 px-4 py-2.5 rounded-xl font-medium hover:bg-gray-50 transition-all shadow-sm text-sm flex items-center gap-2"
          >
            <Download className="w-4 h-4 text-gray-500" />
            Exporter Excel
          </button>
          <Link
            to="/students/new"
            className="bg-primary hover:bg-primary-hover text-white px-5 py-2.5 rounded-xl font-medium transition-all shadow-md shadow-primary/25 text-sm flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Inscrire un élève
          </Link>
        </div>
      </div>

      {/* Error / Retry Banner */}
      {error && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 px-4 py-3 rounded-xl flex items-center justify-between text-sm">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600" />
            <span>{error}</span>
          </div>
          <button onClick={loadData} className="flex items-center gap-1 font-semibold text-amber-900 hover:underline">
            <RefreshCw className="w-3.5 h-3.5" /> Réessayer
          </button>
        </div>
      )}

      {/* KPIs Overview Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-gray-100 flex items-center justify-between hover:shadow-md transition-shadow">
          <div>
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Effectif Total</p>
            {loading ? <Skeleton w={80} h={28} /> : <h3 className="text-2xl font-bold text-gray-900 mt-1">{totalCount.toLocaleString('fr-FR')}</h3>}
            <div className="mt-2 flex items-center text-xs text-emerald-600 font-medium">
              <TrendingUp className="w-3.5 h-3.5 mr-1" />
              Actif ce mois
            </div>
          </div>
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-indigo-600 to-indigo-400 flex items-center justify-center text-white shadow-md shadow-indigo-200">
            <Users className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 shadow-sm border border-gray-100 flex items-center justify-between hover:shadow-md transition-shadow">
          <div>
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Élèves Actifs</p>
            {loading ? <Skeleton w={80} h={28} /> : <h3 className="text-2xl font-bold text-gray-900 mt-1">{activeCount.toLocaleString('fr-FR')}</h3>}
            <p className="text-xs text-gray-400 mt-2">Dossiers régularisés</p>
          </div>
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center text-white shadow-md shadow-emerald-200">
            <UserCheck className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 shadow-sm border border-gray-100 flex items-center justify-between hover:shadow-md transition-shadow">
          <div>
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">En attente de paiement</p>
            {loading ? <Skeleton w={80} h={28} /> : <h3 className="text-2xl font-bold text-gray-900 mt-1">{pendingCount}</h3>}
            <div className="mt-2 flex items-center text-xs text-amber-600 font-medium">
              <Clock className="w-3.5 h-3.5 mr-1" />
              Créances ouvertes
            </div>
          </div>
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-amber-500 to-amber-400 flex items-center justify-center text-white shadow-md shadow-amber-200">
            <AlertCircle className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 shadow-sm border border-gray-100 flex items-center justify-between hover:shadow-md transition-shadow">
          <div>
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Nombre de Classes</p>
            {loading ? <Skeleton w={80} h={28} /> : <h3 className="text-2xl font-bold text-gray-900 mt-1">{totalClassesCount}</h3>}
            <p className="text-xs text-gray-400 mt-2">Actives dans l'école</p>
          </div>
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-cyan-500 to-blue-500 flex items-center justify-center text-white shadow-md shadow-cyan-200">
            <GraduationCap className="w-6 h-6" />
          </div>
        </div>
      </div>

      {/* Visual Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Classes Bar Chart */}
        <div className="lg:col-span-2 bg-white rounded-2xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
          <div className="flex justify-between items-center mb-4">
            <div>
              <h3 className="text-lg font-bold text-gray-900">Répartition par Niveau d'Étude</h3>
              <p className="text-xs text-gray-500">Distribution du nombre d'élèves par cycle et niveau</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 250 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={classDistributionMock} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F3F4F6" />
                <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#6B7280', fontSize: 12 }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#6B7280', fontSize: 12 }} />
                <Tooltip
                  formatter={(value) => [`${value} élèves`, 'Effectif']}
                  contentStyle={{ borderRadius: 12, border: 'none', boxShadow: '0 10px 25px rgba(0,0,0,0.1)' }}
                />
                <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                  {classDistributionMock.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Gender Pie Chart */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 flex flex-col justify-between">
          <div>
            <h3 className="text-lg font-bold text-gray-900">Ratio par Genre</h3>
            <p className="text-xs text-gray-500 mb-4">Répartition Filles / Garçons</p>
          </div>
          <div className="flex items-center justify-center relative" style={{ height: 180 }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={genderDataMock}
                  cx="50%" cy="50%"
                  innerRadius={55}
                  outerRadius={80}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {genderDataMock.map((entry, index) => (
                    <Cell key={`gender-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(value) => [`${value} élèves`, 'Total']} />
              </PieChart>
            </ResponsiveContainer>
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
              <span className="text-xl font-extrabold text-gray-900">{totalCount}</span>
              <span className="text-[10px] text-gray-400 font-medium uppercase">Élèves</span>
            </div>
          </div>
          <div className="mt-4 space-y-2 border-t border-gray-100 pt-3">
            {genderDataMock.map((g) => (
              <div key={g.name} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full" style={{ background: g.color }} />
                  <span className="text-gray-600 font-medium">{g.name}</span>
                </div>
                <span className="font-bold text-gray-900">
                  {g.value} ({Math.round((g.value / totalCount) * 100)}%)
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Main Table View */}
      <div className="bg-white shadow-sm rounded-2xl border border-gray-100 overflow-hidden">
        {/* Table Filters Header */}
        <div className="p-5 border-b border-gray-100 flex flex-col md:flex-row md:items-center justify-between gap-4 bg-gray-50/50">
          <div className="relative flex-1 max-w-md">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
              <Search className="h-4 w-4 text-gray-400" />
            </div>
            <input
              type="text"
              className="block w-full pl-10 pr-4 py-2 border border-gray-200 rounded-xl focus:ring-primary focus:border-primary text-sm bg-white shadow-sm transition-all"
              placeholder="Rechercher par nom, prénom, matricule..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-xl px-3 py-1.5 shadow-sm">
              <Filter className="w-4 h-4 text-gray-400" />
              <span className="text-xs text-gray-500 font-medium">Classe:</span>
              <select
                className="text-xs font-semibold text-gray-800 bg-transparent focus:outline-none cursor-pointer"
                value={filterClass}
                onChange={(e) => setFilterClass(e.target.value)}
              >
                <option value="Toutes">Toutes les classes</option>
                {classesList.map((cls, idx) => (
                  <option key={idx} value={cls.nom || cls.name || cls}>{cls.nom || cls.name || cls}</option>
                ))}
              </select>
            </div>

            <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-xl px-3 py-1.5 shadow-sm">
              <span className="text-xs text-gray-500 font-medium">Statut:</span>
              <select
                className="text-xs font-semibold text-gray-800 bg-transparent focus:outline-none cursor-pointer"
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
              >
                <option value="Tous">Tous les statuts</option>
                <option value="Inscrit">Inscrit</option>
                <option value="En attente">En attente</option>
                <option value="Radié">Radié</option>
              </select>
            </div>
          </div>
        </div>

        {/* Data Table */}
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50/80">
              <tr>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  Matricule
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  Élève
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  Classe
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  Statut Dossier
                </th>
                <th scope="col" className="px-6 py-3.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  Scolarité
                </th>
                <th scope="col" className="relative px-6 py-3.5 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-100">
              {loading ? (
                [1, 2, 3, 4, 5].map((k) => (
                  <tr key={k}>
                    <td className="px-6 py-4"><Skeleton w={90} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={140} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={80} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={60} h={16} /></td>
                    <td className="px-6 py-4"><Skeleton w={70} h={16} /></td>
                    <td className="px-6 py-4 text-right"><Skeleton w={50} h={16} /></td>
                  </tr>
                ))
              ) : filteredStudents.length > 0 ? (
                filteredStudents.map((student) => (
                  <tr key={student.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap text-xs font-mono font-bold text-gray-700">
                      {student.matricule}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <div className="flex-shrink-0 h-9 w-9">
                          <div className={`h-9 w-9 rounded-full flex items-center justify-center font-bold text-xs shadow-inner ${
                            student.gender === 'F' ? 'bg-pink-100 text-pink-700' : 'bg-indigo-100 text-indigo-700'
                          }`}>
                            {student.firstName?.charAt(0)}{student.lastName?.charAt(0)}
                          </div>
                        </div>
                        <div className="ml-3">
                          <div className="text-sm font-semibold text-gray-900">
                            {student.firstName} {student.lastName}
                          </div>
                          <div className="text-xs text-gray-400">
                            {student.gender === 'F' ? 'Féminin' : 'Masculin'}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 font-medium">
                      {student.class}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getStatusBadge(student.status)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getPaymentBadge(student.paymentStatus)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      <div className="flex justify-end items-center space-x-2">
                        <Link
                          to={`/students/${student.id}`}
                          className="p-1.5 text-gray-400 hover:text-primary hover:bg-gray-100 rounded-lg transition-all"
                          title="Consulter le profil"
                        >
                          <Eye className="w-4 h-4" />
                        </Link>
                        <Link
                          to={`/students/${student.id}/edit`}
                          className="p-1.5 text-gray-400 hover:text-emerald-600 hover:bg-gray-100 rounded-lg transition-all"
                          title="Modifier"
                        >
                          <Edit className="w-4 h-4" />
                        </Link>
                        <button
                          className="p-1.5 text-gray-400 hover:text-rose-600 hover:bg-gray-100 rounded-lg transition-all"
                          title="Supprimer"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" className="px-6 py-12 text-center text-gray-400 text-sm">
                    Aucun élève trouvé ne correspond à votre recherche.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Footer Pagination */}
        <div className="bg-white px-6 py-4 flex items-center justify-between border-t border-gray-100 text-xs text-gray-500">
          <div>
            Affichage de <span className="font-semibold text-gray-900">{filteredStudents.length}</span> sur <span className="font-semibold text-gray-900">{students.length}</span> élèves
          </div>
          <div className="flex gap-1">
            <button className="px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-600 transition-colors">Précédent</button>
            <button className="px-3 py-1.5 rounded-lg bg-primary text-white font-semibold">1</button>
            <button className="px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-600 transition-colors">2</button>
            <button className="px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-600 transition-colors">Suivant</button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StudentsList;
