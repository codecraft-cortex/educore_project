import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { CheckCircle, XCircle, FileText, ArrowLeft } from 'lucide-react';
import logo from '../../assets/logo.png';

const ReceiptVerification = () => {
  const { id } = useParams(); // receipt ID from URL /verify/:id
  const [status, setStatus] = useState('loading'); // loading, valid, invalid
  const [receiptData, setReceiptData] = useState(null);

  useEffect(() => {
    // Simulate API call to verify receipt
    const verifyReceipt = setTimeout(() => {
      if (id === 'REC-001') {
        setStatus('valid');
        setReceiptData({
          ref: 'REC-001',
          date: '10 Sept 2023',
          student: 'Jean Dupont',
          class: 'Terminale C',
          amount: '50 000 FCFA',
          type: 'Inscription',
          school: 'EduCore Excellence'
        });
      } else {
        setStatus('invalid');
      }
    }, 1500);

    return () => clearTimeout(verifyReceipt);
  }, [id]);

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center items-center py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8 bg-white p-8 rounded-2xl shadow-xl border border-gray-100 relative overflow-hidden">
        {/* Decorative background element */}
        <div className="absolute top-0 right-0 -mt-4 -mr-4 w-24 h-24 bg-primary/10 rounded-full blur-xl"></div>
        
        <div className="flex flex-col items-center">
          <img src={logo} alt="EduPro Logo" className="h-12 w-auto mb-6" />
          <h2 className="text-2xl font-bold text-gray-900 text-center">
            Vérification de reçu
          </h2>
          <p className="text-gray-500 text-sm mt-1 text-center">
            Système d'authentification des documents EduPro
          </p>
        </div>

        <div className="mt-8">
          {status === 'loading' && (
            <div className="flex flex-col items-center justify-center py-8">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
              <p className="mt-4 text-gray-600 font-medium">Vérification en cours...</p>
            </div>
          )}

          {status === 'valid' && receiptData && (
            <div className="space-y-6">
              <div className="flex flex-col items-center justify-center py-4 bg-green-50 rounded-xl border border-green-100">
                <CheckCircle className="h-16 w-16 text-green-500 mb-2" />
                <h3 className="text-xl font-bold text-green-700">Reçu Authentique</h3>
              </div>

              <div className="bg-gray-50 rounded-xl p-5 border border-gray-200 space-y-3">
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">Référence</span>
                  <span className="font-bold text-gray-900">{receiptData.ref}</span>
                </div>
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">Date</span>
                  <span className="font-medium text-gray-900">{receiptData.date}</span>
                </div>
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">Élève</span>
                  <span className="font-medium text-gray-900">{receiptData.student}</span>
                </div>
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">Motif</span>
                  <span className="font-medium text-gray-900">{receiptData.type}</span>
                </div>
                <div className="flex justify-between pt-1">
                  <span className="text-gray-500 text-sm">Montant</span>
                  <span className="font-bold text-primary">{receiptData.amount}</span>
                </div>
              </div>

              <button className="w-full bg-primary text-white py-3 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex justify-center items-center">
                <FileText className="w-5 h-5 mr-2" />
                Télécharger le PDF
              </button>
            </div>
          )}

          {status === 'invalid' && (
            <div className="space-y-6">
              <div className="flex flex-col items-center justify-center py-6 bg-red-50 rounded-xl border border-red-100">
                <XCircle className="h-16 w-16 text-red-500 mb-2" />
                <h3 className="text-xl font-bold text-red-700">Reçu Invalide</h3>
                <p className="text-red-500 text-sm text-center mt-2 px-4">
                  Ce document n'a pas pu être authentifié dans notre système. Il s'agit potentiellement d'une fraude.
                </p>
              </div>
              <div className="text-center">
                <Link to="/login" className="text-primary font-medium hover:underline text-sm flex items-center justify-center">
                  <ArrowLeft className="w-4 h-4 mr-1" />
                  Retour à l'accueil
                </Link>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ReceiptVerification;
