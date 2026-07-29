import React, { useState } from 'react';
import {
  Building2, Users, CreditCard, TrendingUp, TrendingDown, Activity,
  Plus, Eye, Bell, RefreshCw, Server, Database, Zap, CheckCircle,
  AlertCircle, Clock, Download, ArrowUpRight
} from 'lucide-react';
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, ResponsiveContainer, Legend
} from 'recharts';

// ─── Mock Data ─────────────────────────────────────────────────────────────

const revenueData = [
  { mois: 'Jan', revenus: 1950000 },
  { mois: 'Fév', revenus: 2100000 },
  { mois: 'Mar', revenus: 2350000 },
  { mois: 'Avr', revenus: 1850000 },
  { mois: 'Mai', revenus: 2450000 },
  { mois: 'Juin', revenus: 2450000 },
];

const planData = [
  { name: 'Premium', value: 2450000, color: '#6366f1' },
  { name: 'Standard', value: 1350000, color: '#3b82f6' },
  { name: 'Basique', value: 450000, color: '#10b981' },
];

const subStatusData = [
  { name: 'Actifs', value: 142, color: '#10b981' },
  { name: 'Expirés', value: 8, color: '#ef4444' },
  { name: 'En attente', value: 6, color: '#f59e0b' },
];

const topSchools = [
  { rank: 1, name: 'Lycée Bilingue de Yaoundé', city: 'Yaoundé', plan: 'Premium', revenue: '650,000 FCFA' },
  { rank: 2, name: 'Collège Sainte Marie', city: 'Douala', plan: 'Premium', revenue: '450,000 FCFA' },
  { rank: 3, name: 'École La Confiance', city: 'Bafoussam', plan: 'Standard', revenue: '320,000 FCFA' },
  { rank: 4, name: 'Institut Horizon', city: 'Garoua', plan: 'Standard', revenue: '280,000 FCFA' },
  { rank: 5, name: 'Collège Les Champions', city: 'Bamenda', plan: 'Basique', revenue: '200,000 FCFA' },
];

const recentSchools = [
  { name: 'Lycée Bilingue de Yaoundé', subdomain: 'lycee-bilingue-yaounde.edusaas.cm', city: 'Yaoundé', plan: 'Premium', status: 'Actif', date: '07/07/2024' },
  { name: 'Collège Sainte Marie', subdomain: 'college-sainte-marie.edusaas.cm', city: 'Douala', plan: 'Standard', status: 'Actif', date: '06/07/2024' },
  { name: 'École La Confiance', subdomain: 'ecole-la-confiance.edusaas.cm', city: 'Bafoussam', plan: 'Standard', status: 'En attente', date: '05/07/2024' },
  { name: 'Institut Horizon', subdomain: 'institut-horizon.edusaas.cm', city: 'Garoua', plan: 'Premium', status: 'Expiré', date: '03/07/2024' },
  { name: 'Collège Les Champions', subdomain: 'college-champions.edusaas.cm', city: 'Bamenda', plan: 'Standard', status: 'Actif', date: '02/07/2024' },
];

const recentActivity = [
  { icon: Building2, color: 'bg-purple-500', text: 'Lycée Bilingue de Yaoundé', sub: 'Nouvel abonnement souscrit', time: 'Il y a 2 min' },
  { icon: CreditCard, color: 'bg-blue-500', text: 'Collège Sainte Marie', sub: 'Paiement reçu · 150,000 FCFA', time: 'Il y a 5 min' },
  { icon: Users, color: 'bg-green-500', text: 'École La Confiance', sub: 'Nouvel utilisateur créé', time: 'Il y a 10 min' },
  { icon: AlertCircle, color: 'bg-red-500', text: 'Institut Horizon', sub: 'Abonnement expiré', time: 'Il y a 15 min' },
];

// ─── Components ────────────────────────────────────────────────────────────

const KPICard = ({ icon: Icon, label, value, sub, trend, color, sparkline }) => (
  <div className="glass-card p-5 flex flex-col justify-between hover:-translate-y-1 transition-all duration-300 relative overflow-hidden group">
    <div className="flex items-center justify-between mb-4 z-10">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color} shadow-lg shadow-black/20`}>
        <Icon className="w-5 h-5 text-white" />
      </div>
      {trend !== undefined && (
        <span className={`flex items-center text-xs font-bold px-2 py-0.5 rounded-full backdrop-blur-md ${trend >= 0 ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-400 border border-rose-500/30'}`}>
          {trend >= 0 ? <TrendingUp className="w-3 h-3 mr-1" /> : <TrendingDown className="w-3 h-3 mr-1" />}
          {Math.abs(trend)}%
        </span>
      )}
    </div>
    <div className="z-10">
      <p className="text-slate-400 text-xs font-medium mb-1">{label}</p>
      <p className="text-slate-50 text-2xl font-black tracking-tight">{value}</p>
      <p className="text-slate-400 text-xs mt-1 font-medium">{sub}</p>
    </div>
    {/* Mini sparkline */}
    {sparkline && (
      <div className="mt-3 h-10 z-10">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={sparkline}>
            <Area type="monotone" dataKey="v" stroke="#2563EB" fill="rgba(37, 99, 235, 0.15)" strokeWidth={2} dot={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    )}
  </div>
);

const StatusBadge = ({ status }) => {
  const map = {
    'Actif':      'bg-green-500/10 text-green-400 border border-green-500/20',
    'Expiré':     'bg-red-500/10 text-red-400 border border-red-500/20',
    'En attente': 'bg-amber-500/10 text-amber-400 border border-amber-500/20',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-bold ${map[status] || 'bg-gray-500/10 text-gray-400'}`}>
      {status}
    </span>
  );
};

const PlanBadge = ({ plan }) => {
  const map = {
    'Premium':  'bg-purple-500/20 text-purple-300',
    'Standard': 'bg-blue-500/20 text-blue-300',
    'Basique':  'bg-gray-500/20 text-gray-300',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-bold ${map[plan] || ''}`}>
      {plan}
    </span>
  );
};

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-[#1E2129] border border-white/10 rounded-lg px-4 py-3 shadow-xl text-sm">
        <p className="text-gray-400 mb-1">{label}</p>
        <p className="text-white font-bold">{(payload[0].value / 1000000).toFixed(2)}M FCFA</p>
      </div>
    );
  }
  return null;
};

// ─── Main Dashboard ────────────────────────────────────────────────────────

const SuperAdminHome = () => {
  const [revenuePeriod, setRevenuePeriod] = useState('6 derniers mois');

  const sparkData = [
    [{ v: 1.9 }, { v: 2.1 }, { v: 2.35 }, { v: 1.85 }, { v: 2.45 }, { v: 2.45 }],
    [{ v: 3.0 }, { v: 3.1 }, { v: 3.3 }, { v: 3.2 }, { v: 3.25 }, { v: 3.3 }],
    [{ v: 130 }, { v: 135 }, { v: 138 }, { v: 140 }, { v: 142 }, { v: 142 }],
    [{ v: 140 }, { v: 148 }, { v: 152 }, { v: 150 }, { v: 154 }, { v: 156 }],
    [{ v: 88 }, { v: 90 }, { v: 91 }, { v: 90 }, { v: 91 }, { v: 91 }],
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Bienvenue, Super Admin 👋</h1>
          <p className="text-gray-400 text-sm mt-1">Plateforme de gestion des établissements scolaires EduCore</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-[#16191F] border border-white/5 rounded-lg px-3 py-2 text-sm text-gray-300">
            <Clock className="w-4 h-4 text-gray-500" />
            07 Juillet 2024
          </div>
          <button className="flex items-center gap-2 bg-primary hover:bg-primary/90 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-lg shadow-primary/25">
            <Download className="w-4 h-4" />
            Exporter rapport
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <KPICard icon={Building2} label="Établissements" value="156" sub="+12 ce mois" trend={8} color="bg-primary" sparkline={sparkData[3]} />
        <KPICard icon={Users} label="Utilisateurs" value="3,248" sub="+98 ce mois" trend={3} color="bg-blue-600" sparkline={sparkData[1]} />
        <KPICard icon={CheckCircle} label="Abonnements actifs" value="142" sub="91.02% taux d'activation" trend={6} color="bg-green-600" sparkline={sparkData[2]} />
        <KPICard icon={TrendingUp} label="Revenus (mois)" value="4,250,000" sub="FCFA · +15% vs mois dernier" trend={15} color="bg-amber-600" sparkline={sparkData[0]} />
        <KPICard icon={Activity} label="Taux d'activation" value="91.02%" sub="+7% ce mois" trend={7} color="bg-purple-600" sparkline={sparkData[4]} />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Revenue Area Chart */}
        <div className="lg:col-span-1 bg-[#16191F] border border-white/5 rounded-2xl p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-white font-bold">Évolution des revenus</h2>
            <select
              value={revenuePeriod}
              onChange={(e) => setRevenuePeriod(e.target.value)}
              className="bg-white/5 border border-white/10 text-gray-300 text-xs rounded-lg px-3 py-1.5 focus:outline-none focus:border-primary/50"
            >
              <option>6 derniers mois</option>
              <option>3 derniers mois</option>
              <option>Cette année</option>
            </select>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={revenueData}>
              <defs>
                <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="mois" stroke="#4b5563" tick={{ fill: '#9ca3af', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis stroke="#4b5563" tick={{ fill: '#9ca3af', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => `${(v / 1000000).toFixed(1)}M`} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="revenus" stroke="#6366f1" fill="url(#revGrad)" strokeWidth={2} dot={{ fill: '#6366f1', r: 4 }} activeDot={{ r: 6 }} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Subscription Donut */}
        <div className="bg-[#16191F] border border-white/5 rounded-2xl p-6">
          <h2 className="text-white font-bold mb-6">Répartition des abonnements</h2>
          <div className="flex items-center justify-center">
            <ResponsiveContainer width="100%" height={160}>
              <PieChart>
                <Pie data={subStatusData} cx="50%" cy="50%" innerRadius={45} outerRadius={70} dataKey="value" strokeWidth={2} stroke="#16191F">
                  {subStatusData.map((entry, i) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(v, n) => [v, n]} contentStyle={{ background: '#1E2129', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#fff' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 space-y-2">
            {subStatusData.map((item) => (
              <div key={item.name} className="flex items-center justify-between text-sm">
                <div className="flex items-center">
                  <span className="w-2.5 h-2.5 rounded-full mr-2" style={{ background: item.color }}></span>
                  <span className="text-gray-400">{item.name}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-white">{item.value}</span>
                  <span className="text-gray-500 text-xs">({Math.round(item.value / 156 * 100)}%)</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Revenue by Plan Bar Chart */}
        <div className="bg-[#16191F] border border-white/5 rounded-2xl p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-white font-bold">Revenus par plan</h2>
            <select className="bg-white/5 border border-white/10 text-gray-300 text-xs rounded-lg px-3 py-1.5 focus:outline-none">
              <option>Ce mois</option>
              <option>Ce trimestre</option>
            </select>
          </div>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={planData} barSize={40}>
              <XAxis dataKey="name" stroke="#4b5563" tick={{ fill: '#9ca3af', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis hide />
              <Tooltip formatter={(v) => [`${(v / 1000000).toFixed(2)}M FCFA`]} contentStyle={{ background: '#1E2129', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, color: '#fff' }} />
              <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                {planData.map((entry, i) => (
                  <Cell key={i} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Bottom Section: Schools Table + Right Column */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        
        {/* Schools Table */}
        <div className="xl:col-span-2 bg-[#16191F] border border-white/5 rounded-2xl overflow-hidden">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center p-5 border-b border-white/5 gap-4">
            <h2 className="text-white font-bold">Établissements récents</h2>
            <div className="flex items-center gap-3">
              <div className="relative">
                <input
                  type="text"
                  placeholder="Rechercher..."
                  className="bg-white/5 border border-white/10 rounded-lg pl-3 pr-4 py-1.5 text-sm text-gray-300 placeholder-gray-600 focus:outline-none w-44"
                />
              </div>
              <button className="flex items-center gap-1.5 bg-primary hover:bg-primary/90 text-white text-xs font-bold px-3 py-2 rounded-lg transition-colors">
                <Plus className="w-3.5 h-3.5" /> Ajouter
              </button>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-white/5">
                  <th className="px-5 py-3 text-left text-xs text-gray-500 font-medium uppercase tracking-wider">Établissement</th>
                  <th className="px-4 py-3 text-left text-xs text-gray-500 font-medium uppercase tracking-wider hidden lg:table-cell">Ville</th>
                  <th className="px-4 py-3 text-left text-xs text-gray-500 font-medium uppercase tracking-wider">Abonnement</th>
                  <th className="px-4 py-3 text-left text-xs text-gray-500 font-medium uppercase tracking-wider">Statut</th>
                  <th className="px-4 py-3 text-left text-xs text-gray-500 font-medium uppercase tracking-wider hidden md:table-cell">Date</th>
                  <th className="px-4 py-3 text-right text-xs text-gray-500 font-medium uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {recentSchools.map((school, i) => (
                  <tr key={i} className="hover:bg-white/2 transition-colors">
                    <td className="px-5 py-3.5">
                      <div className="flex items-center">
                        <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center text-primary font-bold text-xs mr-3 flex-shrink-0">
                          {school.name.charAt(0)}
                        </div>
                        <div>
                          <p className="text-white text-sm font-medium">{school.name}</p>
                          <p className="text-gray-500 text-xs hidden sm:block">{school.subdomain}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-gray-400 text-sm hidden lg:table-cell">{school.city}</td>
                    <td className="px-4 py-3.5"><PlanBadge plan={school.plan} /></td>
                    <td className="px-4 py-3.5"><StatusBadge status={school.status} /></td>
                    <td className="px-4 py-3.5 text-gray-500 text-sm hidden md:table-cell">{school.date}</td>
                    <td className="px-4 py-3.5 text-right">
                      <button className="p-1.5 text-gray-500 hover:text-white hover:bg-white/10 rounded-lg transition-colors">
                        <Eye className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="px-5 py-3 border-t border-white/5 flex justify-between items-center">
            <p className="text-gray-500 text-xs">Affichage 1-5 sur 156 établissements</p>
            <button className="text-primary hover:text-primary/80 text-xs font-bold flex items-center gap-1">
              Voir tout <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Right Column */}
        <div className="space-y-6">
          
          {/* Quick Actions */}
          <div className="bg-[#16191F] border border-white/5 rounded-2xl p-5">
            <h2 className="text-white font-bold mb-4">Actions rapides</h2>
            <div className="space-y-2">
              {[
                { label: 'Ajouter un établissement', icon: Building2, color: 'text-primary' },
                { label: 'Créer un utilisateur', icon: Users, color: 'text-blue-400' },
                { label: 'Envoyer une notification', icon: Bell, color: 'text-amber-400' },
                { label: 'Forcer un backup', icon: Database, color: 'text-green-400' },
              ].map((action) => (
                <button key={action.label} className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-white/5 text-gray-300 hover:text-white transition-colors text-sm font-medium text-left group">
                  <action.icon className={`w-4 h-4 ${action.color} flex-shrink-0`} />
                  {action.label}
                </button>
              ))}
            </div>
          </div>

          {/* Live Activity */}
          <div className="bg-[#16191F] border border-white/5 rounded-2xl p-5">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-white font-bold">Activité en temps réel</h2>
              <span className="flex items-center gap-1 text-green-400 text-xs font-bold">
                <span className="w-1.5 h-1.5 bg-green-400 rounded-full animate-pulse"></span>
                Live
              </span>
            </div>
            <div className="space-y-4">
              {recentActivity.map((act, i) => (
                <div key={i} className="flex items-start gap-3">
                  <div className={`w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 ${act.color}`}>
                    <act.icon className="w-3.5 h-3.5 text-white" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-white text-xs font-bold">{act.text}</p>
                    <p className="text-gray-500 text-xs">{act.sub}</p>
                    <p className="text-gray-600 text-[10px] mt-0.5">{act.time}</p>
                  </div>
                </div>
              ))}
            </div>
            <button className="mt-4 text-primary hover:text-primary/80 text-xs font-bold flex items-center gap-1">
              Voir toutes les activités <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* System Info */}
          <div className="bg-[#16191F] border border-white/5 rounded-2xl p-5">
            <h2 className="text-white font-bold mb-4">Informations système</h2>
            <div className="space-y-3 text-sm">
              {[
                { label: 'Version plateforme', value: 'v1.0.0' },
                { label: 'Serveur', value: 'VPS-EDUCORE-01' },
                { label: 'Base de données', value: 'PostgreSQL 15' },
                { label: 'Uptime', value: '99.9%' },
                { label: 'Sauvegarde', value: '07 Juil · 02:00' },
              ].map((info) => (
                <div key={info.label} className="flex justify-between items-center">
                  <span className="text-gray-500">{info.label}</span>
                  <span className="text-gray-200 font-medium text-xs">{info.value}</span>
                </div>
              ))}
              <div className="pt-2 border-t border-white/5">
                <div className="flex justify-between items-center mb-1">
                  <span className="text-gray-500">Espace disque</span>
                  <span className="text-gray-200 font-medium text-xs">45% · 45/100 GB</span>
                </div>
                <div className="w-full bg-white/10 rounded-full h-1.5">
                  <div className="bg-primary h-1.5 rounded-full" style={{ width: '45%' }}></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Top Schools + Totals */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Schools by Revenue */}
        <div className="bg-[#16191F] border border-white/5 rounded-2xl p-5">
          <h2 className="text-white font-bold mb-4">Top établissements (par revenus)</h2>
          <div className="space-y-3">
            {topSchools.map((school) => (
              <div key={school.rank} className="flex items-center gap-4">
                <span className="text-gray-600 font-bold w-4 text-sm">{school.rank}</span>
                <div className="flex-1 min-w-0">
                  <p className="text-white text-sm font-medium truncate">{school.name}</p>
                  <p className="text-gray-500 text-xs">{school.city}</p>
                </div>
                <PlanBadge plan={school.plan} />
                <span className="text-green-400 font-bold text-sm text-right">{school.revenue}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Bottom Stats */}
        <div className="grid grid-cols-2 gap-4">
          {[
            { label: 'Revenus totaux (tous temps)', value: '18,650,000 FCFA', icon: TrendingUp, color: 'bg-blue-600' },
            { label: 'Commissions (20%)', value: '3,730,000 FCFA', icon: Zap, color: 'bg-amber-600' },
            { label: 'Nouveaux établissements (mois)', value: '12 écoles', icon: Building2, color: 'bg-green-600' },
            { label: 'Tickets en attente', value: '8 tickets', icon: Activity, color: 'bg-red-600' },
          ].map((stat) => (
            <div key={stat.label} className="bg-[#16191F] border border-white/5 rounded-2xl p-5 flex flex-col justify-between">
              <div className={`w-10 h-10 rounded-xl ${stat.color} flex items-center justify-center mb-4`}>
                <stat.icon className="w-5 h-5 text-white" />
              </div>
              <div>
                <p className="text-gray-400 text-xs mb-1">{stat.label}</p>
                <p className="text-white font-bold text-base">{stat.value}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default SuperAdminHome;
