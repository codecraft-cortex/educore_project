import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  CheckCircle,
  XCircle,
  FileText,
  ArrowLeft,
  ShieldCheck,
  Search,
  KeyRound,
  Loader2,
} from 'lucide-react';
import logo from '../../assets/logo.png';
import {
  verifyReceiptLookup,
  downloadVerifiedReceiptPdf,
  downloadPublicKeyPem,
} from '../../services/financeService';
import { dateLocaleFromI18n, downloadBlob, formatDate, formatMoney } from '../../utils/format';
import { useAuth } from '../../context/AuthContext';

const ReceiptVerification = () => {
  const { t, i18n } = useTranslation();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();
  const isAuthenticated = Boolean(user);
  const inApp = location.pathname.startsWith('/finances');

  const [query, setQuery] = useState(id || '');
  const [status, setStatus] = useState(id ? 'loading' : 'idle');
  const [receiptData, setReceiptData] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  const [downloading, setDownloading] = useState(false);
  const [keyBusy, setKeyBusy] = useState(false);

  const runVerify = useCallback(async (raw) => {
    const q = (raw || '').trim();
    if (!q) {
      setStatus('idle');
      setErrorMessage(t('finances.verifyEmpty'));
      return;
    }
    setStatus('loading');
    setErrorMessage('');
    setReceiptData(null);
    try {
      const data = await verifyReceiptLookup(q);
      if (data?.valid) {
        setReceiptData(data);
        setStatus('valid');
        if (data.uuid && !inApp && id !== data.uuid) {
          navigate(`/verify/${data.uuid}`, { replace: true });
        }
      } else {
        setStatus('invalid');
        setErrorMessage(data?.error || t('errors.receiptAuthFailed'));
      }
    } catch (err) {
      setStatus('invalid');
      setErrorMessage(
        err.response?.data?.error || t('errors.documentAuthFailed'),
      );
    }
  }, [id, inApp, navigate, t]);

  useEffect(() => {
    if (id) {
      setQuery(id);
      runVerify(id);
    }
  }, [id, runVerify]);

  const handleSubmit = (e) => {
    e.preventDefault();
    runVerify(query);
  };

  const handleDownload = async () => {
    if (!receiptData?.uuid) return;
    setDownloading(true);
    try {
      const blob = await downloadVerifiedReceiptPdf(receiptData.uuid);
      downloadBlob(blob, `${receiptData.receipt_number || 'recu'}.pdf`);
    } catch {
      setErrorMessage(t('errors.downloadFailed'));
    } finally {
      setDownloading(false);
    }
  };

  const handleDownloadKey = async () => {
    setKeyBusy(true);
    try {
      const blob = await downloadPublicKeyPem();
      downloadBlob(blob, 'educore_public_key.pem');
    } catch {
      setErrorMessage(t('finances.publicKeyFailed'));
    } finally {
      setKeyBusy(false);
    }
  };

  const CryptoRow = ({ label, value }) => (
    <div className="pb-2 border-b border-gray-100 last:border-0">
      <p className="text-[11px] uppercase tracking-wide text-gray-400 mb-0.5">{label}</p>
      <p className="font-mono text-[11px] text-gray-800 break-all leading-snug">{value || '—'}</p>
    </div>
  );

  const body = (
    <div className={`w-full ${inApp ? 'max-w-2xl' : 'max-w-lg'} space-y-6`}>
      {!inApp ? (
        <div className="flex flex-col items-center text-center">
          <Link to="/" aria-label={t('landing.brandHome')}>
            <img src={logo} alt="EduCore" className="h-12 w-auto mb-4" />
          </Link>
          <div className="inline-flex items-center gap-2 text-primary mb-2">
            <ShieldCheck className="w-5 h-5" />
            <span className="text-xs font-semibold uppercase tracking-wider">
              {t('finances.verifyModule')}
            </span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900">{t('finances.receiptVerifyTitle')}</h1>
          <p className="text-gray-500 text-sm mt-1 max-w-md">{t('finances.receiptVerifySub')}</p>
        </div>
      ) : (
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <ShieldCheck className="w-6 h-6 text-primary" />
            {t('finances.receiptVerifyTitle')}
          </h1>
          <p className="text-gray-500 text-sm mt-1">{t('finances.receiptVerifySub')}</p>
        </div>
      )}

      <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-5 sm:p-6 space-y-4">
        <form onSubmit={handleSubmit} className="space-y-3">
          <label htmlFor="verify-q" className="block text-sm font-medium text-gray-700">
            {t('finances.verifyInputLabel')}
          </label>
          <div className="flex gap-2">
            <input
              id="verify-q"
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t('finances.verifyInputPlaceholder')}
              className="flex-1 rounded-xl border border-gray-200 px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary"
              autoComplete="off"
              spellCheck={false}
            />
            <button
              type="submit"
              disabled={status === 'loading'}
              className="inline-flex items-center gap-1.5 rounded-xl bg-primary text-white px-4 py-2.5 text-sm font-medium hover:bg-primary-hover disabled:opacity-60"
            >
              {status === 'loading'
                ? <Loader2 className="w-4 h-4 animate-spin" />
                : <Search className="w-4 h-4" />}
              {t('finances.verifySubmit')}
            </button>
          </div>
          <p className="text-xs text-gray-400">{t('finances.verifyInputHint')}</p>
        </form>

        {status === 'loading' ? (
          <div className="flex flex-col items-center justify-center py-10">
            <Loader2 className="w-8 h-8 text-primary animate-spin" />
            <p className="mt-3 text-gray-600 text-sm font-medium">{t('finances.verifying')}</p>
          </div>
        ) : null}

        {status === 'valid' && receiptData ? (
          <div className="space-y-4">
            <div className="flex flex-col items-center py-4 bg-green-50 rounded-xl border border-green-100">
              <CheckCircle className="h-12 w-12 text-green-500 mb-2" />
              <h2 className="text-lg font-bold text-green-700">{t('finances.receiptValid')}</h2>
              <p className="text-xs text-green-600 mt-1">
                {t('finances.hashSignature', {
                  hash: receiptData.hash_valid ? t('finances.hashOk') : t('finances.hashKo'),
                  signature: receiptData.signature_valid ? t('finances.hashOk') : t('finances.hashKo'),
                })}
              </p>
            </div>

            <div className="bg-gray-50 rounded-xl p-4 border border-gray-200 space-y-2.5 text-sm">
              <div className="flex justify-between gap-3">
                <span className="text-gray-500">{t('common.reference')}</span>
                <span className="font-bold text-gray-900">{receiptData.receipt_number}</span>
              </div>
              <div className="flex justify-between gap-3">
                <span className="text-gray-500">{t('common.date')}</span>
                <span className="font-medium text-gray-900">{formatDate(receiptData.date, dateLocale)}</span>
              </div>
              <div className="flex justify-between gap-3">
                <span className="text-gray-500">{t('common.school')}</span>
                <span className="font-medium text-gray-900 text-right">{receiptData.school}</span>
              </div>
              <div className="flex justify-between gap-3">
                <span className="text-gray-500">{t('common.student')}</span>
                <span className="font-medium text-gray-900 text-right">
                  {receiptData.student}
                  {receiptData.student_matricule ? ` (${receiptData.student_matricule})` : ''}
                </span>
              </div>
              <div className="flex justify-between gap-3">
                <span className="text-gray-500">{t('common.feeType')}</span>
                <span className="font-medium text-gray-900">{receiptData.fee_type}</span>
              </div>
              <div className="flex justify-between gap-3 pt-1">
                <span className="text-gray-500">{t('common.amount')}</span>
                <span className="font-bold text-primary">{formatMoney(receiptData.amount)}</span>
              </div>
            </div>

            <div className="rounded-xl border border-indigo-100 bg-indigo-50/50 p-4 space-y-2">
              <p className="text-xs font-semibold text-indigo-800 uppercase tracking-wide">
                {t('finances.traceabilityTitle')}
              </p>
              <p className="text-[11px] text-indigo-600/80 font-mono leading-relaxed">
                {receiptData.formula}
              </p>
              <CryptoRow label="previous_hash" value={receiptData.previous_hash} />
              <CryptoRow label="hash" value={receiptData.hash} />
              <CryptoRow
                label="signature (RSA)"
                value={
                  receiptData.signature?.length > 64
                    ? `${receiptData.signature.slice(0, 48)}…`
                    : receiptData.signature
                }
              />
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <button
                type="button"
                onClick={handleDownload}
                disabled={downloading}
                className="flex-1 bg-primary text-white py-2.5 rounded-xl font-medium hover:bg-primary-hover transition-colors shadow-sm inline-flex justify-center items-center gap-2 disabled:opacity-60 text-sm"
              >
                <FileText className="w-4 h-4" />
                {downloading ? t('common.downloading') : t('common.downloadPdf')}
              </button>
              <button
                type="button"
                onClick={handleDownloadKey}
                disabled={keyBusy}
                className="flex-1 border border-gray-200 bg-white text-gray-700 py-2.5 rounded-xl font-medium hover:bg-gray-50 inline-flex justify-center items-center gap-2 disabled:opacity-60 text-sm"
              >
                <KeyRound className="w-4 h-4" />
                {keyBusy ? t('common.downloading') : t('finances.downloadPublicKey')}
              </button>
            </div>
            <p className="text-[11px] text-gray-400 text-center">{t('finances.offlineAuditHint')}</p>
          </div>
        ) : null}

        {status === 'invalid' ? (
          <div className="space-y-4">
            <div className="flex flex-col items-center py-6 bg-red-50 rounded-xl border border-red-100">
              <XCircle className="h-12 w-12 text-red-500 mb-2" />
              <h2 className="text-lg font-bold text-red-700">{t('finances.receiptInvalid')}</h2>
              <p className="text-red-500 text-sm text-center mt-2 px-4">
                {errorMessage || t('errors.fraudWarning')}
              </p>
            </div>
          </div>
        ) : null}
      </div>

      {!inApp ? (
        <div className="flex flex-wrap items-center justify-center gap-4 text-sm">
          {isAuthenticated ? (
            <Link to="/finances" className="text-primary font-medium hover:underline inline-flex items-center gap-1">
              <ArrowLeft className="w-4 h-4" />
              {t('finances.backToFinances')}
            </Link>
          ) : (
            <Link to="/login" className="text-primary font-medium hover:underline inline-flex items-center gap-1">
              <ArrowLeft className="w-4 h-4" />
              {t('common.back')}
            </Link>
          )}
          <Link to="/" className="text-gray-500 hover:underline">{t('common.backToHome')}</Link>
        </div>
      ) : null}
    </div>
  );

  if (inApp) {
    return <div className="space-y-6 pb-8">{body}</div>;
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center py-10 px-4 sm:px-6">
      {body}
    </div>
  );
};

export default ReceiptVerification;
