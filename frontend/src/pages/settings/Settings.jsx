import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  User, Building, Palette, CreditCard, Users, Lock, Save, CheckCircle, Plus, GraduationCap, BookOpen, ImagePlus, Trash2, Wallet,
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
  downloadUsersTemplate,
  importUsersFile,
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
import ImportExcelButton from '../../components/ImportExcelButton';
import { formatImportResultMessage } from '../../services/excelImportService';
import { downloadBlob } from '../../utils/format';

const ROLE_KEYS = ['admin', 'accountant', 'teacher', 'surveillant', 'readonly'];

const VALID_TABS = new Set(['profile', 'school', 'classes', 'subjects', 'theme', 'users', 'finances', 'subscription']);

const Settings = () => {
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();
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
  });

  const [users, setUsers] = useState([]);
  const [usersLoading, setUsersLoading] = useState(false);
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
  const [logoBusy, setLogoBusy] = useState(false);
  const [themeColor, setThemeColor] = useState('#1B4FD8');
  const [themeBusy, setThemeBusy] = useState(false);
  const logoInputRef = useRef(null);

  const roleLabel = (role) => t(`roles.${role}`, { defaultValue: role });
  const roleHint = (role) => t(`roles.${role}Hint`, { defaultValue: '' });

  const isFirstSub = Boolean(
    subscription?.renewal_info?.is_first_payment
    && !subscription?.renewal_info?.has_used_trial,
  );

  const handleRenewCheckout = async () => {
    setRenewError('');
    setRenewBusy(true);
    try {
      const data = await checkoutSubscription({
        plan: renewOffer,
        duration_months: renewMonths,
        currency: 'XAF',
      });
      if (data?.authorization_url) {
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

  const tabs = useMemo(() => [
    { id: 'profile', label: t('settings.tabProfile'), icon: User },
    { id: 'school', label: t('settings.tabSchool'), icon: Building },
    { id: 'classes', label: t('settings.tabClasses'), icon: GraduationCap },
    { id: 'subjects', label: t('settings.tabSubjects'), icon: BookOpen },
    { id: 'theme', label: t('settings.tabTheme'), icon: Palette },
    { id: 'users', label: t('settings.tabUsers'), icon: Users },
    { id: 'finances', label: t('settings.tabFinances'), icon: Wallet },
    { id: 'subscription', label: t('settings.tabSubscription'), icon: CreditCard },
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
    if (activeTab === 'school' || activeTab === 'subscription' || activeTab === 'theme') {
      fetchSchoolProfile()
        .then((s) => {
          setSchool(s);
          setThemeColor(s.theme_color || '#1B4FD8');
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
      setError(
        d?.logo?.[0]
        || d?.error
        || t('settings.logoUploadFailed'),
      );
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

  const handleSaveTheme = async (e) => {
    e.preventDefault();
    setError('');
    setThemeBusy(true);
    try {
      const { data } = await api.patch('/schools/profile/', { theme_color: themeColor });
      setSchool(data);
      flashSaved();
    } catch (err) {
      setError(err?.response?.data?.theme_color?.[0] || err?.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setThemeBusy(false);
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
    // Keep staff roles only in this UI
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

  return (
    <div className="settings-page space-y-6 max-w-6xl mx-auto pb-4">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('settings.title')}</h1>
        <p className="text-gray-500 text-sm mt-1">
          {t('settings.lede')}
          {activeRole ? t('settings.currentRole', { role: roleLabel(activeRole) }) : ''}
        </p>
      </div>

      {error ? (
        <div className="bg-rose-50 text-rose-700 border border-rose-200 rounded-xl px-4 py-3 text-sm">
          {error}
        </div>
      ) : null}

      <div className="flex flex-col lg:flex-row gap-6 lg:gap-8">
        <div className="w-full lg:w-56 flex-shrink-0">
          <nav className="settings-tabs space-y-1 lg:sticky lg:top-4">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              if (tab.id === 'users' && !isAdmin) return null;
              if (tab.id === 'finances' && !isAdmin) return null;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => { setActiveTab(tab.id); setError(''); }}
                  className={`w-full flex items-center px-3.5 py-2.5 text-sm font-medium rounded-xl transition-all ${
                    activeTab === tab.id
                      ? 'bg-primary text-white shadow-md shadow-primary/25'
                      : 'text-slate-600 bg-white/70 border border-slate-200/80 hover:bg-slate-100 hover:text-slate-900 hover:border-slate-300'
                  }`}
                >
                  <Icon className={`w-4.5 h-4.5 mr-2.5 shrink-0 ${activeTab === tab.id ? 'text-white' : 'text-slate-400'}`} />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="flex-1 glass-light rounded-2xl overflow-hidden min-w-0">
          {activeTab === 'profile' && (
            <form onSubmit={handleSaveProfile} className="p-6 md:p-8 space-y-6 max-w-2xl">
              <h2 className="text-xl font-bold text-gray-900">{t('settings.tabProfile')}</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.firstName')}</label>
                  <input
                    value={profile.first_name}
                    onChange={(e) => setProfile((p) => ({ ...p, first_name: e.target.value }))}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.name')}</label>
                  <input
                    value={profile.last_name}
                    onChange={(e) => setProfile((p) => ({ ...p, last_name: e.target.value }))}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.email')}</label>
                  <input
                    type="email"
                    value={profile.email}
                    onChange={(e) => setProfile((p) => ({ ...p, email: e.target.value }))}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.phone')}</label>
                  <input
                    value={profile.phone}
                    onChange={(e) => setProfile((p) => ({ ...p, phone: e.target.value }))}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
                  />
                </div>
              </div>

              <div className="pt-6 border-t border-gray-100 space-y-4">
                <h3 className="font-bold text-gray-900 flex items-center">
                  <Lock className="w-5 h-5 mr-2 text-gray-400" /> {t('settings.security')}
                </h3>
                <input
                  type="password"
                  placeholder={t('settings.currentPassword')}
                  value={passwords.old_password}
                  onChange={(e) => setPasswords((p) => ({ ...p, old_password: e.target.value }))}
                  className="block w-full max-w-md px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
                />
                <input
                  type="password"
                  placeholder={t('settings.newPassword')}
                  value={passwords.new_password}
                  onChange={(e) => setPasswords((p) => ({ ...p, new_password: e.target.value }))}
                  className="block w-full max-w-md px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
                />
                <input
                  type="password"
                  placeholder={t('settings.confirmPassword')}
                  value={passwords.new_password2}
                  onChange={(e) => setPasswords((p) => ({ ...p, new_password2: e.target.value }))}
                  className="block w-full max-w-md px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
                />
              </div>

              <button
                type="submit"
                className={`px-6 py-2.5 rounded-lg font-medium text-sm flex items-center ${
                  isSaved ? 'bg-green-500 text-white' : 'bg-primary text-white'
                }`}
              >
                {isSaved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
                {isSaved ? t('common.saved') : t('common.save')}
              </button>
            </form>
          )}

          {activeTab === 'school' && (
            <form onSubmit={handleSaveSchool} className="p-5 md:p-7 space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <h2 className="text-lg font-bold text-gray-900">{t('settings.schoolInfoTitle')}</h2>
                  <p className="text-sm text-slate-500 mt-0.5">{t('settings.schoolInfoLede')}</p>
                </div>
                {school?.referral_code ? (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    <span className="uppercase tracking-wide text-slate-400 font-semibold">{t('settings.referralCode')}</span>
                    <p className="font-mono font-bold text-primary text-sm mt-0.5 tracking-wider">{school.referral_code}</p>
                  </div>
                ) : null}
              </div>
              {!isAdmin ? (
                <p className="text-sm text-amber-700 bg-amber-50 border border-amber-100 rounded-xl px-3 py-2">{t('settings.readOnlySchool')}</p>
              ) : null}

              <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 md:p-5">
                <div className="flex flex-col sm:flex-row sm:items-start gap-4">
                  <div className="shrink-0 w-24 h-24 rounded-xl bg-white border border-slate-200 flex items-center justify-center overflow-hidden shadow-sm">
                    {school?.logo_url ? (
                      <img
                        src={school.logo_url}
                        alt=""
                        className="max-w-full max-h-full object-contain p-1.5"
                      />
                    ) : (
                      <ImagePlus className="w-8 h-8 text-slate-300" aria-hidden />
                    )}
                  </div>
                  <div className="min-w-0 flex-1 space-y-2">
                    <h3 className="text-sm font-bold text-gray-900">{t('settings.logoTitle')}</h3>
                    <p className="text-xs text-slate-500 leading-relaxed">{t('settings.logoLede')}</p>
                    <p className="text-[11px] text-slate-400">{t('settings.logoHint')}</p>
                    {isAdmin ? (
                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        <input
                          ref={logoInputRef}
                          type="file"
                          accept="image/*,.heic,.heif,.avif"
                          className="hidden"
                          onChange={handleLogoUpload}
                        />
                        <button
                          type="button"
                          disabled={logoBusy}
                          onClick={() => logoInputRef.current?.click()}
                          className="inline-flex items-center px-3 py-2 rounded-lg text-sm font-medium bg-primary text-white disabled:opacity-60"
                        >
                          <ImagePlus className="w-4 h-4 mr-1.5" />
                          {logoBusy
                            ? t('settings.logoUploading')
                            : (school?.logo_url ? t('settings.logoChange') : t('settings.logoUpload'))}
                        </button>
                        {school?.logo_url ? (
                          <button
                            type="button"
                            disabled={logoBusy}
                            onClick={handleLogoRemove}
                            className="inline-flex items-center px-3 py-2 rounded-lg text-sm font-medium text-rose-700 bg-rose-50 border border-rose-100 hover:bg-rose-100 disabled:opacity-60"
                          >
                            <Trash2 className="w-4 h-4 mr-1.5" />
                            {t('settings.logoRemove')}
                          </button>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('settings.schoolName')}</label>
                  <input
                    value={schoolForm.name}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, name: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('settings.schoolYear')}</label>
                  <AcademicYearPicker
                    isAdmin={isAdmin}
                    currentYear={schoolForm.current_year}
                    onChanged={(label) => setSchoolForm((s) => ({ ...s, current_year: label }))}
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('settings.city')}</label>
                  <input
                    value={schoolForm.city}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, city: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('settings.country')}</label>
                  <input
                    value={schoolForm.country}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, country: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('common.phone')}</label>
                  <input
                    value={schoolForm.phone}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, phone: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('common.email')}</label>
                  <input
                    value={schoolForm.email}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, email: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('settings.payMode')}</label>
                  <select
                    value={schoolForm.mode_paie || 'fixe'}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, mode_paie: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  >
                    <option value="fixe">{t('settings.payModeFixed')}</option>
                    <option value="horaire">{t('settings.payModeHourly')}</option>
                  </select>
                  <p className="text-xs text-slate-500 mt-1.5">{t('settings.payModeHint')}</p>
                </div>
                <div className="md:col-span-1">
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('settings.bulletinMode')}</label>
                  <select
                    value={schoolForm.mode_bulletin || 'trimestriel'}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, mode_bulletin: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  >
                    <option value="trimestriel">{t('settings.bulletinModeTrimestral')}</option>
                    <option value="sequentiel">{t('settings.bulletinModeSequential')}</option>
                  </select>
                  <p className="text-xs text-slate-500 mt-1.5">{t('settings.bulletinModeHint')}</p>
                </div>
                <div className="md:col-span-1">
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t('settings.admissionThreshold')}</label>
                  <input
                    type="number"
                    min="0"
                    max="20"
                    step="0.01"
                    value={schoolForm.seuil_admission}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, seuil_admission: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/15 disabled:bg-slate-50"
                  />
                  <p className="text-xs text-slate-500 mt-1.5">{t('settings.admissionThresholdHint')}</p>
                </div>
                <PeriodesSettings
                  isAdmin={isAdmin}
                  anneeScolaire={schoolForm.current_year || activeSchool?.current_year || ''}
                />
              </div>
              {isAdmin ? (
                <div className="pt-2 flex justify-end">
                  <button
                    type="submit"
                    className={`px-5 py-2.5 rounded-xl font-medium text-sm inline-flex items-center shadow-sm ${
                      isSaved ? 'bg-green-500 text-white' : 'bg-primary text-white shadow-primary/25'
                    }`}
                  >
                    {isSaved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
                    {isSaved ? t('common.saved') : t('common.save')}
                  </button>
                </div>
              ) : null}
            </form>
          )}

          {activeTab === 'classes' && (
            <ClassStructureSettings
              isAdmin={isAdmin}
              currentYear={schoolForm.current_year || school?.current_year}
            />
          )}

          {activeTab === 'subjects' && (
            <SubjectStructureSettings isAdmin={isAdmin} />
          )}

          {activeTab === 'theme' && (
            <form onSubmit={handleSaveTheme} className="p-6 md:p-8 space-y-6">
              <div>
                <h2 className="text-xl font-bold text-gray-900 mb-2">{t('settings.themeTitle')}</h2>
                <p className="text-sm text-gray-500">{t('settings.themeLede')}</p>
              </div>

              <div className="flex flex-wrap items-center gap-4">
                <label className="block">
                  <span className="block text-sm font-medium text-gray-700 mb-2">
                    {t('settings.themeColorLabel')}
                  </span>
                  <input
                    type="color"
                    value={themeColor}
                    onChange={(e) => setThemeColor(e.target.value)}
                    disabled={!isAdmin}
                    className="h-12 w-20 rounded-lg border border-gray-200 cursor-pointer disabled:opacity-60"
                  />
                </label>
                <div className="flex items-center gap-3">
                  <span
                    className="inline-block w-10 h-10 rounded-xl border border-gray-200 shadow-sm"
                    style={{ background: themeColor }}
                    aria-hidden="true"
                  />
                  <code className="text-sm text-gray-600 font-mono">{themeColor.toUpperCase()}</code>
                </div>
              </div>

              {!isAdmin ? (
                <p className="text-sm text-amber-700 bg-amber-50 border border-amber-100 rounded-lg px-3 py-2">
                  {t('settings.themeAdminOnly')}
                </p>
              ) : (
                <button
                  type="submit"
                  disabled={themeBusy}
                  className={`px-5 py-2.5 rounded-xl font-medium text-sm inline-flex items-center shadow-sm ${
                    isSaved ? 'bg-green-500 text-white' : 'bg-primary text-white shadow-primary/25'
                  }`}
                >
                  {isSaved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
                  {themeBusy ? t('common.loading') : isSaved ? t('common.saved') : t('common.save')}
                </button>
              )}
            </form>
          )}

          {activeTab === 'users' && isAdmin && (
            <div className="p-6 md:p-8">
              <div className="flex justify-between items-center mb-6 flex-wrap gap-3">
                <h2 className="text-xl font-bold text-gray-900">{t('settings.usersTitle')}</h2>
                <div className="flex flex-wrap items-center gap-2">
                  <ImportExcelButton
                    label={t('common.importExcel')}
                    importingLabel={t('common.importing')}
                    templateLabel={t('common.importTemplate')}
                    onImport={async (file) => {
                      try {
                        const result = await importUsersFile(file);
                        alert(formatImportResultMessage(result, t));
                        setUsersLoading(true);
                        fetchSchoolUsers()
                          .then(setUsers)
                          .catch(() => setUsers([]))
                          .finally(() => setUsersLoading(false));
                      } catch (err) {
                        const data = err?.response?.data;
                        alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
                      }
                    }}
                    onDownloadTemplate={async () => {
                      const blob = await downloadUsersTemplate();
                      downloadBlob(blob, 'template_import_utilisateurs.xlsx');
                    }}
                  />
                  <button
                    type="button"
                    onClick={() => setShowAddUser((v) => !v)}
                    className="bg-primary text-white px-4 py-2 rounded-lg font-medium text-sm flex items-center"
                  >
                    <Plus className="w-4 h-4 mr-1" />
                    {t('common.add')}
                  </button>
                </div>
              </div>

              {showAddUser ? (
                <form onSubmit={handleCreateUser} className="mb-6 p-4 border border-gray-200 rounded-xl space-y-3 bg-gray-50">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <input
                      required
                      placeholder={t('settings.placeholderUsername')}
                      value={newUser.username}
                      onChange={(e) => setNewUser((u) => ({ ...u, username: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                    <input
                      placeholder={t('common.email')}
                      type="email"
                      value={newUser.email}
                      onChange={(e) => setNewUser((u) => ({ ...u, email: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                    <input
                      placeholder={t('common.firstName')}
                      value={newUser.first_name}
                      onChange={(e) => setNewUser((u) => ({ ...u, first_name: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                    <input
                      placeholder={t('common.name')}
                      value={newUser.last_name}
                      onChange={(e) => setNewUser((u) => ({ ...u, last_name: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                    <select
                      value={newUser.role}
                      onChange={(e) => setNewUser((u) => ({ ...u, role: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    >
                      {ROLE_KEYS.map((k) => (
                        <option key={k} value={k} title={roleHint(k)}>{roleLabel(k)}</option>
                      ))}
                    </select>
                    <input
                      required
                      type="password"
                      placeholder={t('common.password')}
                      value={newUser.password}
                      onChange={(e) => setNewUser((u) => ({ ...u, password: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                    <input
                      required
                      type="password"
                      placeholder={t('settings.placeholderConfirm')}
                      value={newUser.password2}
                      onChange={(e) => setNewUser((u) => ({ ...u, password2: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                  </div>
                  <button type="submit" className="bg-primary text-white px-4 py-2 rounded-lg text-sm">
                    {t('settings.createUser')}
                  </button>
                </form>
              ) : null}

              {usersLoading ? (
                <p className="text-sm text-gray-500">{t('common.loading')}</p>
              ) : users.length === 0 ? (
                <p className="text-sm text-gray-500">{t('settings.noUsers')}</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm">
                    <thead>
                      <tr className="text-left text-gray-500 border-b">
                        <th className="py-2 pr-4">{t('settings.colUser')}</th>
                        <th className="py-2 pr-4">{t('common.email')}</th>
                        <th className="py-2 pr-4">{t('settings.colRole')}</th>
                        <th className="py-2">{t('common.actions')}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {users.map((u) => (
                        <tr key={u.id} className="border-b border-gray-50">
                          <td className="py-3 pr-4 font-medium">
                            {u.first_name || u.last_name
                              ? `${u.first_name} ${u.last_name}`.trim()
                              : u.username}
                            <span className="block text-xs text-gray-400">@{u.username}</span>
                          </td>
                          <td className="py-3 pr-4">{u.email || '—'}</td>
                          <td className="py-3 pr-4">
                            <div className="flex flex-wrap gap-x-3 gap-y-1">
                              {ROLE_KEYS.map((k) => {
                                const roles = Array.isArray(u.school_roles) && u.school_roles.length
                                  ? u.school_roles
                                  : (u.school_role ? [u.school_role] : []);
                                return (
                                  <label
                                    key={k}
                                    className="inline-flex items-center gap-1 text-xs text-slate-700"
                                    title={roleHint(k)}
                                  >
                                    <input
                                      type="checkbox"
                                      checked={roles.includes(k)}
                                      onChange={(e) => handleRolesToggle(u.id, k, e.target.checked)}
                                      className="rounded border-slate-300 text-primary"
                                    />
                                    {roleLabel(k)}
                                  </label>
                                );
                              })}
                            </div>
                          </td>
                          <td className="py-3">
                            <div className="flex flex-wrap items-center gap-3">
                              <button
                                type="button"
                                onClick={() => {
                                  setPwdResetUser(u);
                                  setPwdResetForm({ password: '', password2: '' });
                                  setError('');
                                }}
                                className="text-primary hover:underline text-xs"
                              >
                                {t('settings.resetPassword')}
                              </button>
                              {u.id !== user?.id ? (
                                <button
                                  type="button"
                                  onClick={() => handleRemoveUser(u.id)}
                                  className="text-rose-600 hover:underline text-xs"
                                >
                                  {t('settings.removeUser')}
                                </button>
                              ) : (
                                <span className="text-xs text-gray-400">{t('common.you')}</span>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <p className="text-xs text-gray-400 mt-4">
                {t('settings.usersNote')}
              </p>

              {pwdResetUser ? (
                <form
                  onSubmit={handleSetUserPassword}
                  className="mt-6 p-4 border border-gray-200 rounded-xl space-y-3 bg-gray-50"
                >
                  <h3 className="font-semibold text-gray-900">
                    {t('settings.resetPasswordTitle', {
                      name: pwdResetUser.first_name || pwdResetUser.username,
                    })}
                  </h3>
                  <p className="text-xs text-gray-500">{t('settings.resetPasswordHint')}</p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <input
                      required
                      type="password"
                      placeholder={t('common.password')}
                      value={pwdResetForm.password}
                      onChange={(e) => setPwdResetForm((p) => ({ ...p, password: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                    <input
                      required
                      type="password"
                      placeholder={t('settings.placeholderConfirm')}
                      value={pwdResetForm.password2}
                      onChange={(e) => setPwdResetForm((p) => ({ ...p, password2: e.target.value }))}
                      className="px-3 py-2 border rounded-lg text-sm"
                    />
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="submit"
                      disabled={pwdResetBusy}
                      className="bg-primary text-white px-4 py-2 rounded-lg text-sm disabled:opacity-50"
                    >
                      {pwdResetBusy ? t('common.loading') : t('settings.resetPasswordSave')}
                    </button>
                    <button
                      type="button"
                      onClick={() => setPwdResetUser(null)}
                      className="px-4 py-2 rounded-lg text-sm border border-gray-200"
                    >
                      {t('common.cancel')}
                    </button>
                  </div>
                </form>
              ) : null}
            </div>
          )}

          {activeTab === 'finances' && isAdmin && (
            <div className="p-5 md:p-7">
              <FeeTypesSettings />
            </div>
          )}

          {activeTab === 'subscription' && (
            <div className="p-5 md:p-7 space-y-5">
              <div className="border-b border-slate-100 pb-4">
                <h2 className="text-lg font-bold text-gray-900">{t('settings.subscriptionTitle')}</h2>
                <p className="text-sm text-slate-500 mt-0.5">{t('settings.subscriptionCardSub')}</p>
              </div>
              {subscription ? (
                <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-primary to-primary-hover p-5 text-white shadow-lg shadow-primary/20">
                  <div className="flex flex-wrap items-end justify-between gap-3">
                    <div>
                      <p className="text-white/75 text-xs font-semibold uppercase tracking-wide mb-1">{t('settings.currentPlan')}</p>
                      <h3 className="text-xl font-bold tracking-tight">
                        {subscription.plan_display || subscription.plan}
                      </h3>
                    </div>
                    <p className="text-sm text-white/90 font-medium">
                      {subscription.is_currently_active
                        ? t('settings.subscriptionActive', { days: subscription.days_remaining })
                        : subscription.is_in_grace_period
                          ? t('settings.subscriptionGrace', { days: subscription.grace_days_remaining })
                          : t('settings.subscriptionExpired')}
                    </p>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-slate-500">{t('settings.noSubscription')}</p>
              )}
              {(effectiveRole === 'admin' || activeRole === 'admin') && subscription ? (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4">
                  <div>
                    <h3 className="font-bold text-gray-900">{t('settings.renewCta')}</h3>
                    <p className="text-sm text-slate-500 mt-1">{t('settings.renewHint')}</p>
                  </div>
                  <PricingSelector
                    selectedMonths={renewMonths}
                    onSelectMonths={setRenewMonths}
                    offer={renewOffer}
                    onOfferChange={setRenewOffer}
                    allowMonthlyClassic
                    isFirstSubscription={isFirstSub}
                  />
                  {renewError ? (
                    <p className="text-sm text-red-600">{renewError}</p>
                  ) : null}
                  <button
                    type="button"
                    disabled={renewBusy}
                    onClick={handleRenewCheckout}
                    className="w-full sm:w-auto inline-flex justify-center items-center px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-medium shadow-md shadow-primary/25 disabled:opacity-50"
                  >
                    {renewBusy ? t('settings.renewing') : t('settings.renewCta')}
                  </button>
                </div>
              ) : null}
              {school?.referral_code ? (
                <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-bold text-gray-900">{t('settings.referralTitle')}</h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {t('settings.referralProgress', {
                        count: school.referral_progress?.count ?? school.referral_count ?? 0,
                      })}
                    </p>
                    {referralInfo?.referred_by ? (
                      <p className="text-xs text-emerald-700 mt-1">
                        {t('settings.referredBy', { name: referralInfo.referred_by })}
                      </p>
                    ) : null}
                  </div>
                  <div className="bg-white border border-slate-200 px-3 py-2 rounded-xl font-mono font-bold tracking-widest text-primary text-sm">
                    {school.referral_code}
                  </div>
                </div>
              ) : null}
              {(effectiveRole === 'admin' || activeRole === 'admin') && !referralInfo?.referred_by ? (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
                  <div>
                    <h3 className="font-bold text-gray-900">{t('settings.applyReferralTitle')}</h3>
                    <p className="text-sm text-slate-500 mt-1">{t('settings.applyReferralHint')}</p>
                  </div>
                  <form onSubmit={handleApplyReferral} className="flex flex-wrap gap-2 items-end">
                    <div className="flex-1 min-w-[12rem]">
                      <label className="block text-xs font-medium text-slate-500 mb-1">
                        {t('settings.applyReferralLabel')}
                      </label>
                      <input
                        value={applyCode}
                        onChange={(e) => setApplyCode(e.target.value.toUpperCase())}
                        maxLength={12}
                        placeholder={t('settings.applyReferralPlaceholder')}
                        className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-mono tracking-wider uppercase"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={applyBusy || applyCode.trim().length < 6}
                      className="inline-flex justify-center items-center px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-medium disabled:opacity-50"
                    >
                      {applyBusy ? t('settings.applyingReferral') : t('settings.applyReferralCta')}
                    </button>
                  </form>
                  {applyMsg ? <p className="text-sm text-emerald-700">{applyMsg}</p> : null}
                  {applyError ? <p className="text-sm text-red-600">{applyError}</p> : null}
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
