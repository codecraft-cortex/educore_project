import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Edit, Phone, Calendar, CreditCard, AlertCircle } from 'lucide-react';
import { fetchStudentDetail } from '../../services/studentService';
import api from '../../services/api';
import { dateLocaleFromI18n } from '../../utils/format';

const StudentDetail = () => {
  const { t, i18n } = useTranslation();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const { id } = useParams();
  const navigate = useNavigate();
  const [student, setStudent] = useState(null);
  const [payments, setPayments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const [s, tx] = await Promise.all([
          fetchStudentDetail(id),
          api.get('/finances/transactions/', {
            params: { student_id: id, page_size: 10, ordering: '-created_at' },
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
          <Link
            to={`/students/${id}/edit`}
            className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg font-medium hover:bg-gray-50 transition-colors shadow-sm text-sm flex items-center"
          >
            <Edit className="w-4 h-4 mr-2" />
            {t('common.edit')}
          </Link>
          <Link
            to={`/finances/new?student=${id}`}
            className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center"
          >
            <CreditCard className="w-4 h-4 mr-2" />
            {t('students.recordPayment')}
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-6">
          <div className="glass-light rounded-2xl overflow-hidden">
            <div className="h-24 bg-gradient-to-r from-primary/80 to-secondary/80" />
            <div className="px-6 pb-6 relative">
              <div className="flex justify-center -mt-12 mb-4">
                <div className="w-24 h-24 rounded-full bg-white p-1 shadow-md">
                  <div className="w-full h-full rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-3xl">
                    {(student.prenom || '?')[0]}{(student.nom || '?')[0]}
                  </div>
                </div>
              </div>
              <div className="text-center">
                <h2 className="text-xl font-bold text-gray-900">
                  {student.prenom} {student.nom}
                </h2>
                <p className="text-sm text-gray-500 mt-1">
                  {student.classe_nom || t('common.withoutClass')}
                  {student.niveau_nom ? ` · ${student.niveau_nom}` : ''}
                </p>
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
            <div className="flex items-center text-gray-600">
              <Phone className="w-4 h-4 mr-2 text-gray-400" />
              {student.phone_parent || t('common.parentPhoneMissing')}
            </div>
            <p className="text-gray-600">
              {t('common.parent')} : {student.nom_parent || '—'}
            </p>
            <p className="text-gray-600">
              {t('students.balanceCollected')} :{' '}
              <strong>{formatAmount(student.solde)}</strong>
            </p>
          </div>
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
