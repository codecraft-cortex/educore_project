import React, { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  User, Building, Palette, CreditCard, Users, Lock, Save, CheckCircle, Plus, GraduationCap, BookOpen,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import {
  fetchSchoolUsers,
  createSchoolUser,
  updateSchoolUser,
  removeSchoolUser,
  updateMyProfile,
  changeMyPassword,
} from '../../services/authService';
import {
  fetchSchoolProfile,
  fetchSubscription,
} from '../../services/dashboardService';
import api from '../../services/api';
import ClassStructureSettings from './ClassStructureSettings';
import SubjectStructureSettings from './SubjectStructureSettings';

const ROLE_KEYS = ['admin', 'accountant', 'teacher', 'readonly'];

const VALID_TABS = new Set(['profile', 'school', 'classes', 'subjects', 'theme', 'users', 'subscription']);

const Settings = () => {
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();
  const { user, updateUser, activeSchool, activeRole, effectiveRole, selectSchool } = useAuth();
  const tabFromQuery = searchParams.get('tab');
  const [activeTab, setActiveTab] = useState(
    VALID_TABS.has(tabFromQuery) ? tabFromQuery : 'profile',
  );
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
  });

  const [users, setUsers] = useState([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [showAddUser, setShowAddUser] = useState(false);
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

  const roleLabel = (role) => t(`roles.${role}`, { defaultValue: role });

  const tabs = useMemo(() => [
    { id: 'profile', label: t('settings.tabProfile'), icon: User },
    { id: 'school', label: t('settings.tabSchool'), icon: Building },
    { id: 'classes', label: t('settings.tabClasses'), icon: GraduationCap },
    { id: 'subjects', label: t('settings.tabSubjects'), icon: BookOpen },
    { id: 'theme', label: t('settings.tabTheme'), icon: Palette },
    { id: 'users', label: t('settings.tabUsers'), icon: Users },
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
          });
        })
        .catch(() => {});
    }
    if (activeTab === 'subscription') {
      fetchSubscription()
        .then((d) => setSubscription(d.subscription || d))
        .catch(() => setSubscription(null));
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

  const handleRoleChange = async (userId, role) => {
    setError('');
    try {
      const updated = await updateSchoolUser(userId, { school_role: role });
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
      if (userId === user?.id && activeSchool?.id) {
        await selectSchool(activeSchool.id);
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

  const isAdmin = ['admin', 'super_admin'].includes(effectiveRole);

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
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

      <div className="flex flex-col lg:flex-row gap-8">
        <div className="w-full lg:w-64 flex-shrink-0">
          <nav className="space-y-1">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              if (tab.id === 'users' && !isAdmin) return null;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => { setActiveTab(tab.id); setError(''); }}
                  className={`w-full flex items-center px-4 py-3 text-sm font-medium rounded-xl transition-all ${
                    activeTab === tab.id
                      ? 'bg-primary text-white shadow-md shadow-primary/25'
                      : 'text-slate-600 bg-white/70 border border-slate-200/80 hover:bg-slate-100 hover:text-slate-900 hover:border-slate-300'
                  }`}
                >
                  <Icon className={`w-5 h-5 mr-3 ${activeTab === tab.id ? 'text-white' : 'text-slate-400'}`} />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="flex-1 glass-light rounded-2xl overflow-hidden">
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
            <form onSubmit={handleSaveSchool} className="p-6 md:p-8 space-y-6 max-w-2xl">
              <h2 className="text-xl font-bold text-gray-900">{t('settings.schoolInfoTitle')}</h2>
              {!isAdmin ? (
                <p className="text-sm text-gray-500">{t('settings.readOnlySchool')}</p>
              ) : null}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.schoolName')}</label>
                <input
                  value={schoolForm.name}
                  onChange={(e) => setSchoolForm((s) => ({ ...s, name: e.target.value }))}
                  disabled={!isAdmin}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm disabled:bg-gray-50"
                />
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.schoolYear')}</label>
                  <input
                    value={schoolForm.current_year}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, current_year: e.target.value }))}
                    disabled={!isAdmin}
                    placeholder="2025-2026"
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm disabled:bg-gray-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.city')}</label>
                  <input
                    value={schoolForm.city}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, city: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm disabled:bg-gray-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.country')}</label>
                  <input
                    value={schoolForm.country}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, country: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm disabled:bg-gray-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.phone')}</label>
                  <input
                    value={schoolForm.phone}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, phone: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm disabled:bg-gray-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.email')}</label>
                  <input
                    value={schoolForm.email}
                    onChange={(e) => setSchoolForm((s) => ({ ...s, email: e.target.value }))}
                    disabled={!isAdmin}
                    className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm disabled:bg-gray-50"
                  />
                </div>
              </div>
              {school?.referral_code ? (
                <p className="text-sm text-gray-500">
                  {t('settings.referralCode')} : <strong className="font-mono">{school.referral_code}</strong>
                </p>
              ) : null}
              {isAdmin ? (
                <button
                  type="submit"
                  className={`px-6 py-2.5 rounded-lg font-medium text-sm flex items-center ${
                    isSaved ? 'bg-green-500 text-white' : 'bg-primary text-white'
                  }`}
                >
                  {isSaved ? <CheckCircle className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
                  {isSaved ? t('common.saved') : t('common.save')}
                </button>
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
            <div className="p-6 md:p-8">
              <h2 className="text-xl font-bold text-gray-900 mb-2">{t('settings.themeTitle')}</h2>
              <p className="text-sm text-gray-500">
                {t('settings.themeLede', {
                  color: school?.theme_color || activeSchool?.theme_color || '#1B4FD8',
                })}
              </p>
            </div>
          )}

          {activeTab === 'users' && isAdmin && (
            <div className="p-6 md:p-8">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-xl font-bold text-gray-900">{t('settings.usersTitle')}</h2>
                <button
                  type="button"
                  onClick={() => setShowAddUser((v) => !v)}
                  className="bg-primary text-white px-4 py-2 rounded-lg font-medium text-sm flex items-center"
                >
                  <Plus className="w-4 h-4 mr-1" />
                  {t('common.add')}
                </button>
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
                        <option key={k} value={k}>{roleLabel(k)}</option>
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
                            <select
                              value={u.school_role || 'readonly'}
                              onChange={(e) => handleRoleChange(u.id, e.target.value)}
                              className="px-2 py-1 border rounded-lg text-sm"
                            >
                              {ROLE_KEYS.map((k) => (
                                <option key={k} value={k}>{roleLabel(k)}</option>
                              ))}
                            </select>
                          </td>
                          <td className="py-3">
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
            </div>
          )}

          {activeTab === 'subscription' && (
            <div className="p-6 md:p-8 space-y-6">
              <h2 className="text-xl font-bold text-gray-900">{t('settings.subscriptionTitle')}</h2>
              {subscription ? (
                <div className="bg-gradient-to-br from-primary to-primary-hover rounded-2xl p-6 text-white shadow-lg">
                  <p className="text-primary-100 font-medium mb-1">{t('settings.currentPlan')}</p>
                  <h3 className="text-2xl font-bold">
                    {subscription.plan_display || subscription.plan}
                  </h3>
                  <p className="text-sm text-primary-100 mt-2">
                    {subscription.is_currently_active
                      ? t('settings.subscriptionActive', { days: subscription.days_remaining })
                      : subscription.is_in_grace_period
                        ? t('settings.subscriptionGrace', { days: subscription.grace_days_remaining })
                        : t('settings.subscriptionExpired')}
                  </p>
                </div>
              ) : (
                <p className="text-sm text-gray-500">{t('settings.noSubscription')}</p>
              )}
              {school?.referral_code ? (
                <div className="bg-white border border-gray-200 rounded-xl p-6">
                  <h3 className="font-bold text-gray-900 mb-2">{t('settings.referralCode')}</h3>
                  <div className="bg-gray-100 px-4 py-3 rounded-lg font-mono font-bold tracking-widest inline-block">
                    {school.referral_code}
                  </div>
                  <p className="text-sm text-gray-500 mt-3">
                    {t('settings.referralProgress', {
                      count: school.referral_progress?.count ?? school.referral_count ?? 0,
                    })}
                  </p>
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
