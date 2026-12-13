import Select from '../../components/Select';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  User,
  Building,
  CreditCard,
  Users,
  Lock,
  Save,
  CheckCircle,
  Plus,
  GraduationCap,
  BookOpen,
  ImagePlus,
  Trash2,
  Wallet,
  CalendarClock,
  Info,
  Shield,
  Key,
  Mail,
  Phone,
  Sparkles,
  Award,
  Palette,
  Check,
  Copy,
  Search,
  AlertCircle,
  Settings as SettingsIcon,
  HelpCircle,
  Unlock,
  Sliders,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import {
  fetchSchoolUsers,
  createSchoolUser,
  updateSchoolUser,
  removeSchoolUser,
  setSchoolUserPassword,
  updateMyProfile,
  changeMyPassword,
} from '../../services/authService';
import {
  fetchSchoolProfile,
  fetchSubscription,
  fetchReferralStatus,
  applyReferralCode,
} from '../../services/dashboardService';
import { checkoutSubscription } from '../../services/authService';
import api from '../../services/api';
import ClassStructureSettings from './ClassStructureSettings';
import SubjectStructureSettings from './SubjectStructureSettings';
import AcademicYearPicker from './AcademicYearPicker';
import PeriodesSettings from './PeriodesSettings';
import PricingSelector from '../../components/PricingSelector';
import FeeTypesSettings from './FeeTypesSettings';
import YearRolloverSettings from './YearRolloverSettings';

const ROLE_KEYS = ['admin', 'accountant', 'teacher', 'surveillant', 'readonly'];

const VALID_TABS = new Set(['profile', 'school', 'classes', 'subjects', 'users', 'finances', 'rollover', 'subscription']);

const Settings = () => {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const { user, updateUser, activeSchool, activeRole, effectiveRole, selectSchool } = useAuth();
  const tabFromQuery = searchParams.get('tab');
  const [activeTab, setActiveTab] = useState(
    VALID_TABS.has(tabFromQuery) ? tabFromQuery : 'profile',
  );

  useEffect(() => {
    if (VALID_TABS.has(tabFromQuery)) setActiveTab(tabFromQuery);
  }, [tabFromQuery]);

  const [isSaved, setIsSaved] = useState(false);
  const [error, setError] = useState('');

  const [profile, setProfile] = useState({
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
  });
  const [passwords, setPasswords] = useState({
    old_password: '',
    new_password: '',
    new_password2: '',
  });

  const [school, setSchool] = useState(null);
  const [schoolForm, setSchoolForm] = useState({
    name: '',
    city: '',
    country: '',
    phone: '',
    email: '',
    current_year: '',
    mode_paie: 'fixe',
    mode_bulletin: 'trimestriel',
    seuil_admission: '10',
    theme_color: '#1B4FD8',
    theme_color_secondary: '#10B981',
    motto: '',
    honor_roll_template: 'prestige_royal',
    honor_roll_seal: 'gold_seal',
  });

  const [users, setUsers] = useState([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [userSearch, setUserSearch] = useState('');
  const [showAddUser, setShowAddUser] = useState(false);
  const [pwdResetUser, setPwdResetUser] = useState(null);
  const [pwdResetForm, setPwdResetForm] = useState({ password: '', password2: '' });
  const [pwdResetBusy, setPwdResetBusy] = useState(false);
  const [newUser, setNewUser] = useState({
    username: '',
    email: '',
    first_name: '',
    last_name: '',
    role: 'teacher',
    password: '',
    password2: '',
  });

  const [subscription, setSubscription] = useState(null);
  const [referralInfo, setReferralInfo] = useState(null);
  const [applyCode, setApplyCode] = useState('');
  const [applyBusy, setApplyBusy] = useState(false);
  const [applyMsg, setApplyMsg] = useState('');
  const [applyError, setApplyError] = useState('');
  const [renewOffer, setRenewOffer] = useState('classic');
  const monthsFromQuery = Number(searchParams.get('months'));
  const [renewMonths, setRenewMonths] = useState(
    [1, 3, 6, 9, 12].includes(monthsFromQuery) ? monthsFromQuery : 3,
  );
  const [renewBusy, setRenewBusy] = useState(false);
  const [renewError, setRenewError] = useState('');
  const [renewMsg, setRenewMsg] = useState('');
  const [renewNotice, setRenewNotice] = useState('');
  const [referralCopied, setReferralCopied] = useState(false);
  // Clé d'idempotence du checkout en cours
  const renewIdemRef = useRef(null);
  const [logoBusy, setLogoBusy] = useState(false);
  const logoInputRef = useRef(null);

  const roleLabel = (role) => t(`roles.${role}`, { defaultValue: role });
  const roleHint = (role) => t(`roles.${role}Hint`, { defaultValue: '' });

  const isFirstSub = Boolean(
    subscription?.renewal_info?.is_first_payment
    && !subscription?.renewal_info?.has_used_trial,
  );

  const promoPlan = subscription?.renewal_info?.available_plans?.classic_12;
  const annualPromoEligible = Boolean(school?.has_referral_bonus);
  const annualPromoPrice = annualPromoEligible
    ? (promoPlan?.price ?? school?.referral_progress?.annual_promo_price ?? 70_000)
    : null;

  useEffect(() => {
    const months = Number(searchParams.get('months'));
    if ([1, 3, 6, 9, 12].includes(months)) {
      setRenewMonths(months);
    }
    if (
      searchParams.get('promo') === '1'
      || searchParams.get('bonus') === '1'
    ) {
      setRenewMonths(12);
    }
  }, [searchParams]);

  const handleRenewCheckout = async () => {
    setRenewError('');
    setRenewBusy(true);
    try {
      if (!renewIdemRef.current) {
        renewIdemRef.current =
          (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`);
      }
      const data = await checkoutSubscription({
        plan: renewOffer,
        duration_months: renewMonths,
        currency: 'XAF',
        idempotency_key: renewIdemRef.current,
      });
      if (data?.already_complete) {
        renewIdemRef.current = null;
        setRenewMsg(
          data.message || t('settings.renewAlreadyComplete', 'Abonnement déjà actif.'),
        );
        try {
          const sub = await fetchSubscription();
          setSubscription(sub.subscription || sub);
        } catch { /* silencieux */ }
        return;
      }
      if (data?.authorization_url) {
        renewIdemRef.current = null;
        if (data?.resumed) {
          setRenewNotice(
            t('settings.renewResumed', {
              default: 'Paiement en cours repris : votre demande précédente est toujours active, aucun nouveau débit n\'a été créé.',
            }),
          );
          window.setTimeout(() => {
            window.location.href = data.authorization_url;
          }, 1800);
          return;
        }
        window.location.href = data.authorization_url;
        return;
      }
      setRenewError(t('settings.renewFailed'));
    } catch (err) {
      setRenewError(err?.response?.data?.error || t('settings.renewFailed'));
    } finally {
      setRenewBusy(false);
    }
  };

  const handleApplyReferral = async (e) => {
    e.preventDefault();
    const code = applyCode.trim().toUpperCase();
    if (code.length < 6) return;
    setApplyBusy(true);
    setApplyError('');
    setApplyMsg('');
    try {
      const data = await applyReferralCode(code);
      setApplyMsg(data.message || t('settings.applyReferralSuccess'));
      setApplyCode('');
      const [s, ref] = await Promise.all([
        fetchSchoolProfile(),
        fetchReferralStatus(),
      ]);
      setSchool(s);
      setReferralInfo(ref);
    } catch (err) {
      setApplyError(
        err?.response?.data?.error
        || err?.response?.data?.referral_code?.[0]
        || t('settings.applyReferralFailed'),
      );
    } finally {
      setApplyBusy(false);
    }
  };

  const copyReferralCode = async () => {
    if (!school?.referral_code) return;
    try {
      await navigator.clipboard.writeText(school.referral_code);
      setReferralCopied(true);
      setTimeout(() => setReferralCopied(false), 2000);
    } catch {
      /* ignore */
    }
  };

  const tabs = useMemo(() => [
    { id: 'profile', label: t('settings.tabProfile'), icon: User, color: 'text-blue-600 bg-blue-50' },
    { id: 'school', label: t('settings.tabSchool'), icon: Building, color: 'text-indigo-600 bg-indigo-50' },
    { id: 'classes', label: t('settings.tabClasses'), icon: GraduationCap, color: 'text-emerald-600 bg-emerald-50' },
    { id: 'subjects', label: t('settings.tabSubjects'), icon: BookOpen, color: 'text-violet-600 bg-violet-50' },
    { id: 'users', label: t('settings.tabUsers'), icon: Users, color: 'text-amber-600 bg-amber-50' },
    { id: 'finances', label: t('settings.tabFinances'), icon: Wallet, color: 'text-cyan-600 bg-cyan-50' },
    { id: 'rollover', label: t('settings.tabRollover'), icon: CalendarClock, color: 'text-rose-600 bg-rose-50' },
    { id: 'subscription', label: t('settings.tabSubscription'), icon: CreditCard, color: 'text-teal-600 bg-teal-50' },
  ], [t]);

  useEffect(() => {
    const tab = searchParams.get('tab');
    if (VALID_TABS.has(tab)) setActiveTab(tab);
  }, [searchParams]);

  useEffect(() => {
    if (user) {
      setProfile({
        first_name: user.first_name || '',
        last_name: user.last_name || '',
        email: user.email || '',
        phone: user.phone || '',
      });
    }
  }, [user]);

  useEffect(() => {
    if (activeTab === 'school' || activeTab === 'subscription') {
      fetchSchoolProfile()
        .then((s) => {
          setSchool(s);
          setSchoolForm({
            name: s.name || '',
            city: s.city || '',
            country: s.country || '',
            phone: s.phone || '',
            email: s.email || '',
            current_year: s.current_year || '',
            mode_paie: s.mode_paie || 'fixe',
            mode_bulletin: s.mode_bulletin || 'trimestriel',
            seuil_admission: s.seuil_admission != null ? String(s.seuil_admission) : '10',
            theme_color: s.theme_color || '#1B4FD8',
            theme_color_secondary: s.theme_color_secondary || '#10B981',
            motto: s.motto || '',
            honor_roll_template: s.honor_roll_template || 'prestige_royal',
            honor_roll_seal: s.honor_roll_seal || 'gold_seal',
          });
        })
        .catch(() => {});
    }
    if (activeTab === 'subscription') {
      fetchSubscription()
        .then((d) => setSubscription(d.subscription || d))
        .catch(() => setSubscription(null));
      fetchReferralStatus()
        .then(setReferralInfo)
        .catch(() => setReferralInfo(null));
    }
    if (activeTab === 'users') {
      setUsersLoading(true);
      fetchSchoolUsers()
        .then(setUsers)
        .catch(() => setUsers([]))
        .finally(() => setUsersLoading(false));
    }
  }, [activeTab]);

  const flashSaved = () => {
    setIsSaved(true);
    setTimeout(() => setIsSaved(false), 3000);
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const updated = await updateMyProfile(profile);
      updateUser(updated);
      if (passwords.old_password && passwords.new_password) {
        await changeMyPassword(passwords);
        setPasswords({ old_password: '', new_password: '', new_password2: '' });
      }
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.error || err?.response?.data?.old_password?.[0] || t('errors.saveFailed'));
    }
  };

  const handleSaveSchool = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const { data } = await api.patch('/schools/profile/', schoolForm);
      setSchool(data);
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.updateSchoolFailed'));
    }
  };

  const handleLogoUpload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setError('');
    setLogoBusy(true);
    try {
      const form = new FormData();
      form.append('logo', file);
      const { data } = await api.patch('/schools/profile/', form);
      setSchool(data);
      flashSaved();
    } catch (err) {
      const d = err?.response?.data;
      const status = err?.response?.status;
      let msg = '';
      if (Array.isArray(d?.logo)) msg = d.logo[0];
      else if (typeof d?.logo === 'string') msg = d.logo;
      else if (typeof d?.error === 'string') msg = d.error;
      else if (typeof d?.detail === 'string') msg = d.detail;
      else if (typeof d === 'string') msg = d.slice(0, 200);
      if (status === 413) {
        msg = t('settings.logoTooLarge');
      }
      setError(msg || t('settings.logoUploadFailed'));
    } finally {
      setLogoBusy(false);
    }
  };

  const handleLogoRemove = async () => {
    if (!window.confirm(t('settings.logoRemoveConfirm'))) return;
    setError('');
    setLogoBusy(true);
    try {
      const { data } = await api.patch('/schools/profile/', { clear_logo: true });
      setSchool(data);
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.error || t('settings.logoRemoveFailed'));
    } finally {
      setLogoBusy(false);
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const created = await createSchoolUser(newUser);
      setUsers((prev) => [...prev, created]);
      setShowAddUser(false);
      setNewUser({
        username: '', email: '', first_name: '', last_name: '',
        role: 'teacher', password: '', password2: '',
      });
    } catch (err) {
      const d = err?.response?.data;
      setError(d?.error || d?.password2?.[0] || d?.username?.[0] || t('errors.createUserFailed'));
    }
  };

  const handleRolesToggle = async (userId, roleKey, checked) => {
    setError('');
    const target = users.find((u) => u.id === userId);
    if (!target) return;
    const current = Array.isArray(target.school_roles) && target.school_roles.length
      ? [...target.school_roles]
      : (target.school_role ? [target.school_role] : []);
    let next = checked
      ? [...new Set([...current, roleKey])]
      : current.filter((r) => r !== roleKey);
    if (next.length === 0) {
      setError(t('settings.atLeastOneRole'));
      return;
    }
    next = next.filter((r) => ROLE_KEYS.includes(r));
    if (next.length === 0) {
      setError(t('settings.atLeastOneRole'));
      return;
    }
    try {
      const updated = await updateSchoolUser(userId, { school_roles: next });
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
      if (userId === user?.id && activeSchool?.id) {
        const preferred = next.includes(activeRole) ? activeRole : next[0];
        await selectSchool(activeSchool.id, preferred);
        window.location.reload();
      }
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.roleChangeFailed'));
    }
  };

  const handleRemoveUser = async (userId) => {
    if (!window.confirm(t('settings.removeUserConfirm'))) return;
    try {
      await removeSchoolUser(userId);
      setUsers((prev) => prev.filter((u) => u.id !== userId));
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.removeUserFailed'));
    }
  };

  const handleSuspendUser = async (userId, suspend) => {
    if (suspend && !window.confirm(t('settings.suspendUserConfirm'))) return;
    setError('');
    try {
      const updated = await updateSchoolUser(userId, { is_suspended: suspend });
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
    } catch (err) {
      setError(err?.response?.data?.error || t('errors.saveFailed'));
    }
  };

  const handleSetUserPassword = async (e) => {
    e.preventDefault();
    if (!pwdResetUser) return;
    setPwdResetBusy(true);
    setError('');
    try {
      await setSchoolUserPassword(pwdResetUser.id, pwdResetForm);
      setPwdResetUser(null);
      setPwdResetForm({ password: '', password2: '' });
      flashSaved();
    } catch (err) {
      const d = err?.response?.data;
      setError(
        d?.error
        || d?.password2?.[0]
        || d?.password?.[0]
        || t('errors.saveFailed'),
      );
    } finally {
      setPwdResetBusy(false);
    }
  };

  const isAdmin = effectiveRole === 'admin';

  const filteredUsers = useMemo(() => {
    if (!userSearch.trim()) return users;
    const q = userSearch.trim().toLowerCase();
    return users.filter((u) => (
      `${u.first_name || ''} ${u.last_name || ''} ${u.username || ''} ${u.email || ''}`
        .toLowerCase()
        .includes(q)
    ));
  }, [users, userSearch]);

  const selectTab = (tabId) => {
    setActiveTab(tabId);
    setError('');
    setSearchParams({ tab: tabId });
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12 animate-fadeIn">
      {/* ── Page Header DashKit Pro ───────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50/90 border border-blue-200/70 text-xs font-bold text-blue-700 tracking-wide mb-2 uppercase">
            <SettingsIcon className="w-3.5 h-3.5" />
            Configuration & Paramètres
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('settings.title')}
          </h1>
          <p className="text-sm text-slate-500 mt-1 max-w-2xl">
            {t('settings.lede')}
          </p>
        </div>

        {/* Current status badges */}
        <div className="flex flex-wrap items-center gap-2.5">
          {activeSchool ? (
            <div className="flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-white border border-slate-200 shadow-2xs text-xs font-semibold text-slate-700">
              <Building className="w-3.5 h-3.5 text-primary" />
              <span className="truncate max-w-[180px]">{activeSchool.name}</span>
            </div>
          ) : null}
          {activeRole ? (
            <div className="flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-primary/10 border border-primary/20 text-xs font-bold text-primary">
              <Shield className="w-3.5 h-3.5" />
              <span>{roleLabel(activeRole)}</span>
            </div>
          ) : null}
        </div>
      </div>

      {error ? (
        <div className="flex items-center gap-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-2xl px-4 py-3 text-sm shadow-xs animate-fadeIn">
          <AlertCircle className="w-5 h-5 text-rose-600 shrink-0" />
          <span className="font-medium">{error}</span>
        </div>
      ) : null}

      {isSaved ? (
        <div className="flex items-center gap-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl px-4 py-3 text-sm shadow-xs animate-fadeIn">
          <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0" />
          <span className="font-medium">{t('common.saved')} avec succès !</span>
        </div>
      ) : null}

      <div className="flex flex-col lg:flex-row gap-6 lg:gap-8">
        {/* ── Left Navigation Sidebar ────────────────────────────── */}
        <div className="w-full lg:w-64 flex-shrink-0">
          <div className="bg-white/90 backdrop-blur-md border border-slate-200/80 rounded-2xl p-2.5 shadow-sm space-y-1 lg:sticky lg:top-4">
            <span className="block px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Navigation
            </span>
            <nav className="space-y-1">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                if (tab.id === 'users' && !isAdmin) return null;
                if (tab.id === 'finances' && !isAdmin) return null;
                const isActive = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => selectTab(tab.id)}
                    className={`w-full group flex items-center justify-between px-3 py-2.5 text-xs sm:text-sm font-semibold rounded-xl transition-all ${
                      isActive
                        ? 'bg-gradient-to-r from-primary to-blue-600 text-white shadow-md shadow-primary/25'
                        : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100/80'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className={`p-1.5 rounded-lg shrink-0 transition-colors ${
                        isActive ? 'bg-white/20 text-white' : tab.color
                      }`}>
                        <Icon className="w-4 h-4" />
                      </div>
                      <span className="truncate">{tab.label}</span>
                    </div>
                    {isActive && (
                      <span className="w-2 h-2 rounded-full bg-white shrink-0 animate-pulse" />
                    )}
                  </button>
                );
              })}
            </nav>
          </div>
        </div>

        {/* ── Main Tab Content Card ──────────────────────────────── */}
        <div className="flex-1 bg-white/95 backdrop-blur-md border border-slate-200/80 rounded-2xl overflow-hidden min-w-0 shadow-sm">
          {/* TAB 1: MON PROFIL */}
          {activeTab === 'profile' && (
            <form onSubmit={handleSaveProfile} className="p-6 md:p-8 space-y-6">
              {/* Profile Hero Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-100">
                <div className="flex items-center gap-4">
                  <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary to-indigo-600 text-white font-extrabold text-2xl flex items-center justify-center shadow-md shadow-primary/20">
                    {profile.first_name?.[0] || profile.last_name?.[0] || user?.username?.[0]?.toUpperCase() || 'U'}
                  </div>
                  <div>
                    <h2 className="text-xl font-bold text-slate-900 tracking-tight">
                      {profile.first_name || profile.last_name
                        ? `${profile.first_name} ${profile.last_name}`.trim()
                        : user?.username}
                    </h2>
                    <p className="text-xs text-slate-500 font-mono mt-0.5">@{user?.username}</p>
                    <div className="flex items-center gap-2 mt-1.5">
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
                        <Shield className="w-3 h-3" />
                        {activeRole ? roleLabel(activeRole) : t('common.user')}
                      </span>
                      {user?.email && (
                        <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                          <Check className="w-3 h-3 text-emerald-500" /> {t('common.verified', { defaultValue: 'Vérifié' })}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <button
                  type="submit"
                  className={`px-5 py-2.5 rounded-xl font-bold text-xs sm:text-sm flex items-center justify-center gap-2 shadow-xs transition-all ${
                    isSaved
                      ? 'bg-emerald-600 text-white'
                      : 'bg-primary text-white hover:bg-primary-hover shadow-primary/20 hover:shadow-md'
                  }`}
                >
                  {isSaved ? <CheckCircle className="w-4 h-4" /> : <Save className="w-4 h-4" />}
                  <span>{isSaved ? t('common.saved') : t('common.save')}</span>
                </button>
              </div>

              {/* Personal Info Grid */}
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <User className="w-4 h-4 text-primary" />
                  <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
                    {t('settings.personalInfoTitle', { defaultValue: 'Informations Personnelles' })}
                  </h3>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-600 mb-1.5">
                      {t('common.firstName')}
                    </label>
                    <div className="relative">
                      <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                      <input
                        value={profile.first_name}
                        onChange={(e) => setProfile((p) => ({ ...p, first_name: e.target.value }))}
                        className="block w-full pl-10 pr-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-sm text-slate-800 font-medium focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                        placeholder="Jean"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-600 mb-1.5">
                      {t('common.name')}
                    </label>
                    <div className="relative">
                      <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                      <input
                        value={profile.last_name}
                        onChange={(e) => setProfile((p) => ({ ...p, last_name: e.target.value }))}
                        className="block w-full pl-10 pr-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-sm text-slate-800 font-medium focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                        placeholder="Mbarga"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-600 mb-1.5">
                      {t('common.email')}
                    </label>
                    <div className="relative">
                      <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                      <input
                        type="email"
                        value={profile.email}
                        onChange={(e) => setProfile((p) => ({ ...p, email: e.target.value }))}
                        className="block w-full pl-10 pr-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-sm text-slate-800 font-medium focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                        placeholder="jean.mbarga@ecole.org"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-600 mb-1.5">
                      {t('common.phone')}
                    </label>
                    <div className="relative">
                      <Phone className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                      <input
                        value={profile.phone}
                        onChange={(e) => setProfile((p) => ({ ...p, phone: e.target.value }))}
                        className="block w-full pl-10 pr-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-sm text-slate-800 font-medium focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                        placeholder="+237 690 000 000"
                      />
                    </div>
                  </div>
                </div>
              </div>

              {/* Security & Password Card */}
              <div className="pt-6 border-t border-slate-100 space-y-4">
                <div className="flex items-center gap-2">
                  <Lock className="w-4 h-4 text-primary" />
                  <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
                    {t('settings.security')} & Authentification
                  </h3>
                </div>
                <p className="text-xs text-slate-500">
                  Laissez ces champs vides si vous ne souhaitez pas modifier votre mot de passe d'accès.
                </p>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">
                      {t('settings.currentPassword')}
                    </label>
                    <div className="relative">
                      <Key className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                      <input
                        type="password"
                        placeholder="••••••••"
                        value={passwords.old_password}
                        onChange={(e) => setPasswords((p) => ({ ...p, old_password: e.target.value }))}
                        className="block w-full pl-10 pr-3.5 py-2 bg-slate-50/70 border border-slate-200 rounded-xl text-sm text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">
                      {t('settings.newPassword')}
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                      <input
                        type="password"
                        placeholder="••••••••"
                        value={passwords.new_password}
                        onChange={(e) => setPasswords((p) => ({ ...p, new_password: e.target.value }))}
                        className="block w-full pl-10 pr-3.5 py-2 bg-slate-50/70 border border-slate-200 rounded-xl text-sm text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">
                      {t('settings.confirmPassword')}
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                      <input
                        type="password"
                        placeholder="••••••••"
                        value={passwords.new_password2}
                        onChange={(e) => setPasswords((p) => ({ ...p, new_password2: e.target.value }))}
                        className="block w-full pl-10 pr-3.5 py-2 bg-slate-50/70 border border-slate-200 rounded-xl text-sm text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                      />
                    </div>
                  </div>
                </div>
              </div>

              <div className="pt-4 flex justify-end">
                <button
                  type="submit"
                  className={`px-6 py-2.5 rounded-xl font-bold text-xs sm:text-sm flex items-center justify-center gap-2 shadow-xs transition-all ${
                    isSaved
                      ? 'bg-emerald-600 text-white'
                      : 'bg-primary text-white hover:bg-primary-hover shadow-primary/20 hover:shadow-md'
                  }`}
                >
                  {isSaved ? <CheckCircle className="w-4 h-4" /> : <Save className="w-4 h-4" />}
                  <span>{isSaved ? t('common.saved') : t('common.save')}</span>
                </button>
              </div>
            </form>
          )}

          {/* TAB 2: INFOS ÉCOLE */}
          {activeTab === 'school' && (
            <form onSubmit={handleSaveSchool} className="p-6 md:p-8 space-y-6">
              {/* Header with referral badge */}
              <div className="flex flex-wrap items-start justify-between gap-4 pb-4 border-b border-slate-100">
                <div>
                  <h2 className="text-xl font-extrabold text-slate-900 tracking-tight">
                    {t('settings.schoolInfoTitle')}
                  </h2>
                  <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
                    {t('settings.schoolInfoLede')}
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  {school?.referral_code ? (
                    <div className="flex items-center gap-2.5 px-3.5 py-2 rounded-xl bg-slate-50 border border-slate-200/90 shadow-2xs">
                      <div>
                        <span className="block text-[10px] uppercase tracking-wider text-slate-400 font-bold">
                          {t('settings.referralCode')}
                        </span>
                        <span className="font-mono font-extrabold text-primary text-sm tracking-wider">
                          {school.referral_code}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={copyReferralCode}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-primary hover:bg-white transition-all"
                        title="Copier le code"
                      >
                        {referralCopied ? <Check className="w-4 h-4 text-emerald-600" /> : <Copy className="w-4 h-4" />}
                      </button>
                    </div>
                  ) : null}

                  {isAdmin && (
                    <button
                      type="submit"
                      className={`px-5 py-2.5 rounded-xl font-bold text-xs sm:text-sm flex items-center justify-center gap-2 shadow-xs transition-all ${
                        isSaved
                          ? 'bg-emerald-600 text-white'
                          : 'bg-primary text-white hover:bg-primary-hover shadow-primary/20 hover:shadow-md'
                      }`}
                    >
                      {isSaved ? <CheckCircle className="w-4 h-4" /> : <Save className="w-4 h-4" />}
                      <span>{isSaved ? t('common.saved') : t('common.save')}</span>
                    </button>
                  )}
                </div>
              </div>

              {!isAdmin ? (
                <div className="flex items-center gap-2 text-xs sm:text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-xl px-4 py-3">
                  <Info className="w-4 h-4 shrink-0" />
                  <span>{t('settings.readOnlySchool')}</span>
                </div>
              ) : null}

              {/* Logo Card */}
              <div className="rounded-2xl border border-slate-200/90 bg-slate-50/60 p-5 md:p-6">
                <div className="flex flex-col sm:flex-row sm:items-center gap-5">
                  <div className="relative shrink-0 w-28 h-28 rounded-2xl bg-white border-2 border-dashed border-slate-200 flex items-center justify-center overflow-hidden shadow-2xs group">
                    {school?.logo_url ? (
                      <img
                        src={school.logo_url}
                        alt="Logo École"
                        className="max-w-full max-h-full object-contain p-2"
                      />
                    ) : (
                      <div className="text-center p-2">
                        <ImagePlus className="w-8 h-8 text-slate-300 mx-auto" />
                        <span className="block text-[10px] text-slate-400 mt-1 font-semibold">Aucun logo</span>
                      </div>
                    )}
                  </div>

                  <div className="min-w-0 flex-1 space-y-2">
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-bold text-slate-900 tracking-tight">
                        {t('settings.logoTitle')}
                      </h3>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 uppercase">
                        Officiel
                      </span>
                    </div>
                    <p className="text-xs text-slate-600 leading-relaxed max-w-xl">
                      {t('settings.logoLede')}
                    </p>
                    <p className="text-[11px] text-slate-400 font-mono">
                      {t('settings.logoHint')}
                    </p>

                    {isAdmin ? (
                      <div className="flex flex-wrap items-center gap-2.5 pt-1.5">
                        <input
                          ref={logoInputRef}
                          type="file"
                          accept="image/jpeg,image/png,image/webp,image/gif,image/bmp,image/tiff,.heic,.heif,.avif"
                          className="hidden"
                          onChange={handleLogoUpload}
                        />
                        <button
                          type="button"
                          disabled={logoBusy}
                          onClick={() => logoInputRef.current?.click()}
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold bg-primary text-white hover:bg-primary-hover shadow-xs transition-all disabled:opacity-60"
                        >
                          <ImagePlus className="w-4 h-4" />
                          <span>
                            {logoBusy
                              ? t('settings.logoUploading')
                              : (school?.logo_url ? t('settings.logoChange') : t('settings.logoUpload'))}
                          </span>
                        </button>
                        {school?.logo_url ? (
                          <button
                            type="button"
                            disabled={logoBusy}
                            onClick={handleLogoRemove}
                            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold text-rose-700 bg-rose-50 border border-rose-200/80 hover:bg-rose-100 transition-all disabled:opacity-60"
                          >
                            <Trash2 className="w-4 h-4" />
                            <span>{t('settings.logoRemove')}</span>
                          </button>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                </div>
              </div>

              {/* School Info Form Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="md:col-span-2">
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                    {t('settings.schoolName')}
                  </label>
                  <div className="relative">
                    <Building className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
                    <input
                      value={schoolForm.name}
                      onChange={(e) => setSchoolForm((s) => ({ ...s, name: e.target.value }))}
                      disabled={!isAdmin}
                      className="block w-full pl-10 pr-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-sm font-semibold text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60 transition-all"
                      placeholder="Ex: Lycée Général Leclerc"
                    />
                  </div>
                </div>

                <div className="md:col-span-2">
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                    {t('settings.mottoLabel')}
                  </label>
                  <input
                    value={schoolForm.motto}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, motto: e.target.value }))}
                    disabled={!isAdmin}
                    maxLength={200}
                    placeholder={t('settings.mottoPlaceholder')}
                    className="block w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60 transition-all"
                  />
                  <p className="text-[11px] text-slate-400 mt-1">{t('settings.mottoHint')}</p>
                </div>

                {/* Colors section */}
                <div className="p-4 rounded-2xl bg-slate-50/60 border border-slate-200/80 space-y-2">
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600">
                      {t('settings.themeColorLabel')}
                    </label>
                    <span className="text-[10px] font-mono text-slate-400">Primaire</span>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <input
                      type="color"
                      value={schoolForm.theme_color}
                      onChange={(e) => setSchoolForm((s) => ({ ...s, theme_color: e.target.value }))}
                      disabled={!isAdmin}
                      className="w-10 h-10 rounded-xl border border-slate-200 bg-white p-1 cursor-pointer disabled:cursor-not-allowed shadow-2xs"
                    />
                    <input
                      value={schoolForm.theme_color}
                      onChange={(e) => setSchoolForm((s) => ({ ...s, theme_color: e.target.value }))}
                      disabled={!isAdmin}
                      maxLength={7}
                      className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-mono font-bold uppercase focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                    />
                  </div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50/60 border border-slate-200/80 space-y-2">
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600">
                      {t('settings.themeSecondaryLabel')}
                    </label>
                    <span className="text-[10px] font-mono text-slate-400">Secondaire</span>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <input
                      type="color"
                      value={schoolForm.theme_color_secondary}
                      onChange={(e) => setSchoolForm((s) => ({ ...s, theme_color_secondary: e.target.value }))}
                      disabled={!isAdmin}
                      className="w-10 h-10 rounded-xl border border-slate-200 bg-white p-1 cursor-pointer disabled:cursor-not-allowed shadow-2xs"
                    />
                    <input
                      value={schoolForm.theme_color_secondary}
                      onChange={(e) => setSchoolForm((s) => ({ ...s, theme_color_secondary: e.target.value }))}
                      disabled={!isAdmin}
                      maxLength={7}
                      className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-mono font-bold uppercase focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                    />
                  </div>
                </div>

                {/* Honor Roll Certificate Model Selection */}
                <div className="md:col-span-2 pt-4 border-t border-slate-100">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <Award className="w-4 h-4 text-amber-500" />
                        <label className="block text-xs font-bold uppercase tracking-wider text-slate-800">
                          {t('settings.honorRollTemplateTitle', { defaultValue: "Modèle de Tableau d'Honneur (Certificat PDF)" })}
                        </label>
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {t('settings.honorRollTemplateSub', { defaultValue: "Style appliqué lors de la génération du tableau d'honneur. Chaque école dispose d'une identité propre." })}
                      </p>
                    </div>
                    <span className="inline-flex items-center gap-1.5 text-xs px-3 py-1 rounded-full font-bold bg-amber-50 text-amber-800 border border-amber-200 shadow-2xs shrink-0">
                      <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                      {t('settings.autoLogoBlendBadge', { defaultValue: 'Logo détouré auto & 4 mises en page' })}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                    {[
                      {
                        id: 'prestige_royal',
                        title: t('settings.tplPrestigeRoyalTitle', { defaultValue: 'Prestige Royal' }),
                        desc: t('settings.tplPrestigeRoyalDesc', { defaultValue: 'Logo centré, double cadre arrondi, arabesques et sceau rosette' }),
                        badge: t('settings.tplBadgeNoble', { defaultValue: 'Noble' }),
                        accent: 'border-amber-400 bg-amber-50/40 text-amber-950',
                        preview: 'royal',
                      },
                      {
                        id: 'moderne_geometrique',
                        title: t('settings.tplModerneTitle', { defaultValue: 'Moderne Épure' }),
                        desc: t('settings.tplModerneDesc', { defaultValue: 'Colonne latérale couleur, mise en page éditoriale et sceau octogonal' }),
                        badge: t('settings.tplBadgeMinimal', { defaultValue: 'Moderne' }),
                        accent: 'border-blue-400 bg-blue-50/40 text-blue-950',
                        preview: 'modern',
                      },
                      {
                        id: 'academique_classique',
                        title: t('settings.tplAcademiqueTitle', { defaultValue: 'Académique Classique' }),
                        desc: t('settings.tplAcademiqueDesc', { defaultValue: 'Bandeau d\'en-tête plein, double logo symétrique et sceau perlé' }),
                        badge: t('settings.tplBadgeTraditionnel', { defaultValue: 'Diplôme' }),
                        accent: 'border-indigo-400 bg-indigo-50/40 text-indigo-950',
                        preview: 'academic',
                      },
                      {
                        id: 'excellence_or',
                        title: t('settings.tplExcellenceTitle', { defaultValue: 'Excellence Or' }),
                        desc: t('settings.tplExcellenceDesc', { defaultValue: 'Coins diagonaux prestige, pastilles bicolores et médaille lauriers' }),
                        badge: t('settings.tplBadgeLegende', { defaultValue: 'Gala Or' }),
                        accent: 'border-yellow-500 bg-yellow-50/40 text-yellow-950',
                        preview: 'gold',
                      },
                    ].map((tpl) => {
                      const isSelected = schoolForm.honor_roll_template === tpl.id;
                      const pCol = schoolForm.theme_color || '#1B4FD8';
                      const sCol = schoolForm.theme_color_secondary || '#C2993D';
                      return (
                        <button
                          key={tpl.id}
                          type="button"
                          onClick={() => isAdmin && setSchoolForm((s) => ({ ...s, honor_roll_template: tpl.id }))}
                          disabled={!isAdmin}
                          className={`group relative text-left p-3.5 rounded-2xl border-2 transition-all cursor-pointer ${
                            isSelected
                              ? `${tpl.accent} shadow-md ring-2 ring-primary/20 scale-[1.01]`
                              : 'border-slate-200/90 hover:border-slate-300 bg-white hover:bg-slate-50/60'
                          }`}
                        >
                          {/* Mini aperçu visuel de la structure du modèle */}
                          <div className="relative h-16 w-full rounded-lg border border-slate-200 bg-[#FCFBF7] overflow-hidden mb-2.5 shadow-2xs">
                            {tpl.preview === 'royal' && (
                              <div className="absolute inset-1 rounded border-2" style={{ borderColor: pCol }}>
                                <div className="absolute inset-1 rounded border flex flex-col items-center justify-center gap-1" style={{ borderColor: sCol }}>
                                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: sCol }} />
                                  <span className="w-12 h-1 rounded-full" style={{ backgroundColor: pCol }} />
                                  <span className="w-16 h-0.5 rounded-full opacity-50" style={{ backgroundColor: sCol }} />
                                </div>
                              </div>
                            )}
                            {tpl.preview === 'modern' && (
                              <div className="flex h-full bg-white">
                                <div className="w-5 h-full shrink-0" style={{ backgroundColor: pCol }} />
                                <div className="w-0.5 h-full shrink-0" style={{ backgroundColor: sCol }} />
                                <div className="flex-1 p-2 flex flex-col justify-center gap-1.5">
                                  <span className="w-10 h-1.5 rounded-full" style={{ backgroundColor: pCol }} />
                                  <span className="w-14 h-1 rounded-full opacity-60" style={{ backgroundColor: sCol }} />
                                  <span className="w-full h-2.5 rounded bg-slate-100" />
                                </div>
                              </div>
                            )}
                            {tpl.preview === 'academic' && (
                              <div className="absolute inset-1 border-2 flex flex-col overflow-hidden" style={{ borderColor: pCol }}>
                                <div className="h-4 w-full flex items-center justify-between px-1.5" style={{ backgroundColor: pCol }}>
                                  <span className="w-2 h-2 rounded-full bg-white/80" />
                                  <span className="w-8 h-1 rounded-full bg-white" />
                                  <span className="w-2 h-2 rounded-full bg-white/80" />
                                </div>
                                <div className="h-0.5 w-full" style={{ backgroundColor: sCol }} />
                                <div className="flex-1 flex flex-col items-center justify-center gap-1">
                                  <span className="w-12 h-1.5 rounded-full" style={{ backgroundColor: pCol }} />
                                  <div className="flex gap-1">
                                    <span className="w-4 h-2 border" style={{ borderColor: pCol }} />
                                    <span className="w-4 h-2 border" style={{ borderColor: pCol }} />
                                    <span className="w-4 h-2 border" style={{ borderColor: pCol }} />
                                  </div>
                                </div>
                              </div>
                            )}
                            {tpl.preview === 'gold' && (
                              <div className="relative h-full w-full overflow-hidden">
                                <div className="absolute -top-3 -left-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                                <div className="absolute -top-3 -right-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                                <div className="absolute -bottom-3 -left-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                                <div className="absolute -bottom-3 -right-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                                <div className="absolute inset-1.5 border-2 flex flex-col items-center justify-center gap-1" style={{ borderColor: sCol }}>
                                  <span className="w-12 h-1.5 rounded-full" style={{ backgroundColor: sCol }} />
                                  <span className="w-10 h-1 rounded-full" style={{ backgroundColor: pCol }} />
                                </div>
                              </div>
                            )}
                          </div>
                          <div className="flex items-center justify-between mb-1.5">
                            <span className="text-xs font-extrabold text-slate-900 tracking-tight">{tpl.title}</span>
                            <span
                              className="w-4 h-4 rounded-full border-2 flex items-center justify-center transition-all"
                              style={{
                                borderColor: isSelected ? pCol : '#CBD5E1',
                              }}
                            >
                              {isSelected && (
                                <span
                                  className="w-2 h-2 rounded-full"
                                  style={{ backgroundColor: pCol }}
                                />
                              )}
                            </span>
                          </div>
                          <span className="inline-block text-[10px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded bg-white/80 border border-slate-200/60 text-slate-600 mb-1">
                            {tpl.badge}
                          </span>
                          <p className="text-[11px] text-slate-500 leading-snug">{tpl.desc}</p>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Academic Year Picker component */}
                <div className="p-4 rounded-2xl bg-slate-50/60 border border-slate-200/80">
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-2">
                    {t('settings.schoolYear')}
                  </label>
                  <AcademicYearPicker
                    isAdmin={isAdmin}
                    currentYear={schoolForm.current_year}
                    onChanged={(label) => setSchoolForm((s) => ({ ...s, current_year: label }))}
                  />
                </div>

                {/* Contact information card */}
                <div className="p-4 rounded-2xl bg-slate-50/60 border border-slate-200/80 space-y-3">
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600">
                    {t('settings.contactAndLocation', { defaultValue: 'Coordonnées & Localisation' })}
                  </label>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('settings.city')}</label>
                      <input
                        value={schoolForm.city}
                        onChange={(e) => setSchoolForm((s) => ({ ...s, city: e.target.value }))}
                        disabled={!isAdmin}
                        className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                        placeholder="Yaoundé"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('settings.country')}</label>
                      <input
                        value={schoolForm.country}
                        onChange={(e) => setSchoolForm((s) => ({ ...s, country: e.target.value }))}
                        disabled={!isAdmin}
                        className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                        placeholder="Cameroun"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('common.phone')}</label>
                      <input
                        value={schoolForm.phone}
                        onChange={(e) => setSchoolForm((s) => ({ ...s, phone: e.target.value }))}
                        disabled={!isAdmin}
                        className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                        placeholder="+237 600 000 000"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('common.email')}</label>
                      <input
                        value={schoolForm.email}
                        onChange={(e) => setSchoolForm((s) => ({ ...s, email: e.target.value }))}
                        disabled={!isAdmin}
                        className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                        placeholder="contact@ecole.org"
                      />
                    </div>
                  </div>
                </div>

                {/* Academic Configuration: Mode paie, Mode bulletin, Seuil admission */}
                <div className="md:col-span-2 p-5 rounded-2xl bg-slate-50/60 border border-slate-200/80 space-y-4">
                  <div className="flex items-center gap-2">
                    <Sliders className="w-4 h-4 text-primary" />
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-800">
                      {t('settings.academicRulesTitle', { defaultValue: 'Règles & Paramètres Académiques' })}
                    </h3>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1.5">{t('settings.payMode')}</label>
                      <Select
                        value={schoolForm.mode_paie || 'fixe'}
                        onChange={(e) => setSchoolForm((s) => ({ ...s, mode_paie: e.target.value }))}
                        disabled={!isAdmin}
                        className="block w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                      >
                        <option value="fixe">{t('settings.payModeFixed')}</option>
                        <option value="horaire">{t('settings.payModeHourly')}</option>
                      </Select>
                      <p className="text-[11px] text-slate-400 mt-1">{t('settings.payModeHint')}</p>
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1.5">{t('settings.bulletinMode')}</label>
                      <Select
                        value={schoolForm.mode_bulletin || 'trimestriel'}
                        onChange={(e) => setSchoolForm((s) => ({ ...s, mode_bulletin: e.target.value }))}
                        disabled={!isAdmin}
                        className="block w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                      >
                        <option value="trimestriel">{t('settings.bulletinModeTrimestral')}</option>
                        <option value="sequentiel">{t('settings.bulletinModeSequential')}</option>
                      </Select>
                      <p className="text-[11px] text-slate-400 mt-1">{t('settings.bulletinModeHint')}</p>
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1.5">{t('settings.admissionThreshold')}</label>
                      <input
                        type="number"
                        min="0"
                        max="20"
                        step="0.01"
                        value={schoolForm.seuil_admission}
                        onChange={(e) => setSchoolForm((s) => ({ ...s, seuil_admission: e.target.value }))}
                        disabled={!isAdmin}
                        className="block w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-bold text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary disabled:opacity-60"
                      />
                      <p className="text-[11px] text-slate-400 mt-1">{t('settings.admissionThresholdHint')}</p>
                    </div>
                  </div>
                </div>

                {/* Evaluation periods subcomponent */}
                <PeriodesSettings
                  isAdmin={isAdmin}
                  anneeScolaire={schoolForm.current_year || activeSchool?.current_year || ''}
                />
              </div>

              {isAdmin ? (
                <div className="pt-4 flex justify-end">
                  <button
                    type="submit"
                    className={`px-6 py-2.5 rounded-xl font-bold text-xs sm:text-sm flex items-center justify-center gap-2 shadow-xs transition-all ${
                      isSaved
                        ? 'bg-emerald-600 text-white'
                        : 'bg-primary text-white hover:bg-primary-hover shadow-primary/20 hover:shadow-md'
                    }`}
                  >
                    {isSaved ? <CheckCircle className="w-4 h-4" /> : <Save className="w-4 h-4" />}
                    <span>{isSaved ? t('common.saved') : t('common.save')}</span>
                  </button>
                </div>
              ) : null}
            </form>
          )}

          {/* TAB 3: CLASSES */}
          {activeTab === 'classes' && (
            <div className="p-6 md:p-8">
              <ClassStructureSettings
                isAdmin={isAdmin}
                currentYear={schoolForm.current_year || school?.current_year}
              />
            </div>
          )}

          {/* TAB 4: MATIÈRES */}
          {activeTab === 'subjects' && (
            <div className="p-6 md:p-8">
              <SubjectStructureSettings isAdmin={isAdmin} />
            </div>
          )}

          {/* TAB 5: UTILISATEURS */}
          {activeTab === 'users' && isAdmin && (
            <div className="p-6 md:p-8 space-y-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-100">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-xl font-extrabold text-slate-900 tracking-tight">
                      {t('settings.usersTitle')}
                    </h2>
                    <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
                      {users.length} {t('settings.membersCount', { count: users.length, defaultValue: users.length > 1 ? 'membres' : 'membre' })}
                    </span>
                  </div>
                  <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
                    {t('settings.usersSub', { defaultValue: "Gérez les comptes d'accès, permissions et rôles de votre équipe pédagogique et administrative." })}
                  </p>
                </div>

                <div className="flex items-center gap-2.5">
                  <button
                    type="button"
                    onClick={() => setShowAddUser((v) => !v)}
                    className="inline-flex items-center gap-2 bg-primary text-white px-4 py-2.5 rounded-xl font-bold text-xs sm:text-sm hover:bg-primary-hover shadow-xs shadow-primary/20 transition-all cursor-pointer"
                  >
                    <Plus className="w-4 h-4" />
                    <span>{t('settings.addUser', { defaultValue: 'Ajouter un utilisateur' })}</span>
                  </button>
                </div>
              </div>

              {/* Add User Form Drawer */}
              {showAddUser && (
                <form
                  onSubmit={handleCreateUser}
                  className="p-5 md:p-6 rounded-2xl border border-primary/20 bg-blue-50/40 space-y-4 animate-fadeIn"
                >
                  <div className="flex items-center justify-between pb-2 border-b border-blue-100">
                    <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
                      <Plus className="w-4 h-4 text-primary" />
                      {t('settings.createAccount', { defaultValue: "Créer un nouveau compte d'accès" })}
                    </h3>
                    <button
                      type="button"
                      onClick={() => setShowAddUser(false)}
                      className="text-xs text-slate-500 hover:text-slate-800"
                    >
                      {t('common.cancel')}
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1">
                        {t('settings.usernameLabel', { defaultValue: "Identifiant d'accès (Username) *" })}
                      </label>
                      <input
                        required
                        placeholder={t('settings.placeholderUsername')}
                        value={newUser.username}
                        onChange={(e) => setNewUser((u) => ({ ...u, username: e.target.value }))}
                        className="block w-full px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1">{t('common.email')}</label>
                      <input
                        placeholder="Ex: contact@ecole.org"
                        type="email"
                        value={newUser.email}
                        onChange={(e) => setNewUser((u) => ({ ...u, email: e.target.value }))}
                        className="block w-full px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1">{t('common.firstName')}</label>
                      <input
                        placeholder="Ex: Paul"
                        value={newUser.first_name}
                        onChange={(e) => setNewUser((u) => ({ ...u, first_name: e.target.value }))}
                        className="block w-full px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1">{t('common.name')}</label>
                      <input
                        placeholder="Ex: Biya"
                        value={newUser.last_name}
                        onChange={(e) => setNewUser((u) => ({ ...u, last_name: e.target.value }))}
                        className="block w-full px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1">Rôle initial *</label>
                      <Select
                        value={newUser.role}
                        onChange={(e) => setNewUser((u) => ({ ...u, role: e.target.value }))}
                        className="block w-full px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                      >
                        {ROLE_KEYS.map((k) => (
                          <option key={k} value={k} title={roleHint(k)}>{roleLabel(k)}</option>
                        ))}
                      </Select>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="block text-xs font-semibold text-slate-600 mb-1">{t('common.password')} *</label>
                        <input
                          required
                          type="password"
                          placeholder="••••••••"
                          value={newUser.password}
                          onChange={(e) => setNewUser((u) => ({ ...u, password: e.target.value }))}
                          className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-slate-600 mb-1">Confirmation *</label>
                        <input
                          required
                          type="password"
                          placeholder="••••••••"
                          value={newUser.password2}
                          onChange={(e) => setNewUser((u) => ({ ...u, password2: e.target.value }))}
                          className="block w-full px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                        />
                      </div>
                    </div>
                  </div>

                  <div className="flex justify-end gap-2 pt-2">
                    <button
                      type="button"
                      onClick={() => setShowAddUser(false)}
                      className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100 transition-colors"
                    >
                      {t('common.cancel')}
                    </button>
                    <button
                      type="submit"
                      className="inline-flex items-center gap-1.5 bg-primary text-white px-5 py-2 rounded-xl text-xs sm:text-sm font-bold shadow-xs hover:bg-primary-hover transition-all"
                    >
                      <Plus className="w-4 h-4" />
                      <span>{t('settings.createUser')}</span>
                    </button>
                  </div>
                </form>
              )}

              {/* Search Bar */}
              <div className="relative max-w-sm">
                <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  value={userSearch}
                  onChange={(e) => setUserSearch(e.target.value)}
                  placeholder="Rechercher par nom, @identifiant ou email..."
                  className="block w-full pl-10 pr-3.5 py-2 bg-slate-50/70 border border-slate-200 rounded-xl text-xs sm:text-sm placeholder:text-slate-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                />
              </div>

              {/* Users Data Table */}
              {usersLoading ? (
                <div className="p-8 text-center text-slate-400 text-sm flex items-center justify-center gap-2">
                  <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin" />
                  <span>{t('common.loading')}</span>
                </div>
              ) : filteredUsers.length === 0 ? (
                <div className="p-8 text-center rounded-2xl border border-slate-200/80 bg-slate-50/50">
                  <Users className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                  <p className="text-sm font-semibold text-slate-600">{t('settings.noUsers')}</p>
                  <p className="text-xs text-slate-400 mt-0.5">Aucun compte ne correspond à votre filtre.</p>
                </div>
              ) : (
                <div className="rounded-2xl border border-slate-200/80 bg-white overflow-hidden shadow-xs">
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-xs sm:text-sm">
                      <thead className="bg-slate-50/90 border-b border-slate-200/80 text-[11px] uppercase tracking-wider font-bold text-slate-500">
                        <tr>
                          <th className="px-4 py-3 text-left">{t('common.user')}</th>
                          <th className="px-3 py-3 text-left">{t('common.email')}</th>
                          <th className="px-3 py-3 text-left">{t('common.role')} & Permissions</th>
                          <th className="px-4 py-3 text-right">{t('common.actions')}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-white">
                        {filteredUsers.map((u) => {
                          const isCurrentUser = u.id === user?.id;
                          const isSuspended = Boolean(u.is_suspended || u.is_active === false);
                          const initials = (u.first_name?.[0] || u.last_name?.[0] || u.username?.[0] || 'U').toUpperCase();
                          return (
                            <tr
                              key={u.id}
                              className={`transition-colors ${isSuspended ? 'bg-amber-50/30' : 'hover:bg-slate-50/60'}`}
                            >
                              <td className="px-4 py-3">
                                <div className="flex items-center gap-3">
                                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center font-bold text-xs shrink-0 shadow-2xs ${
                                    isCurrentUser
                                      ? 'bg-primary text-white'
                                      : 'bg-slate-100 text-slate-700'
                                  }`}>
                                    {initials}
                                  </div>
                                  <div>
                                    <span className="font-bold text-slate-900 block">
                                      {u.first_name || u.last_name
                                        ? `${u.first_name} ${u.last_name}`.trim()
                                        : u.username}
                                    </span>
                                    <span className="font-mono text-xs text-slate-400">@{u.username}</span>
                                    {isSuspended && (
                                      <span className="inline-block mt-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-700 bg-amber-50 border border-amber-200 rounded px-1.5 py-0.5">
                                        {t('settings.userSuspended')}
                                      </span>
                                    )}
                                  </div>
                                </div>
                              </td>

                              <td className="px-3 py-3 text-slate-600">
                                {u.email ? (
                                  <span className="inline-flex items-center gap-1.5 font-medium">
                                    <Mail className="w-3.5 h-3.5 text-slate-400" />
                                    <span>{u.email}</span>
                                  </span>
                                ) : (
                                  <span className="text-slate-400">—</span>
                                )}
                              </td>

                              <td className="px-3 py-3">
                                <div className="flex flex-wrap gap-1.5">
                                  {ROLE_KEYS.map((k) => {
                                    const roles = Array.isArray(u.school_roles) && u.school_roles.length
                                      ? u.school_roles
                                      : (u.school_role ? [u.school_role] : []);
                                    const hasRole = roles.includes(k);
                                    return (
                                      <button
                                        key={k}
                                        type="button"
                                        onClick={() => handleRolesToggle(u.id, k, !hasRole)}
                                        title={roleHint(k)}
                                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold border transition-all cursor-pointer ${
                                          hasRole
                                            ? 'bg-primary/10 border-primary/30 text-primary font-bold shadow-2xs'
                                            : 'bg-slate-50 border-slate-200 text-slate-500 hover:border-slate-300'
                                        }`}
                                      >
                                        <span className={`w-1.5 h-1.5 rounded-full ${hasRole ? 'bg-primary' : 'bg-slate-300'}`} />
                                        <span>{roleLabel(k)}</span>
                                      </button>
                                    );
                                  })}
                                </div>
                              </td>

                              <td className="px-4 py-3 text-right whitespace-nowrap">
                                <div className="inline-flex items-center gap-1.5 justify-end">
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setPwdResetUser(u);
                                      setPwdResetForm({ password: '', password2: '' });
                                      setError('');
                                    }}
                                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold text-primary hover:bg-primary/10 transition-colors"
                                    title={t('settings.resetPassword')}
                                  >
                                    <Key className="w-3.5 h-3.5" />
                                    <span>{t('common.password')}</span>
                                  </button>

                                  {!isCurrentUser ? (
                                    <>
                                      <button
                                        type="button"
                                        onClick={() => handleSuspendUser(u.id, !isSuspended)}
                                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold transition-colors ${
                                          isSuspended
                                            ? 'text-emerald-700 hover:bg-emerald-50'
                                            : 'text-amber-700 hover:bg-amber-50'
                                        }`}
                                        title={isSuspended ? t('settings.reactivateUser') : t('settings.suspendUser')}
                                      >
                                        {isSuspended ? <Unlock className="w-3.5 h-3.5" /> : <Lock className="w-3.5 h-3.5" />}
                                        <span>{isSuspended ? t('settings.reactivate', { defaultValue: 'Réactiver' }) : t('settings.suspend', { defaultValue: 'Suspendre' })}</span>
                                      </button>

                                      <button
                                        type="button"
                                        onClick={() => handleRemoveUser(u.id)}
                                        className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-semibold text-rose-600 hover:bg-rose-50 transition-colors"
                                        title={t('settings.removeUser')}
                                      >
                                        <Trash2 className="w-3.5 h-3.5" />
                                      </button>
                                    </>
                                  ) : (
                                    <span className="text-xs px-2 py-1 rounded-full bg-slate-100 font-bold text-slate-500">
                                      {t('common.you')}
                                    </span>
                                  )}
                                </div>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <p className="text-xs text-slate-400 leading-relaxed">
                {t('settings.usersNote')}
              </p>

              {/* Password Reset Modal Card */}
              {pwdResetUser && (
                <form
                  onSubmit={handleSetUserPassword}
                  className="p-5 md:p-6 rounded-2xl border border-primary/20 bg-blue-50/50 space-y-4 animate-fadeIn"
                >
                  <div className="flex items-center justify-between pb-2 border-b border-blue-100">
                    <div className="flex items-center gap-2">
                      <Key className="w-4 h-4 text-primary" />
                      <h3 className="font-bold text-sm text-slate-900">
                        {t('settings.resetPasswordTitle', {
                          name: pwdResetUser.first_name || pwdResetUser.username,
                        })}
                      </h3>
                    </div>
                    <button
                      type="button"
                      onClick={() => setPwdResetUser(null)}
                      className="text-xs text-slate-500 hover:text-slate-800"
                    >
                      {t('common.cancel')}
                    </button>
                  </div>

                  <p className="text-xs text-slate-500">{t('settings.resetPasswordHint')}</p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <input
                      required
                      type="password"
                      placeholder={t('common.password')}
                      value={pwdResetForm.password}
                      onChange={(e) => setPwdResetForm((p) => ({ ...p, password: e.target.value }))}
                      className="px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                    />
                    <input
                      required
                      type="password"
                      placeholder={t('settings.placeholderConfirm')}
                      value={pwdResetForm.password2}
                      onChange={(e) => setPwdResetForm((p) => ({ ...p, password2: e.target.value }))}
                      className="px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-xs sm:text-sm font-medium focus:ring-2 focus:ring-primary/20 focus:border-primary"
                    />
                  </div>

                  <div className="flex justify-end gap-2 pt-2">
                    <button
                      type="button"
                      onClick={() => setPwdResetUser(null)}
                      className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100"
                    >
                      {t('common.cancel')}
                    </button>
                    <button
                      type="submit"
                      disabled={pwdResetBusy}
                      className="inline-flex items-center gap-1.5 bg-primary text-white px-5 py-2 rounded-xl text-xs sm:text-sm font-bold shadow-xs hover:bg-primary-hover disabled:opacity-50"
                    >
                      <Save className="w-4 h-4" />
                      <span>{pwdResetBusy ? t('common.loading') : t('settings.resetPasswordSave')}</span>
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}

          {/* TAB 6: FINANCES */}
          {activeTab === 'finances' && isAdmin && (
            <div className="p-6 md:p-8">
              <FeeTypesSettings />
            </div>
          )}

          {/* TAB 7: PRÉPARER LA RENTRÉE */}
          {activeTab === 'rollover' && isAdmin && (
            <div className="p-6 md:p-8">
              <YearRolloverSettings />
            </div>
          )}

          {/* TAB 8: ABONNEMENT */}
          {activeTab === 'subscription' && (
            <div className="p-6 md:p-8 space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
                <div>
                  <h2 className="text-xl font-extrabold text-slate-900 tracking-tight">
                    {t('settings.subscriptionTitle')}
                  </h2>
                  <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
                    {t('settings.subscriptionCardSub')}
                  </p>
                </div>
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-50 border border-teal-200 text-teal-800 text-xs font-bold">
                  <CreditCard className="w-3.5 h-3.5 text-teal-600" />
                  {t('settings.billingAndLicenses', { defaultValue: 'Facturation & Licences' })}
                </div>
              </div>

              {/* Subscription Hero Card */}
              {subscription ? (
                <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-primary via-blue-600 to-indigo-700 p-6 text-white shadow-lg shadow-primary/20">
                  <div className="relative z-10 flex flex-wrap items-end justify-between gap-4">
                    <div className="space-y-1">
                      <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white/20 backdrop-blur-md text-[11px] font-bold uppercase tracking-wider text-white">
                        <Sparkles className="w-3.5 h-3.5 text-yellow-300" />
                        {t('settings.currentPlan')}
                      </div>
                      <h3 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
                        {subscription.plan_display || subscription.plan}
                      </h3>
                      <p className="text-xs text-white/80 font-medium">
                        {t('settings.subscriptionPlanSub', { defaultValue: 'Renouvellement automatique flexible sans engagement' })}
                      </p>
                    </div>

                    <div className="text-right">
                      <span className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold ${
                        subscription.is_currently_active
                          ? 'bg-emerald-500/90 text-white'
                          : subscription.is_in_grace_period
                            ? 'bg-amber-500/90 text-white'
                            : 'bg-rose-500/90 text-white'
                      }`}>
                        <span className="w-2 h-2 rounded-full bg-white animate-pulse" />
                        {subscription.is_currently_active
                          ? t('settings.subscriptionActive', { days: subscription.days_remaining })
                          : subscription.is_in_grace_period
                            ? t('settings.subscriptionGrace', { days: subscription.grace_days_remaining })
                            : t('settings.subscriptionExpired')}
                      </span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-6 rounded-2xl bg-slate-50 border border-slate-200 text-slate-500 text-sm">
                  {t('settings.noSubscription')}
                </div>
              )}

              {/* Renewal Section */}
              {(effectiveRole === 'admin' || activeRole === 'admin') && subscription ? (
                <div className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-5 shadow-xs">
                  <div className="border-b border-slate-100 pb-3">
                    <h3 className="font-extrabold text-slate-900 text-base">{t('settings.renewCta')}</h3>
                    <p className="text-xs text-slate-500 mt-0.5">{t('settings.renewHint')}</p>
                  </div>

                  <PricingSelector
                    selectedMonths={renewMonths}
                    onSelectMonths={setRenewMonths}
                    offer={renewOffer}
                    onOfferChange={setRenewOffer}
                    allowMonthlyClassic
                    isFirstSubscription={isFirstSub}
                    annualPromoPrice={annualPromoPrice}
                  />

                  {renewError ? (
                    <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold">
                      {renewError}
                    </div>
                  ) : null}

                  {renewNotice ? (
                    <div className="flex items-start gap-2 text-xs sm:text-sm text-blue-800 bg-blue-50 border border-blue-200 rounded-xl px-3.5 py-2.5">
                      <Info className="w-4 h-4 mt-0.5 shrink-0" />
                      <span>{renewNotice}</span>
                    </div>
                  ) : null}

                  {renewMsg ? (
                    <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
                      {renewMsg}
                    </div>
                  ) : null}

                  <button
                    type="button"
                    disabled={renewBusy}
                    onClick={handleRenewCheckout}
                    className="w-full sm:w-auto inline-flex justify-center items-center gap-2 px-6 py-3 rounded-xl bg-primary text-white text-sm font-bold shadow-md shadow-primary/25 hover:bg-primary-hover transition-all disabled:opacity-50 cursor-pointer"
                  >
                    <CreditCard className="w-4 h-4" />
                    <span>{renewBusy ? t('settings.renewing') : t('settings.renewCta')}</span>
                  </button>
                </div>
              ) : null}

              {/* Referral Info Card */}
              {school?.referral_code ? (
                <div className="rounded-2xl border border-slate-200/90 bg-gradient-to-r from-amber-50/60 to-yellow-50/40 p-5 flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Award className="w-4 h-4 text-amber-600" />
                      <h3 className="text-sm font-extrabold text-slate-900">{t('settings.referralTitle')}</h3>
                    </div>
                    <p className="text-xs text-slate-600">
                      {t('settings.referralProgress', {
                        count: school.referral_progress?.count ?? school.referral_count ?? 0,
                      })}
                    </p>
                    {referralInfo?.referred_by ? (
                      <p className="text-xs font-semibold text-emerald-700">
                        {t('settings.referredBy', { name: referralInfo.referred_by })}
                      </p>
                    ) : null}
                  </div>

                  <div className="flex items-center gap-2">
                    <div className="bg-white border border-slate-200 px-4 py-2.5 rounded-xl font-mono font-extrabold tracking-widest text-primary text-base shadow-2xs">
                      {school.referral_code}
                    </div>
                    <button
                      type="button"
                      onClick={copyReferralCode}
                      className="p-2.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 shadow-2xs transition-all"
                      title="Copier le code"
                    >
                      {referralCopied ? <Check className="w-4 h-4 text-emerald-600" /> : <Copy className="w-4 h-4 text-slate-600" />}
                    </button>
                  </div>
                </div>
              ) : null}

              {/* Apply Referral Code Card */}
              {(effectiveRole === 'admin' || activeRole === 'admin') && !referralInfo?.referred_by ? (
                <div className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-xs">
                  <div>
                    <h3 className="font-extrabold text-slate-900 text-sm">{t('settings.applyReferralTitle')}</h3>
                    <p className="text-xs text-slate-500 mt-0.5">{t('settings.applyReferralHint')}</p>
                  </div>

                  <form onSubmit={handleApplyReferral} className="flex flex-wrap gap-2.5 items-end">
                    <div className="flex-1 min-w-[14rem]">
                      <label className="block text-xs font-semibold text-slate-600 mb-1">
                        {t('settings.applyReferralLabel')}
                      </label>
                      <input
                        value={applyCode}
                        onChange={(e) => setApplyCode(e.target.value.toUpperCase())}
                        maxLength={12}
                        placeholder={t('settings.applyReferralPlaceholder')}
                        className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-xs sm:text-sm font-mono font-bold tracking-wider uppercase focus:bg-white focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={applyBusy || applyCode.trim().length < 6}
                      className="inline-flex justify-center items-center gap-1.5 px-5 py-2.5 rounded-xl bg-primary text-white text-xs sm:text-sm font-bold hover:bg-primary-hover shadow-xs transition-all disabled:opacity-50 cursor-pointer"
                    >
                      <Sparkles className="w-4 h-4" />
                      <span>{applyBusy ? t('settings.applyingReferral') : t('settings.applyReferralCta')}</span>
                    </button>
                  </form>

                  {applyMsg ? <p className="text-xs font-semibold text-emerald-700 bg-emerald-50 p-2.5 rounded-xl border border-emerald-200">{applyMsg}</p> : null}
                  {applyError ? <p className="text-xs font-semibold text-rose-700 bg-rose-50 p-2.5 rounded-xl border border-rose-200">{applyError}</p> : null}
                </div>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Settings;
