import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Edit, Phone, Calendar, CreditCard, AlertCircle, ArrowRightLeft, Save, Loader2, X, CheckCircle } from 'lucide-react';
import { fetchStudentDetail, updateStudent } from '../../services/studentService';
import { fetchClassesList } from '../../services/classesService';
import api from '../../services/api';
import {
  fetchPortalLinkStatus,
  invitePortalParent,
  linkPortalAccount,
  unlinkPortalAccount,
} from '../../services/portalService';
import { useAuth } from '../../context/AuthContext';
import { dateLocaleFromI18n } from '../../utils/format';

const StudentDetail = () => {
  const { t, i18n } = useTranslation();
  const { effectiveRole } = useAuth();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const { id } = useParams();
  const navigate = useNavigate();
  const canManageStudents = effectiveRole !== 'teacher';
  const canRecordPayment = ['admin', 'accountant'].includes(effectiveRole);
  const canManagePortal = effectiveRole === 'admin';
  const [student, setStudent] = useState(null);
  const [payments, setPayments] = useState([]);
  const [portalStatus, setPortalStatus] = useState(null);
  const [schoolUsers, setSchoolUsers] = useState([]);
  const [linkUserId, setLinkUserId] = useState('');
  const [linkRole, setLinkRole] = useState('student');
  const [portalBusy, setPortalBusy] = useState(false);
  const [portalMsg, setPortalMsg] = useState('');
  const [inviteForm, setInviteForm] = useState({
    email: '',
    first_name: '',
    last_name: '',
    password: '',
  });
  const [inviteResult, setInviteResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Quick class/stream switcher
  const [isSwitchingClass, setIsSwitchingClass] = useState(false);
  const [schoolClasses, setSchoolClasses] = useState([]);
  const [targetClassId, setTargetClassId] = useState('');
  const [savingClass, setSavingClass] = useState(false);
  const [classSwitchMsg, setClassSwitchMsg] = useState('');
  const [classSwitchErr, setClassSwitchErr] = useState('');

  const openClassSwitcher = async () => {
    setIsSwitchingClass((v) => !v);
    setClassSwitchErr('');
    if (schoolClasses.length === 0) {
      try {
        const data = await fetchClassesList({ active: true });
        setSchoolClasses(Array.isArray(data) ? data : data?.results || []);
      } catch {
        /* ignore */
      }
    }
  };

  const handleQuickClassSwitch = async () => {
    if (!targetClassId || !student?.id) return;
    setSavingClass(true);
    setClassSwitchErr('');
    setClassSwitchMsg('');
    try {
      const updated = await updateStudent(student.id, { classe: Number(targetClassId) });
      const chosen = schoolClasses.find((c) => String(c.id) === String(targetClassId));
      setStudent((prev) => ({
        ...prev,
        ...(updated || {}),
        classe: Number(targetClassId),
        classe_nom: updated?.classe_nom || chosen?.nom || prev.classe_nom,
        niveau_nom: updated?.niveau_nom || chosen?.niveau_nom || prev.niveau_nom,
        pending_orientation: null,
      }));
      setIsSwitchingClass(false);
      setTargetClassId('');
      setClassSwitchMsg(t('finances.classSwitchSuccess', 'Classe mise à jour avec succès'));
      setTimeout(() => setClassSwitchMsg(''), 4000);
    } catch (err) {
      setClassSwitchErr(err.response?.data?.detail || err.message || t('errors.generic'));
    } finally {
      setSavingClass(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const [s, tx] = await Promise.all([
          fetchStudentDetail(id),
          api.get('/finances/transactions/', {
            params: { student: id, page_size: 10, ordering: '-created_at' },
          }).then((r) => r.data).catch(() => ({ results: [] })),
        ]);
        if (cancelled) return;
        setStudent(s);
        setPayments(tx?.results ?? (Array.isArray(tx) ? tx : []));
      } catch {
        if (!cancelled) setError(t('errors.studentNotFound'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [id, t]);

  const loadPortalStatus = async () => {
    if (!canManagePortal) return;
    try {
      const [status, users] = await Promise.all([
        fetchPortalLinkStatus(id),
        api.get('/auth/users/').then((r) => r.data).catch(() => []),
      ]);
      setPortalStatus(status);
      setSchoolUsers(Array.isArray(users) ? users : []);
    } catch {
      setPortalStatus(null);
    }
  };

  useEffect(() => {
    loadPortalStatus();
  }, [id, canManagePortal]);

  const handlePortalLink = async (e) => {
    e.preventDefault();
    if (!linkUserId) return;
    setPortalBusy(true);
    setPortalMsg('');
    try {
      await linkPortalAccount({
        user_id: Number(linkUserId),
        student_id: Number(id),
        role: linkRole,
      });
      setPortalMsg(t('portal.linkSuccess'));
      setLinkUserId('');
      await loadPortalStatus();
    } catch (err) {
      setPortalMsg(err.response?.data?.error || t('portal.linkError'));
    } finally {
      setPortalBusy(false);
    }
  };

  const handlePortalUnlink = async (userId, role) => {
    setPortalBusy(true);
    setPortalMsg('');
    try {
      await unlinkPortalAccount({
        user_id: userId,
        student_id: Number(id),
        role,
      });
      setPortalMsg(t('portal.unlinkSuccess'));
      await loadPortalStatus();
    } catch {
      setPortalMsg(t('portal.linkError'));
    } finally {
      setPortalBusy(false);
    }
  };

  const handleInviteParent = async (e) => {
    e.preventDefault();
    if (!inviteForm.email.trim()) return;
    setPortalBusy(true);
    setPortalMsg('');
    setInviteResult(null);
    try {
      const result = await invitePortalParent({
        student_id: Number(id),
        email: inviteForm.email.trim(),
        first_name: inviteForm.first_name.trim(),
        last_name: inviteForm.last_name.trim(),
        ...(inviteForm.password ? { password: inviteForm.password } : {}),
      });
      setInviteResult(result);
      setPortalMsg(result.message || t('portal.inviteSuccess'));
      setInviteForm({ email: '', first_name: '', last_name: '', password: '' });
      await loadPortalStatus();
    } catch (err) {
      const d = err.response?.data;
      setPortalMsg(d?.error || d?.password?.[0] || t('portal.inviteError'));
    } finally {
      setPortalBusy(false);
    }
  };

  const getStatusLabel = (status) => {
    const key = {
      active: 'common.active',
      inactive: 'common.inactive',
      transferred: 'students.statusTransferred',
      graduated: 'students.statusGraduated',
      pending: 'students.statusPending',
      expelled: 'students.statusExpelled',
      suspended: 'students.statusSuspended',
    }[status];
    return key ? t(key) : status;
  };

  const formatAmount = (value) =>
    `${new Intl.NumberFormat(dateLocale).format(value || 0)} FCFA`;

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-gray-500">
        {t('common.loading')}
      </div>
    );
  }

  if (error || !student) {
    return (
      <div className="max-w-lg mx-auto py-16 text-center space-y-4">
        <AlertCircle className="w-10 h-10 text-rose-400 mx-auto" />
        <p className="text-gray-700">{error || t('errors.studentNotFound')}</p>
        <Link to="/students" className="text-primary font-medium hover:underline">
          {t('common.backToList')}
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div className="flex items-center space-x-4">
          <button
            type="button"
            onClick={() => navigate('/students')}
            className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 transition-colors text-gray-500"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center">
              {t('students.detailTitle')}
              <span className="ml-3 px-3 py-1 rounded-full bg-primary/10 text-primary text-xs font-bold uppercase tracking-wider">
                {student.matricule}
              </span>
            </h1>
          </div>
        </div>
        <div className="flex space-x-3">
          {canManageStudents ? (
            <Link
              to={`/students/${id}/edit`}
              className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center"
            >
              <Edit className="w-4 h-4 mr-2" />
              {t('common.edit')}
            </Link>
          ) : null}
          {canRecordPayment ? (
            <Link
              to={`/finances/new?student=${id}`}
              className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center"
            >
              <CreditCard className="w-4 h-4 mr-2" />
              {t('students.recordPayment')}
            </Link>
          ) : null}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-6">
          <div className="glass-light rounded-2xl overflow-hidden">
            <div className="h-24 bg-gradient-to-r from-primary/80 to-secondary/80" />
            <div className="px-6 pb-6 relative">
              <div className="flex justify-center -mt-12 mb-4">
                <div className="w-24 h-24 rounded-full bg-white p-1 shadow-md">
                  {student.photo ? (
                    <img
                      src={student.photo}
                      alt=""
                      className="w-full h-full rounded-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-3xl">
                      {(student.prenom || '?')[0]}{(student.nom || '?')[0]}
                    </div>
                  )}
                </div>
              </div>
              <div className="text-center">
                <h2 className="text-xl font-bold text-gray-900">
                  {student.prenom} {student.nom}
                </h2>
                <p className="text-sm text-gray-500 mt-1">
                  {student.pending_orientation ? (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300">
                      ⏳ {t('finances.pendingOrientationBadge', {
                        level: student.pending_orientation.target_level_label || '',
                        defaultValue: `Admis en ${student.pending_orientation.target_level_label || 'classe sup.'} · Choix de classe requis`,
                      })}
                    </span>
                  ) : (
                    <>
                      {student.classe_nom || t('common.withoutClass')}
                      {student.niveau_nom ? ` · ${student.niveau_nom}` : ''}
                    </>
                  )}
                </p>
                {canManageStudents && (
                  <div className="mt-2">
                    <button
                      type="button"
                      onClick={openClassSwitcher}
                      className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-primary/5 border border-primary/20 text-primary text-xs font-semibold hover:bg-primary/10 transition-colors"
                    >
                      <ArrowRightLeft className="w-3.5 h-3.5" />
                      {t('finances.changeClassStream', 'Changer de classe / filière')}
                    </button>
                  </div>
                )}
                {isSwitchingClass && (
                  <div className="mt-3 p-3 rounded-xl bg-slate-50 border border-slate-200 text-left space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-slate-700">
                        {t('finances.quickSwitchClassTitle', 'Réaffecter l’élève vers une autre classe :')}
                      </span>
                      <button
                        type="button"
                        onClick={() => setIsSwitchingClass(false)}
                        className="text-slate-400 hover:text-slate-600"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                    <select
                      value={targetClassId}
                      onChange={(e) => setTargetClassId(e.target.value)}
                      disabled={savingClass}
                      className="w-full text-xs border border-slate-300 rounded-lg px-2.5 py-2 bg-white text-slate-800 focus:ring-primary focus:border-primary"
                    >
                      <option value="">{t('finances.selectTargetClass', '-- Sélectionner une classe cible --')}</option>
                      {schoolClasses.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.nom} {c.code && c.code !== c.nom ? `(${c.code})` : ''}
                        </option>
                      ))}
                    </select>
                    {classSwitchErr && (
                      <p className="text-xs text-red-600">{classSwitchErr}</p>
                    )}
                    <div className="flex items-center justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setIsSwitchingClass(false)}
                        className="px-2.5 py-1.5 text-xs font-medium rounded-lg text-slate-600 bg-slate-200/70 hover:bg-slate-200"
                      >
                        {t('common.cancel', 'Annuler')}
                      </button>
                      <button
                        type="button"
                        disabled={!targetClassId || savingClass}
                        onClick={handleQuickClassSwitch}
                        className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold rounded-lg bg-primary text-white hover:bg-primary-hover disabled:opacity-50"
                      >
                        {savingClass ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
                        {t('common.save', 'Enregistrer')}
                      </button>
                    </div>
                  </div>
                )}
                {classSwitchMsg && (
                  <div className="mt-2 px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-medium inline-flex items-center gap-1.5">
                    <CheckCircle className="w-3.5 h-3.5 shrink-0" />
                    <span>{classSwitchMsg}</span>
                  </div>
                )}
                <span className="inline-block mt-3 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 text-xs font-semibold">
                  {getStatusLabel(student.status)}
                </span>
              </div>
            </div>
          </div>

          <div className="glass-light rounded-2xl p-6 space-y-3 text-sm">
            <div className="flex items-center text-gray-600">
              <Calendar className="w-4 h-4 mr-2 text-gray-400" />
              {student.date_naissance
                ? new Date(student.date_naissance).toLocaleDateString(dateLocale)
                : t('common.birthDateMissing')}
            </div>
            {student.nationalite ? (
              <p className="text-gray-600">{t('students.nationality')} : {student.nationalite}</p>
            ) : null}
            <div className="flex items-center text-gray-600">
              <Phone className="w-4 h-4 mr-2 text-gray-400" />
              {student.phone_parent || t('common.parentPhoneMissing')}
            </div>
            <p className="text-gray-600">
              {t('common.parent')} : {student.nom_parent || '—'}
            </p>
            {student.email_parent ? (
              <p className="text-gray-600">{t('students.parentEmail')} : {student.email_parent}</p>
            ) : null}
            {student.profession_parent ? (
              <p className="text-gray-600">{t('students.parentProfession')} : {student.profession_parent}</p>
            ) : null}
            <p className="text-gray-600">
              {t('students.balanceCollected')} :{' '}
              <strong>{formatAmount(student.solde)}</strong>
            </p>
          </div>

          {canManagePortal ? (
            <div className="glass-light rounded-2xl p-6 space-y-3 text-sm">
              <h3 className="text-base font-bold text-gray-900">{t('portal.adminTitle')}</h3>
              <p className="text-gray-500 text-xs">{t('portal.adminHint')}</p>

              {portalStatus?.student_user ? (
                <div className="flex items-center justify-between gap-2 py-1">
                  <span>
                    {t('portal.linkedStudent')}: <strong>{portalStatus.student_user.username}</strong>
                  </span>
                  <button
                    type="button"
                    className="text-rose-600 text-xs hover:underline"
                    disabled={portalBusy}
                    onClick={() => handlePortalUnlink(portalStatus.student_user.id, 'student')}
                  >
                    {t('portal.unlink')}
                  </button>
                </div>
              ) : (
                <p className="text-gray-500">{t('portal.noStudentAccount')}</p>
              )}

              {(portalStatus?.parents || []).length > 0 ? (
                <ul className="space-y-1">
                  {portalStatus.parents.map((p) => (
                    <li key={p.access_id} className="flex items-center justify-between gap-2">
                      <span>{t('portal.linkedParent')}: <strong>{p.username}</strong></span>
                      <button
                        type="button"
                        className="text-rose-600 text-xs hover:underline"
                        disabled={portalBusy}
                        onClick={() => handlePortalUnlink(p.id, 'parent')}
                      >
                        {t('portal.unlink')}
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-gray-500">{t('portal.noParentAccount')}</p>
              )}

              <form onSubmit={handleInviteParent} className="space-y-2 pt-2 border-t border-gray-100">
                <p className="text-xs font-medium text-gray-700">{t('portal.inviteParentTitle')}</p>
                <p className="text-xs text-gray-500">{t('portal.inviteParentHint')}</p>
                <input
                  type="email"
                  required
                  placeholder={t('common.email')}
                  value={inviteForm.email}
                  onChange={(e) => setInviteForm((f) => ({ ...f, email: e.target.value }))}
                  className="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-sm"
                />
                <div className="grid grid-cols-2 gap-2">
                  <input
                    placeholder={t('common.firstName')}
                    value={inviteForm.first_name}
                    onChange={(e) => setInviteForm((f) => ({ ...f, first_name: e.target.value }))}
                    className="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-sm"
                  />
                  <input
                    placeholder={t('common.name')}
                    value={inviteForm.last_name}
                    onChange={(e) => setInviteForm((f) => ({ ...f, last_name: e.target.value }))}
                    className="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-sm"
                  />
                </div>
                <input
                  type="password"
                  placeholder={t('portal.invitePasswordOptional')}
                  value={inviteForm.password}
                  onChange={(e) => setInviteForm((f) => ({ ...f, password: e.target.value }))}
                  className="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-sm"
                />
                <button
                  type="submit"
                  disabled={portalBusy || !inviteForm.email.trim()}
                  className="w-full bg-primary text-white rounded-lg py-2 text-sm font-medium disabled:opacity-50"
                >
                  {t('portal.inviteParent')}
                </button>
                {inviteResult?.temporary_password ? (
                  <p className="text-xs text-amber-800 bg-amber-50 border border-amber-100 rounded-lg px-2 py-1.5">
                    {t('portal.tempPassword', {
                      user: inviteResult.user?.username,
                      password: inviteResult.temporary_password,
                    })}
                  </p>
                ) : null}
              </form>

              <form onSubmit={handlePortalLink} className="space-y-2 pt-2 border-t border-gray-100">
                <p className="text-xs font-medium text-gray-700">{t('portal.linkExistingTitle')}</p>
                <label className="block text-xs text-gray-600" htmlFor="portal-user">
                  {t('portal.selectUser')}
                </label>
                <Select
                  id="portal-user"
                  value={linkUserId}
                  onChange={(e) => setLinkUserId(e.target.value)}
                  className="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-sm"
                >
                  <option value="">{t('portal.chooseUser')}</option>
                  {schoolUsers.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.username} ({u.first_name} {u.last_name})
                    </option>
                  ))}
                </Select>
                <Select
                  value={linkRole}
                  onChange={(e) => setLinkRole(e.target.value)}
                  className="w-full border border-gray-200 rounded-lg px-2 py-1.5 text-sm"
                >
                  <option value="student">{t('roles.student')}</option>
                  <option value="parent">{t('roles.parent')}</option>
                </Select>
                <button
                  type="submit"
                  disabled={portalBusy || !linkUserId}
                  className="w-full bg-white border border-gray-200 text-gray-800 rounded-lg py-2 text-sm font-medium disabled:opacity-50"
                >
                  {t('portal.linkAccount')}
                </button>
              </form>
              {portalMsg ? <p className="text-xs text-gray-600">{portalMsg}</p> : null}
            </div>
          ) : null}
        </div>

        <div className="lg:col-span-2 glass-light rounded-2xl p-6">
          <h3 className="text-lg font-bold text-gray-900 mb-4">{t('students.paymentHistory')}</h3>
          {payments.length === 0 ? (
            <p className="text-sm text-gray-500">{t('students.noPayments')}</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="text-left text-gray-500 border-b">
                    <th className="py-2 pr-4">{t('common.date')}</th>
                    <th className="py-2 pr-4">{t('common.amount')}</th>
                    <th className="py-2 pr-4">{t('common.feeType')}</th>
                    <th className="py-2 pr-4">{t('common.status')}</th>
                    <th className="py-2">{t('common.receipt')}</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.map((p) => (
                    <tr key={p.id} className="border-b border-gray-50">
                      <td className="py-3 pr-4">
                        {p.created_at
                          ? new Date(p.created_at).toLocaleDateString(dateLocale)
                          : '—'}
                      </td>
                      <td className="py-3 pr-4 font-medium">
                        {formatAmount(p.amount)}
                      </td>
                      <td className="py-3 pr-4">{p.fee_type_name || p.fee_type__name || '—'}</td>
                      <td className="py-3 pr-4">
                        {p.status === 'confirmed' ? t('common.paid') : p.status}
                      </td>
                      <td className="py-3">{p.receipt_number || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default StudentDetail;
