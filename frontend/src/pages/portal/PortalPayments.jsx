import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { fetchPortalMe, fetchPortalPayments } from '../../services/portalService';
import { dateLocaleFromI18n } from '../../utils/format';

const PortalPayments = () => {
  const { t, i18n } = useTranslation();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const [profile, setProfile] = useState(null);
  const [rows, setRows] = useState([]);
  const [studentId, setStudentId] = useState('');
  const [loading, setLoading] = useState(true);

  const isParent = profile?.role === 'parent';
  const children = profile?.children || [];

  const formatAmount = (value) =>
    `${new Intl.NumberFormat(dateLocale).format(value || 0)} FCFA`;

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const me = await fetchPortalMe();
        if (cancelled) return;
        setProfile(me);
        if (me.role === 'parent' && me.children?.length === 1) {
          setStudentId(String(me.children[0].id));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (loading) return;
    if (isParent && !studentId) {
      setRows([]);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const params = isParent && studentId ? { student_id: studentId } : {};
        const data = await fetchPortalPayments(params);
        if (!cancelled) setRows(data);
      } catch {
        if (!cancelled) setRows([]);
      }
    })();
    return () => { cancelled = true; };
  }, [loading, isParent, studentId]);

  if (loading) return <p className="portal-empty">{t('common.loading')}</p>;

  return (
    <div>
      <h1 className="portal-title">{t('portal.paymentsTitle')}</h1>
      <p className="portal-sub">{t('portal.paymentsSub')}</p>

      {isParent && children.length > 1 ? (
        <div className="portal-child-select">
          <label htmlFor="portal-pay-child" className="text-sm text-gray-600 block mb-1">
            {t('portal.selectChild')}
          </label>
          <Select
            id="portal-pay-child"
            value={studentId}
            onChange={(e) => setStudentId(e.target.value)}
          >
            <option value="">{t('portal.chooseChild')}</option>
            {children.map((c) => (
              <option key={c.id} value={c.id}>{c.prenom} {c.nom}</option>
            ))}
          </Select>
        </div>
      ) : null}

      <div className="portal-card">
        {rows.length === 0 ? (
          <p className="portal-empty">{t('portal.noPayments')}</p>
        ) : (
          <table className="portal-table">
            <thead>
              <tr>
                {isParent ? <th>{t('portal.student')}</th> : null}
                <th>{t('common.date')}</th>
                <th>{t('common.amount')}</th>
                <th>{t('common.feeType')}</th>
                <th>{t('common.receipt')}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((p) => (
                <tr key={p.id}>
                  {isParent ? <td>{p.student_nom}</td> : null}
                  <td>
                    {p.created_at
                      ? new Date(p.created_at).toLocaleDateString(dateLocale)
                      : '—'}
                  </td>
                  <td>{formatAmount(p.amount)}</td>
                  <td>{p.fee_type_nom || '—'}</td>
                  <td>{p.receipt_number || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default PortalPayments;
