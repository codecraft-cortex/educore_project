import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Search, CheckCircle, CreditCard, FileText } from 'lucide-react';
import { addOfflineAction } from '../../services/db';

const mockStudents = [
  { id: '1', matricule: 'MAT-23-01', name: 'Jean Dupont', class: 'Terminale C' },
  { id: '2', matricule: 'MAT-23-02', name: 'Marie Curie', class: 'Terminale D' },
];

const PaymentForm = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [studentSearch, setStudentSearch] = useState('');
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  
  const [formData, setFormData] = useState({
    feeType: 'Inscription',
    amount: '',
    paymentMethod: 'Espèces',
    reference: '',
    notes: ''
  });

  const [isSuccess, setIsSuccess] = useState(false);

  const handleSearch = () => {
    const student = mockStudents.find(s => 
      s.matricule.toLowerCase() === studentSearch.toLowerCase() || 
      s.name.toLowerCase().includes(studentSearch.toLowerCase())
    );
    if (student) {
      setSelectedStudent(student);
      setStep(2);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    
    const payload = { 
      studentId: selectedStudent.id, 
      studentName: selectedStudent.name, 
      ...formData 
    };

    if (!navigator.onLine) {
      await addOfflineAction('CREATE_PAYMENT', payload);
    } else {
      // Simulation API call
      await new Promise(resolve => setTimeout(resolve, 1000));
    }

    setIsSubmitting(false);
    setIsSuccess(true);
  };

  if (isSuccess) {
    return (
      <div className="max-w-2xl mx-auto mt-10">
        <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-8 text-center space-y-6">
          <div className="w-20 h-20 bg-green-100 text-green-500 rounded-full flex items-center justify-center mx-auto mb-6">
            <CheckCircle className="w-10 h-10" />
          </div>
          <h2 className="text-3xl font-bold text-gray-900">Paiement Enregistré !</h2>
          <p className="text-gray-500 text-lg">
            Le paiement de <strong>{formData.amount} FCFA</strong> pour <strong>{formData.studentName.split(' -')[0]}</strong> a bien été enregistré.
          </p>
          <div className="p-4 bg-gray-50 rounded-lg border border-gray-200 inline-block text-left">
            <p className="text-sm text-gray-600"><span className="font-semibold w-24 inline-block">Référence :</span> TRX-2023-089</p>
            <p className="text-sm text-gray-600"><span className="font-semibold w-24 inline-block">Motif :</span> {formData.feeType}</p>
            <p className="text-sm text-gray-600"><span className="font-semibold w-24 inline-block">Méthode :</span> {formData.paymentMethod}</p>
          </div>
          <div className="pt-6 flex flex-col sm:flex-row justify-center gap-4">
            <button 
              className="bg-primary text-white px-6 py-3 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex items-center justify-center"
              onClick={() => {}}
            >
              <FileText className="w-5 h-5 mr-2" />
              Télécharger le reçu PDF
            </button>
            <button 
              className="bg-white border border-gray-300 text-gray-700 px-6 py-3 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm"
              onClick={() => navigate('/finances')}
            >
              Retour aux finances
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      {/* Header */}
      <div className="flex items-center space-x-4">
        <button 
          onClick={() => navigate('/finances')}
          className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Saisir un paiement</h1>
          <p className="text-gray-500 text-sm mt-1">
            Enregistrez un nouvel encaissement pour un élève.
          </p>
        </div>
      </div>

      <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
        {/* Progress Bar */}
        <div className="flex items-center border-b border-gray-100">
          <div className={`flex-1 py-4 text-center font-medium text-sm ${step === 1 ? 'text-primary border-b-2 border-primary bg-primary/5' : 'text-gray-500 bg-gray-50 cursor-pointer hover:bg-gray-100'}`} onClick={() => setStep(1)}>
            1. Sélection de l'élève
          </div>
          <div className={`flex-1 py-4 text-center font-medium text-sm ${step === 2 ? 'text-primary border-b-2 border-primary bg-primary/5' : 'text-gray-400 bg-gray-50'}`}>
            2. Détails du paiement
          </div>
        </div>

        <div className="p-6 md:p-8">
          {step === 1 && (
            <div className="space-y-6">
              <label className="block text-sm font-medium text-gray-700">Rechercher un élève</label>
              <div className="flex space-x-3">
                <div className="relative flex-1">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <Search className="h-5 w-5 text-gray-400" />
                  </div>
                  <input
                    type="text"
                    className="block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary text-base shadow-sm"
                    placeholder="Nom, Prénom ou Matricule..."
                    value={studentSearch}
                    onChange={(e) => setStudentSearch(e.target.value)}
                  />
                </div>
                <button 
                  onClick={handleSearch}
                  className="bg-primary text-white px-6 py-3 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm"
                >
                  Rechercher
                </button>
              </div>
              
              {/* Simulation résultat rapide */}
              <div className="mt-6 border border-gray-200 rounded-lg p-4 bg-gray-50">
                <p className="text-sm text-gray-500 mb-2">Résultat suggéré :</p>
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold">JD</div>
                    <div>
                      <p className="font-bold text-gray-900">Jean Dupont</p>
                      <p className="text-sm text-gray-500">MAT-2023-001 • Terminale C</p>
                    </div>
                  </div>
                  <button 
                    onClick={handleSearch}
                    className="text-primary font-medium text-sm hover:underline"
                  >
                    Sélectionner
                  </button>
                </div>
              </div>
            </div>
          )}

          {step === 2 && (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="bg-primary/5 border border-primary/20 rounded-lg p-4 mb-6">
                <p className="text-sm text-primary font-medium">Élève sélectionné</p>
                <p className="font-bold text-gray-900 text-lg">{formData.studentName}</p>
                <button 
                  type="button" 
                  className="text-sm text-gray-500 underline mt-1"
                  onClick={() => setStep(1)}
                >
                  Changer d'élève
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Motif / Type de frais</label>
                  <select
                    name="feeType"
                    value={formData.feeType}
                    onChange={handleChange}
                    required
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                  >
                    <option value="">Sélectionner un motif</option>
                    <option value="Inscription">Inscription</option>
                    <option value="Scolarité (Tranche 1)">Scolarité (Tranche 1)</option>
                    <option value="Scolarité (Tranche 2)">Scolarité (Tranche 2)</option>
                    <option value="Frais d'examen">Frais d'examen</option>
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Montant (FCFA)</label>
                  <div className="relative">
                    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                      <CreditCard className="h-4 w-4 text-gray-400" />
                    </div>
                    <input
                      type="number"
                      name="amount"
                      value={formData.amount}
                      onChange={handleChange}
                      required
                      min="0"
                      className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                      placeholder="Ex: 50000"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Méthode de paiement</label>
                  <select
                    name="paymentMethod"
                    value={formData.paymentMethod}
                    onChange={handleChange}
                    required
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                  >
                    <option value="Espèces">Espèces</option>
                    <option value="Mobile Money">Mobile Money (Orange/MTN)</option>
                    <option value="Virement Bancaire">Virement Bancaire</option>
                    <option value="Chèque">Chèque</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Référence (Optionnel)</label>
                  <input
                    type="text"
                    name="reference"
                    value={formData.reference}
                    onChange={handleChange}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                    placeholder="N° Transaction MoMo, etc."
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Notes / Commentaires</label>
                <textarea
                  name="notes"
                  value={formData.notes}
                  onChange={handleChange}
                  rows="3"
                  className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm"
                  placeholder="Informations additionnelles..."
                ></textarea>
              </div>

              <div className="pt-4 flex justify-end">
                <button 
                  type="submit"
                  className="bg-primary text-white px-6 py-2.5 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex items-center text-sm"
                >
                  <Save className="w-4 h-4 mr-2" />
                  Enregistrer le paiement
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};

export default PaymentForm;
