import React from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, Edit, Mail, Phone, MapPin, Calendar, Clock, CreditCard, BookOpen, AlertCircle } from 'lucide-react';

const StudentDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();

  // Données fictives pour l'élève
  const student = {
    id: 1,
    matricule: 'MAT-2023-001',
    firstName: 'Jean',
    lastName: 'Dupont',
    dateOfBirth: '15 Mai 2005',
    gender: 'Masculin',
    address: 'Quartier Administratif',
    parentName: 'Marc Dupont',
    parentPhone: '+237 600 00 00 00',
    class: 'Terminale C',
    status: 'Inscrit',
    paymentStatus: 'À jour',
    enrollmentDate: '02 Sept 2023'
  };

  const paymentHistory = [
    { id: 1, date: '10 Sept 2023', amount: '50 000 FCFA', type: 'Inscription', status: 'Payé', receipt: 'REC-001' },
    { id: 2, date: '05 Oct 2023', amount: '25 000 FCFA', type: 'Scolarité (Tranche 1)', status: 'Payé', receipt: 'REC-045' },
    { id: 3, date: '05 Nov 2023', amount: '25 000 FCFA', type: 'Scolarité (Tranche 2)', status: 'En attente', receipt: '-' },
  ];

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div className="flex items-center space-x-4">
          <button 
            onClick={() => navigate('/students')}
            className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center">
              Fiche de l'élève
              <span className="ml-3 px-3 py-1 rounded-full bg-primary/10 text-primary text-xs font-bold uppercase tracking-wider">
                {student.matricule}
              </span>
            </h1>
          </div>
        </div>
        <div className="flex space-x-3">
          <Link 
            to={`/students/${id}/edit`}
            className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center"
          >
            <Edit className="w-4 h-4 mr-2" />
            Modifier
          </Link>
          <button className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center">
            <CreditCard className="w-4 h-4 mr-2" />
            Saisir un paiement
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Profile Card */}
        <div className="space-y-6">
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="h-24 bg-gradient-to-r from-primary/80 to-secondary/80"></div>
            <div className="px-6 pb-6 relative">
              <div className="flex justify-center -mt-12 mb-4">
                <div className="w-24 h-24 rounded-full bg-white p-1 shadow-md">
                  <div className="w-full h-full rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-3xl">
                    {student.firstName.charAt(0)}{student.lastName.charAt(0)}
                  </div>
                </div>
              </div>
              <div className="text-center">
                <h2 className="text-xl font-bold text-gray-900">{student.firstName} {student.lastName}</h2>
                <p className="text-gray-500 font-medium">{student.class}</p>
                <div className="mt-3 inline-flex px-3 py-1 rounded-full bg-green-100 text-green-800 text-xs font-bold">
                  {student.status}
                </div>
              </div>

              <div className="mt-6 border-t border-gray-100 pt-6 space-y-4">
                <div className="flex items-center text-sm text-gray-600">
                  <Calendar className="w-4 h-4 mr-3 text-gray-400" />
                  Né(e) le {student.dateOfBirth}
                </div>
                <div className="flex items-center text-sm text-gray-600">
                  <MapPin className="w-4 h-4 mr-3 text-gray-400" />
                  {student.address}
                </div>
                <div className="flex items-center text-sm text-gray-600">
                  <Clock className="w-4 h-4 mr-3 text-gray-400" />
                  Inscrit(e) le {student.enrollmentDate}
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6">
            <h3 className="font-bold text-gray-900 mb-4 flex items-center">
              <Phone className="w-4 h-4 mr-2 text-gray-400" />
              Contact Parent/Tuteur
            </h3>
            <div className="space-y-3">
              <div>
                <p className="text-xs text-gray-500 uppercase font-semibold">Nom</p>
                <p className="font-medium text-gray-900">{student.parentName}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 uppercase font-semibold">Téléphone</p>
                <p className="font-medium text-primary">{student.parentPhone}</p>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Tabs and Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Quick Stats */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-center">
              <div className="w-12 h-12 bg-blue-50 text-blue-500 rounded-lg flex items-center justify-center mr-4">
                <BookOpen className="w-6 h-6" />
              </div>
              <div>
                <p className="text-sm text-gray-500 font-medium">Moyenne Générale</p>
                <p className="text-xl font-bold text-gray-900">14.5 / 20</p>
              </div>
            </div>
            <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-center">
              <div className="w-12 h-12 bg-green-50 text-green-500 rounded-lg flex items-center justify-center mr-4">
                <CreditCard className="w-6 h-6" />
              </div>
              <div>
                <p className="text-sm text-gray-500 font-medium">Statut Financier</p>
                <p className="text-xl font-bold text-green-600">{student.paymentStatus}</p>
              </div>
            </div>
          </div>

          {/* Payment History */}
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="px-6 py-5 border-b border-gray-100 flex justify-between items-center bg-gray-50">
              <h3 className="font-bold text-gray-900">Historique des paiements</h3>
              <Link to="/finances" className="text-sm text-primary font-medium hover:underline">
                Voir tout
              </Link>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-white">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Motif</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Montant</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Statut</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Reçu</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-100">
                  {paymentHistory.map((payment) => (
                    <tr key={payment.id}>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">{payment.date}</td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{payment.type}</td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{payment.amount}</td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        {payment.status === 'Payé' ? (
                          <span className="px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">Payé</span>
                        ) : (
                          <span className="px-2 py-1 text-xs font-semibold rounded-full bg-yellow-100 text-yellow-800">En attente</span>
                        )}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-primary font-medium cursor-pointer hover:underline">
                        {payment.receipt}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StudentDetail;
