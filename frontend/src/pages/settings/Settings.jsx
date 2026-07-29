import React, { useState } from 'react';
import { User, Building, Palette, CreditCard, Users, Globe, Lock, Upload, Save, CheckCircle } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import logo from '../../assets/logo.png';

const Settings = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState('profile');
  const [isSaved, setIsSaved] = useState(false);

  const tabs = [
    { id: 'profile', label: 'Mon Profil', icon: User },
    { id: 'school', label: 'Infos École', icon: Building },
    { id: 'theme', label: 'Personnalisation', icon: Palette },
    { id: 'users', label: 'Utilisateurs', icon: Users },
    { id: 'subscription', label: 'Abonnement', icon: CreditCard },
  ];

  const handleSave = (e) => {
    e.preventDefault();
    setIsSaved(true);
    setTimeout(() => setIsSaved(false), 3000);
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Paramètres</h1>
        <p className="text-gray-500 text-sm mt-1">Gérez vos informations, personnalisez l'application et gérez votre abonnement.</p>
      </div>

      <div className="flex flex-col lg:flex-row gap-8">
        {/* Sidebar Nav */}
        <div className="w-full lg:w-64 flex-shrink-0">
          <nav className="space-y-1">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`w-full flex items-center px-4 py-3 text-sm font-medium rounded-xl transition-colors ${
                    activeTab === tab.id
                      ? 'bg-primary text-white shadow-md'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  }`}
                >
                  <Icon className={`w-5 h-5 mr-3 ${activeTab === tab.id ? 'text-white' : 'text-gray-400'}`} />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Content Area */}
        <div className="flex-1 bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
          
          {/* Tab: Profile */}
          {activeTab === 'profile' && (
            <div className="p-6 md:p-8">
              <h2 className="text-xl font-bold text-gray-900 mb-6">Mon Profil</h2>
              <form onSubmit={handleSave} className="space-y-6 max-w-2xl">
                <div className="flex items-center space-x-6">
                  <div className="w-20 h-20 bg-primary/10 rounded-full flex items-center justify-center text-primary font-bold text-2xl">
                    {user?.name?.charAt(0).toUpperCase() || 'U'}
                  </div>
                  <div>
                    <button type="button" className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm">
                      Changer la photo
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Nom complet</label>
                    <input type="text" defaultValue={user?.name} className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                    <input type="email" defaultValue="admin@edupro.com" className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                  </div>
                </div>

                <div className="pt-6 border-t border-gray-100">
                  <h3 className="font-bold text-gray-900 mb-4 flex items-center">
                    <Lock className="w-5 h-5 mr-2 text-gray-400" /> Sécurité
                  </h3>
                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Mot de passe actuel</label>
                      <input type="password" placeholder="••••••••" className="block w-full max-w-md px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Nouveau mot de passe</label>
                      <input type="password" placeholder="••••••••" className="block w-full max-w-md px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                    </div>
                  </div>
                </div>
              </form>
            </div>
          )}

          {/* Tab: School Infos */}
          {activeTab === 'school' && (
            <div className="p-6 md:p-8">
              <h2 className="text-xl font-bold text-gray-900 mb-6">Informations de l'Établissement</h2>
              <form onSubmit={handleSave} className="space-y-6 max-w-2xl">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Nom de l'école</label>
                  <input type="text" defaultValue="EduCore Excellence" className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                </div>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Année Académique Courante</label>
                    <select className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm">
                      <option>2023 - 2024</option>
                      <option>2024 - 2025</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Numéro d'agrément</label>
                    <input type="text" defaultValue="MINESEC/2015/456" className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Téléphone de contact</label>
                    <input type="text" defaultValue="+237 600 00 00 00" className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Adresse</label>
                    <input type="text" defaultValue="BP 123, Quartier Administratif" className="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm" />
                  </div>
                </div>
              </form>
            </div>
          )}

          {/* Tab: Theme & Customization */}
          {activeTab === 'theme' && (
            <div className="p-6 md:p-8">
              <h2 className="text-xl font-bold text-gray-900 mb-6">Personnalisation</h2>
              <form onSubmit={handleSave} className="space-y-8 max-w-2xl">
                
                {/* Logo Upload */}
                <div>
                  <h3 className="font-bold text-gray-900 mb-2">Logo de l'école</h3>
                  <p className="text-sm text-gray-500 mb-4">Ce logo apparaîtra sur la plateforme, les reçus de paiement et les bulletins.</p>
                  
                  <div className="flex items-center space-x-6">
                    <div className="w-32 h-32 border-2 border-dashed border-gray-300 rounded-lg flex items-center justify-center bg-gray-50 overflow-hidden">
                      <img src={logo} alt="Current Logo" className="w-24 object-contain" />
                    </div>
                    <div>
                      <button type="button" className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center">
                        <Upload className="w-4 h-4 mr-2" />
                        Uploader un nouveau logo
                      </button>
                      <p className="text-xs text-gray-400 mt-2">Format PNG ou JPG. Max 2MB.</p>
                    </div>
                  </div>
                </div>

                {/* Theme Colors */}
                <div className="pt-6 border-t border-gray-100">
                  <h3 className="font-bold text-gray-900 mb-2">Thème de couleurs</h3>
                  <p className="text-sm text-gray-500 mb-4">Choisissez les couleurs principales de votre plateforme.</p>
                  
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="border-2 border-primary rounded-lg p-2 cursor-pointer relative">
                      <div className="absolute -top-2 -right-2 bg-primary text-white rounded-full p-0.5">
                        <CheckCircle className="w-4 h-4" />
                      </div>
                      <div className="h-10 bg-indigo-600 rounded mb-2"></div>
                      <p className="text-xs text-center font-medium">Indigo (Actuel)</p>
                    </div>
                    <div className="border border-gray-200 rounded-lg p-2 cursor-pointer hover:border-gray-300">
                      <div className="h-10 bg-blue-600 rounded mb-2"></div>
                      <p className="text-xs text-center font-medium">Bleu Océan</p>
                    </div>
                    <div className="border border-gray-200 rounded-lg p-2 cursor-pointer hover:border-gray-300">
                      <div className="h-10 bg-emerald-600 rounded mb-2"></div>
                      <p className="text-xs text-center font-medium">Émeraude</p>
                    </div>
                    <div className="border border-gray-200 rounded-lg p-2 cursor-pointer hover:border-gray-300">
                      <div className="h-10 bg-rose-600 rounded mb-2"></div>
                      <p className="text-xs text-center font-medium">Rose Éducation</p>
                    </div>
                  </div>
                </div>

                {/* Language */}
                <div className="pt-6 border-t border-gray-100">
                  <h3 className="font-bold text-gray-900 mb-2 flex items-center">
                    <Globe className="w-5 h-5 mr-2 text-gray-400" /> Langue par défaut
                  </h3>
                  <select className="block w-full max-w-xs px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm shadow-sm">
                    <option value="fr">Français</option>
                    <option value="en">English</option>
                  </select>
                </div>
              </form>
            </div>
          )}

          {/* Tab: Users */}
          {activeTab === 'users' && (
            <div className="p-6 md:p-8">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-xl font-bold text-gray-900">Utilisateurs de la plateforme</h2>
                <button className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm">
                  Ajouter un utilisateur
                </button>
              </div>
              <div className="bg-gray-50 p-4 text-center text-gray-500 rounded-lg border border-gray-200 border-dashed">
                <p>Fonctionnalité en cours de développement.</p>
                <p className="text-sm mt-1">Vous pourrez assigner les rôles Administrateur, Comptable, ou Enseignant ici.</p>
              </div>
            </div>
          )}

          {/* Tab: Subscription */}
          {activeTab === 'subscription' && (
            <div className="p-6 md:p-8">
              <h2 className="text-xl font-bold text-gray-900 mb-6">Abonnement & Parrainage</h2>
              
              <div className="bg-gradient-to-br from-primary to-primary-hover rounded-2xl p-6 text-white shadow-lg relative overflow-hidden mb-8">
                <div className="absolute top-0 right-0 -mt-8 -mr-8 w-32 h-32 bg-white/10 rounded-full blur-xl"></div>
                <div className="relative z-10 flex justify-between items-end">
                  <div>
                    <p className="text-primary-100 font-medium mb-1">Plan Actuel</p>
                    <h3 className="text-3xl font-bold">EduPro Premium</h3>
                    <p className="text-sm text-primary-100 mt-2">Valide jusqu'au 15 Octobre 2024</p>
                  </div>
                  <button className="bg-white text-primary px-4 py-2 rounded-lg font-bold hover:bg-gray-50 transition-colors text-sm shadow-md">
                    Renouveler
                  </button>
                </div>
              </div>

              <div>
                <h3 className="font-bold text-gray-900 mb-4">Votre programme de Parrainage</h3>
                <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
                  <p className="text-sm text-gray-600 mb-4">Partagez ce code avec d'autres écoles. Lorsqu'ils s'abonnent, vous gagnez des mois gratuits !</p>
                  
                  <div className="flex items-center space-x-4 mb-6">
                    <div className="bg-gray-100 px-4 py-3 rounded-lg border border-gray-200 font-mono font-bold text-lg tracking-widest text-gray-800">
                      REF-EDU-8492
                    </div>
                    <button className="text-primary font-medium hover:underline text-sm">Copier le code</button>
                  </div>

                  <div>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="font-medium text-gray-700">Progression vers le mois gratuit</span>
                      <span className="font-bold text-primary">2 / 3 Écoles</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div className="bg-primary h-3 rounded-full" style={{ width: '66%' }}></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Global Save Button (Footer of Content Area) */}
          {['profile', 'school', 'theme'].includes(activeTab) && (
            <div className="px-6 md:px-8 py-4 bg-gray-50 border-t border-gray-200 flex justify-end">
              <button 
                onClick={handleSave}
                className={`px-6 py-2.5 rounded-lg font-medium transition-colors shadow-sm text-sm flex items-center ${
                  isSaved ? 'bg-green-500 text-white hover:bg-green-600' : 'bg-primary text-white hover:bg-primary-hover'
                }`}
              >
                {isSaved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
                {isSaved ? 'Modifications enregistrées !' : 'Enregistrer les modifications'}
              </button>
            </div>
          )}

        </div>
      </div>
    </div>
  );
};

export default Settings;
