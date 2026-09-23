import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  CreditCard,
  TrendingUp,
  Search,
  Plus,
  FileText,
  XCircle,
  Loader2,
  ShieldCheck,
  Printer,
} from 'lucide-react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { CHART, chartTooltipProps, axisTick } from '../../components/charts/chartTheme';
import { useAuth } from '../../context/AuthContext';
import { getLocalReceipt, listLocalReceipts } from '../../services/db';
import { printOfflineReceipt } from '../../utils/offlineReceipt';
import {
  cancelTransaction,
  downloadReceiptPdf,
  fetchFinanceDashboard,
  fetchTransaction,
  fetchTransactions,
  verifyFinanceChain,
} from '../../services/financeService';
import { dateLocaleFromI18n, downloadBlob, formatCompactMoney, formatDate, formatMoney } from '../../utils/format';

const FinanceDashboard = () => {
  const { t, i18n } = useTranslation();
  const { effectiveRole, activeSchool } = useAuth();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const canRecordPayment = effectiveRole === 'admin';
  const canCancel = canRecordPayment;
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [dashboard, setDashboard] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [busyId, setBusyId] = useState(null);
  const [chainBusy, setChainBusy] = useState(false);
  const [chainResult, setChainResult] = useState(null);
  const [offlineReceipts, setOfflineReceipts] = useState([]);
  const [detailTx, setDetailTx] = useState(null);
  const [detailBusy, setDetailBusy] = useState(false);

  const getStatusLabel = (status) => {
    if (status === 'confirmed') return t('common.confirmed');
    if (status === 'cancelled') return t('common.cancelled');
    if (status === 'pending') return t('common.pending');
    return status;
  };

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [dash, tx] = await Promise.all([
        fetchFinanceDashboard(),
        fetchTransactions({ page: 1, page_size: 50 }),
      ]);
      setDashboard(dash);
      setTransactions(tx.results || []);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadFinances'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    void listLocalReceipts({ limit: 10 }).then(setOfflineReceipts).catch(() => setOfflineReceipts([]));
  }, []);

  const chartData = useMemo(() => {
    return (dashboard?.by_month || []).map((row) => ({
      name: row.month?.slice(5) || row.month,
      amount: Number(row.total) || 0,
    }));
  }, [dashboard]);

  const filtered = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return transactions;
    return transactions.filter(
      (tx) =>
        tx.receipt_number?.toLowerCase().includes(q) ||
        tx.student_nom?.toLowerCase().includes(q) ||
        tx.student_matricule?.toLowerCase().includes(q)
    );
  }, [transactions, searchTerm]);

  const getStatusBadge = (status) => {
    const label = getStatusLabel(status);
    if (status === 'confirmed')
      return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800">{label}</span>;
    if (status === 'cancelled')
      return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-red-100 text-red-800">{label}</span>;
    return <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-gray-100 text-gray-800">{label}</span>;
  };

  const handleDownload = async (tx) => {
    setBusyId(tx.id);
    try {
      const blob = await downloadReceiptPdf(tx.id);
      downloadBlob(blob, `${tx.receipt_number || 'recu'}.pdf`);
    } catch {
      setError(t('errors.downloadReceiptFailed'));
    } finally {
      setBusyId(null);
    }
  };

  const handleCancel = async (tx) => {
    if (!window.confirm(t('finances.cancelConfirm', { ref: tx.receipt_number }))) return;
    setBusyId(tx.id);
    try {
      await cancelTransaction(tx.id, t('finances.cancelFromDashboard'));
      await load();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.cancelFailed'));
    } finally {
      setBusyId(null);
    }
  };

  const handlePrintOfflineReceipt = async (offlineUuid) => {
    setBusyId(offlineUuid);
    try {
      const stored = await getLocalReceipt(offlineUuid);
      if (!stored) return;
      printOfflineReceipt({
        schoolName: stored.schoolName || activeSchool?.name || 'École',
        schoolCountry: stored.schoolCountry || activeSchool?.country || '',
        schoolCity: stored.schoolCity || activeSchool?.city || '',
        schoolEmail: stored.schoolEmail || activeSchool?.email || '',
        schoolPhone: stored.schoolPhone || activeSchool?.phone || '',
        educationSystem: stored.educationSystem || activeSchool?.education_system || 'fr',
        logoUrl: stored.logoUrl || activeSchool?.logo_url || '',
        studentName: stored.studentName,
        matricule: stored.matricule,
        className: stored.className || '',
        amount: formatMoney(stored.amount),
        feeType: stored.feeType,
        paymentMethod: stored.paymentMethod,
        receiptNumber: stored.receiptNumber,
        session: stored.session || activeSchool?.current_year || '',
        cashier: stored.cashier || '',
        offlineUuid,
        notes: stored.notes,
        createdAt: stored.createdAt,
      });
    } catch {
      setError(t('finances.popupBlocked'));
    } finally {
      setBusyId(null);
    }
  };

  const handleVerifyChain = async () => {
    setChainBusy(true);
    setChainResult(null);
    setError('');
    try {
      const result = await verifyFinanceChain();
      setChainResult(result);
    } catch (err) {
      setError(err.response?.data?.error || t('finances.chainVerifyFailed'));
    } finally {
      setChainBusy(false);
    }
  };

  const openTransactionDetail = async (idOrReceipt) => {
    setDetailBusy(true);
    setError('');
    try {
      let id = idOrReceipt;
      if (idOrReceipt && typeof idOrReceipt === 'object') {
        id = idOrReceipt.id;
      }
      if (!id || Number.isNaN(Number(id))) {
        const found = transactions.find(
          (x) => x.receipt_number === idOrReceipt || String(x.id) === String(idOrReceipt),
        );
        id = found?.id;
      }
      if (!id) {
        setError(t('finances.transactionNotFound'));
        return;
      }
      const data = await fetchTransaction(id);
      setDetailTx(data);
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setDetailBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20 text-gray-500">
        <Loader2 className="w-6 h-6 mr-2 animate-spin" /> {t('finances.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('finances.title')}</h1>
          <p className="text-gray-500 text-sm mt-1">
            {t('finances.lede', { year: dashboard?.year || '—' })}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {canRecordPayment ? (
            <>
              <button
                type="button"
                onClick={handleVerifyChain}
                disabled={chainBusy}
                className="inline-flex items-center px-4 py-2 rounded-lg border border-slate-200 bg-white text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
              >
                {chainBusy ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <ShieldCheck className="w-4 h-4 mr-2" />}
                {t('finances.verifyChain')}
              </button>
              <Link
                to="/finances/verify"
                className="inline-flex items-center px-4 py-2 rounded-lg border border-slate-200 bg-white text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50"
              >
                {t('nav.verification')}
              </Link>
              <Link
                to="/finances/new"
                className="bg-primary text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm text-sm flex items-center"
              >
                <Plus className="w-4 h-4 mr-2" />
                {t('finances.newPayment')}
              </Link>
            </>
          ) : (
            <p className="text-xs text-slate-500 max-w-xs text-right">
              {t('finances.accountantViewOnly')}
            </p>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}

      {chainResult ? (
        <div className={`rounded-lg border px-4 py-3 text-sm ${
          chainResult.valid
            ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
            : 'border-amber-200 bg-amber-50 text-amber-900'
        }`}
        >
          <p className="font-semibold">{chainResult.message}</p>
          <p className="mt-1 opacity-80">
            {t('finances.chainChecked', { count: chainResult.checked ?? 0 })}
          </p>
          {(chainResult.errors || []).slice(0, 5).map((err) => (
            <button
              key={`${err.receipt}-${err.error}`}
              type="button"
              className="mt-1 text-xs underline text-left hover:opacity-80"
              onClick={() => openTransactionDetail(err.transaction_id || err.receipt)}
            >
              {err.receipt}: {err.error}
            </button>
          ))}
        </div>
      ) : null}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 space-y-6">
          <div className="glass-light rounded-2xl p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-500">{t('finances.totalCollected')}</p>
                <h3 className="text-3xl font-bold text-gray-900 mt-2">
                  {formatCompactMoney(dashboard?.total_collected)}{' '}
                  <span className="text-lg text-gray-500">FCFA</span>
                </h3>
              </div>
              <div className="w-12 h-12 bg-green-50 rounded-full flex items-center justify-center text-green-500">
                <CreditCard className="w-6 h-6" />
              </div>
            </div>
            <div className="mt-4 flex items-center text-sm text-gray-500">
              <TrendingUp className="w-4 h-4 mr-1 text-green-500" />
              {t('common.transactionsCount', { count: dashboard?.total_count || 0 })}
            </div>
          </div>

          <div className="glass-light rounded-2xl p-6">
            <p className="text-sm font-medium text-gray-500 mb-3">{t('finances.byFeeType')}</p>
            <ul className="space-y-2">
              {(dashboard?.by_fee_type || []).slice(0, 5).map((row) => (
                <li key={row.fee_type__name} className="flex justify-between text-sm">
                  <span className="text-gray-600">{row.fee_type__name}</span>
                  <span className="font-semibold text-gray-900">{formatMoney(row.total)}</span>
                </li>
              ))}
              {(dashboard?.by_fee_type || []).length === 0 && (
                <li className="text-sm text-gray-400">{t('common.noData')}</li>
              )}
            </ul>
          </div>
        </div>

        <div className="glass-light rounded-2xl p-6 lg:col-span-2">
          <h3 className="text-lg font-bold text-gray-900 mb-4">{t('finances.revenueTrend')}</h3>
          <div className="h-64">
            {chartData.length === 0 ? (
              <div className="h-full flex items-center justify-center text-gray-400 text-sm">
                {t('finances.noMonthlyData')}
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorAmount" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={CHART.primary} stopOpacity={0.35} />
                      <stop offset="100%" stopColor={CHART.primary} stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="0" vertical={false} stroke={CHART.grid} />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={axisTick} dy={6} />
                  <YAxis axisLine={false} tickLine={false} tick={axisTick} width={56} />
                  <Tooltip {...chartTooltipProps((v) => formatMoney(v))} />
                  <Area
                    type="monotone"
                    dataKey="amount"
                    stroke={CHART.primary}
                    strokeWidth={CHART.strokeWidth}
                    fillOpacity={1}
                    fill="url(#colorAmount)"
                    dot={{ r: 3.5, fill: CHART.primary, strokeWidth: 0 }}
                    activeDot={{ r: 6, fill: CHART.primarySoft, stroke: CHART.primary, strokeWidth: 2 }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      {offlineReceipts.length > 0 && (
        <div className="glass-light rounded-xl overflow-hidden">
          <div className="p-4 border-b border-gray-200">
            <h3 className="text-lg font-bold text-gray-900">{t('finances.offlineReceipts')}</h3>
            <p className="text-sm text-gray-500 mt-1">{t('finances.offlineReceiptSaved')}</p>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.reference')}</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.date')}</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.student')}</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.amount')}</th>
                  <th className="relative px-6 py-3"><span className="sr-only">{t('common.actions')}</span></th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {offlineReceipts.map((r) => (
                  <tr key={r.offlineUuid} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-amber-700">
                      {r.receiptNumber}
                      <span className="ml-2 text-xs text-amber-600">({t('finances.offlineRef')})</span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatDate(r.createdAt, dateLocale)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{r.studentName}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-bold text-gray-900">{formatMoney(r.amount)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      <button
                        type="button"
                        disabled={busyId === r.offlineUuid}
                        onClick={() => handlePrintOfflineReceipt(r.offlineUuid)}
                        className="text-gray-400 hover:text-primary transition-colors"
                        title={t('finances.printOfflineReceipt')}
                      >
                        <Printer className="w-5 h-5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="glass-light rounded-xl overflow-hidden">
        <div className="p-4 border-b border-gray-200 flex flex-col sm:flex-row justify-between items-center gap-4">
          <h3 className="text-lg font-bold text-gray-900">{t('finances.recentTransactions')}</h3>
          <div className="relative flex-1 sm:w-64">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search className="h-4 w-4 text-gray-400" />
            </div>
            <input
              type="text"
              className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary focus:border-primary sm:text-sm"
              placeholder={t('finances.searchPlaceholder')}
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.reference')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.date')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.student')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.feeType')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.amount')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{t('common.status')}</th>
                <th className="relative px-6 py-3"><span className="sr-only">{t('common.actions')}</span></th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {filtered.map((trx) => (
                <tr
                  key={trx.id}
                  className="hover:bg-gray-50 transition-colors cursor-pointer"
                  onClick={() => openTransactionDetail(trx.id)}
                >
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-primary">{trx.receipt_number}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatDate(trx.created_at || trx.signed_at, dateLocale)}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-medium">{trx.student_nom}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {trx.fee_type_nom}
                    <span className="text-xs text-gray-400 block">{trx.payment_method_display}</span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-bold text-gray-900">{formatMoney(trx.amount)}</td>
                  <td className="px-6 py-4 whitespace-nowrap">{getStatusBadge(trx.status)}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium" onClick={(e) => e.stopPropagation()}>
                    <div className="flex justify-end space-x-3">
                      <button
                        type="button"
                        disabled={busyId === trx.id}
                        onClick={() => handleDownload(trx)}
                        className="text-gray-400 hover:text-primary transition-colors"
                        title={t('finances.downloadReceipt')}
                      >
                        <FileText className="w-5 h-5" />
                      </button>
                      {canCancel && trx.status === 'confirmed' && (
                        <button
                          type="button"
                          disabled={busyId === trx.id}
                          onClick={() => handleCancel(trx)}
                          className="text-gray-400 hover:text-red-500 transition-colors"
                          title={t('common.cancel')}
                        >
                          <XCircle className="w-5 h-5" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-6 py-10 text-center text-sm text-gray-400">
                    {t('finances.noTransactions')}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {(detailTx || detailBusy) ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={() => setDetailTx(null)}>
          <div
            className="w-full max-w-lg rounded-2xl bg-white shadow-xl border border-slate-200 p-5 max-h-[85vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">{t('finances.transactionDetail')}</h2>
              <button type="button" onClick={() => setDetailTx(null)} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <XCircle className="w-4 h-4" />
              </button>
            </div>
            {detailBusy && !detailTx ? (
              <p className="text-sm text-gray-500 flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" /> {t('common.loading')}
              </p>
            ) : detailTx ? (
              <dl className="space-y-3 text-sm">
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t('common.reference')}</dt>
                  <dd className="font-semibold text-gray-900">{detailTx.receipt_number}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t('common.student')}</dt>
                  <dd className="font-medium text-gray-900">{detailTx.student_nom || '—'}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t('common.amount')}</dt>
                  <dd className="font-bold text-gray-900">{formatMoney(detailTx.amount)}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t('common.status')}</dt>
                  <dd>{getStatusBadge(detailTx.status)}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t('common.date')}</dt>
                  <dd>{formatDate(detailTx.created_at || detailTx.signed_at, dateLocale)}</dd>
                </div>
                <div>
                  <dt className="text-gray-500 mb-1">Hash</dt>
                  <dd className="font-mono text-[11px] break-all bg-slate-50 rounded-lg p-2 border border-slate-100">{detailTx.hash || '—'}</dd>
                </div>
                <div>
                  <dt className="text-gray-500 mb-1">Previous hash</dt>
                  <dd className="font-mono text-[11px] break-all bg-slate-50 rounded-lg p-2 border border-slate-100">{detailTx.previous_hash || '—'}</dd>
                </div>
                <div>
                  <dt className="text-gray-500 mb-1">Signature RSA</dt>
                  <dd className="font-mono text-[11px] break-all bg-slate-50 rounded-lg p-2 border border-slate-100">{detailTx.signature || '—'}</dd>
                </div>
              </dl>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default FinanceDashboard;
