import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  CheckCircle2,
  XCircle,
  FileText,
  ArrowLeft,
  ShieldCheck,
  Search,
  KeyRound,
  Loader2,
  Copy,
  Check,
  Building,
  User,
  Calendar,
  Wallet,
  Hash,
  Download,
  QrCode,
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
  const [copiedKey, setCopiedKey] = useState('');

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

  const handleCopy = (text, keyName) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(keyName);
    setTimeout(() => setCopiedKey(''), 2000);
  };

  const CryptoRow = ({ label, value, keyName }) => (
    <div className="py-2 border-b border-slate-100 last:border-0 flex items-center justify-between gap-2">
      <div className="min-w-0">
        <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{label}</p>
        <p className="font-mono text-xs text-slate-800 break-all leading-snug">{value || '—'}</p>
      </div>
      {value && (
        <button
          type="button"
          onClick={() => handleCopy(value, keyName)}
          className="p-1 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition-colors shrink-0"
          title="Copier le hash"
        >
          {copiedKey === keyName ? <Check size={14} className="text-emerald-600" /> : <Copy size={14} />}
        </button>
      )}
    </div>
  );

  return (
    <div className={`w-full ${inApp ? 'max-w-3xl' : 'max-w-xl'} mx-auto space-y-6 pb-12`}>
      {!inApp ? (
        <div className="flex flex-col items-center text-center pt-6">
          <Link to="/" aria-label={t('landing.brandHome')}>
            <img src={logo} alt="EduCore" className="h-12 w-auto mb-3" />
          </Link>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-50 border border-blue-200/60 text-xs font-bold text-primary tracking-wide uppercase mb-2">
            <ShieldCheck className="w-4 h-4" />
            {t('finances.cryptoSecurityBadge', { defaultValue: 'Certificat & Sécurité Cryptographique' })}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('finances.receiptVerifyTitle')}
          </h1>
          <p className="text-slate-500 text-xs sm:text-sm mt-1 max-w-md">
            {t('finances.receiptVerifySub')}
          </p>
        </div>
      ) : (
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80">
          <div>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-50 border border-blue-200/60 text-[11px] font-semibold text-blue-700 tracking-wide uppercase mb-1">
              <ShieldCheck className="w-3 h-3" />
              {t('finances.fraudControlBadge', { defaultValue: 'Contrôle Anti-Fraude Financier' })}
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              {t('finances.receiptVerifyTitle')}
            </h1>
            <p className="text-slate-500 text-xs sm:text-sm mt-0.5">
              {t('finances.receiptVerifySub')}
            </p>
          </div>
        </div>
      )}

      {/* ── Formulaire de recherche et de vérification ───────────────── */}
      <div className="bg-white rounded-2xl shadow-sm border border-slate-200/90 p-5 sm:p-6 space-y-5">
        <form onSubmit={handleSubmit} className="space-y-3">
          <label htmlFor="verify-q" className="block text-xs font-bold uppercase tracking-wider text-slate-500">
            {t('finances.verifyInputLabel')}
          </label>
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-3.5 top-3 text-slate-400" size={16} />
              <input
                id="verify-q"
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t('finances.verifyPlaceholder', { defaultValue: "Ex: REC-1-202609-00042 ou collez l'UUID du reçu..." })}
                className="w-full pl-10 pr-4 py-2.5 bg-slate-50 rounded-xl border border-slate-200 text-sm font-mono text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                autoComplete="off"
                spellCheck={false}
              />
            </div>
            <button
              type="submit"
              disabled={status === 'loading'}
              className="inline-flex items-center gap-2 rounded-xl bg-primary text-white px-5 py-2.5 text-sm font-semibold hover:bg-primary-hover shadow-sm shadow-primary/20 transition-all disabled:opacity-60"
            >
              {status === 'loading'
                ? <Loader2 className="w-4 h-4 animate-spin" />
                : <Search className="w-4 h-4" />}
              {t('finances.verifySubmit')}
            </button>
          </div>
          <p className="text-[11px] text-slate-400 flex items-center gap-1.5">
            <QrCode size={13} className="text-primary" />
            {t('finances.qrScanHint', { defaultValue: 'Scannez le QR code présent sur le reçu papier pour une authentification instantanée.' })}
          </p>
        </form>

        {status === 'loading' && (
          <div className="py-12 flex flex-col items-center justify-center">
            <Loader2 className="w-8 h-8 text-primary animate-spin mb-3" />
            <p className="text-slate-600 text-xs font-semibold">{t('finances.verifying')}</p>
          </div>
        )}

        {/* ── Reçu authentifié avec succès ───────────────────────────── */}
        {status === 'valid' && receiptData && (
          <div className="space-y-5 animate-in fade-in duration-300">
            {/* Bannière de certification verte */}
            <div className="flex flex-col items-center p-5 bg-gradient-to-br from-emerald-500/10 via-emerald-500/5 to-transparent rounded-2xl border border-emerald-200 text-center">
              <div className="w-12 h-12 rounded-full bg-emerald-100 text-emerald-700 flex items-center justify-center mb-2 shadow-sm">
                <CheckCircle2 size={28} />
              </div>
              <h2 className="text-base font-extrabold text-emerald-800">
                {t('finances.receiptValid')}
              </h2>
              <p className="text-xs text-emerald-700 mt-1 max-w-sm">
                {t('finances.receiptValidDesc', { defaultValue: "Ce document a été signé numériquement par la clé officielle de l'établissement. Aucune falsification détectée." })}
              </p>
              <div className="flex flex-wrap items-center justify-center gap-2 mt-3">
                <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                  {t('finances.sha256Ok', { defaultValue: 'Empreinte SHA-256 : Conforme' })}
                </span>
                <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                  {t('finances.rsaVerified', { defaultValue: 'Signature RSA-2048 : Vérifiée' })}
                </span>
              </div>
            </div>

            {/* Fiche détaillée du reçu */}
            <div className="bg-slate-50/80 rounded-2xl p-5 border border-slate-200/90 space-y-3.5 text-xs">
              <div className="flex items-center justify-between pb-2.5 border-b border-slate-200">
                <span className="text-slate-500 font-medium">{t('common.reference')}</span>
                <span className="font-mono font-bold text-sm text-slate-900 bg-white px-2.5 py-1 rounded-lg border border-slate-200">
                  {receiptData.receipt_number}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <span className="text-slate-400 block mb-0.5 font-medium">{t('common.student')}</span>
                  <p className="font-bold text-slate-900 text-sm">{receiptData.student}</p>
                  {receiptData.student_matricule && (
                    <span className="font-mono text-[11px] text-slate-500">{receiptData.student_matricule}</span>
                  )}
                </div>

                <div>
                  <span className="text-slate-400 block mb-0.5 font-medium">{t('common.school')}</span>
                  <p className="font-bold text-slate-900 text-sm">{receiptData.school}</p>
                </div>

                <div>
                  <span className="text-slate-400 block mb-0.5 font-medium">{t('common.feeType')}</span>
                  <p className="font-semibold text-slate-800">{receiptData.fee_type}</p>
                </div>

                <div>
                  <span className="text-slate-400 block mb-0.5 font-medium">{t('common.date')}</span>
                  <p className="font-semibold text-slate-800">{formatDate(receiptData.date, dateLocale)}</p>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-200 flex items-center justify-between">
                <span className="text-sm font-bold text-slate-700">Montant Encaissé</span>
                <span className="text-xl font-extrabold text-emerald-700">
                  {formatMoney(receiptData.amount)}
                </span>
              </div>
            </div>

            {/* Détails cryptographiques et traçabilité */}
            <div className="rounded-2xl border border-indigo-100 bg-indigo-50/40 p-4 space-y-2">
              <div className="flex items-center justify-between pb-1">
                <p className="text-[11px] font-bold text-indigo-900 uppercase tracking-wider flex items-center gap-1.5">
                  <Hash size={13} className="text-indigo-600" />
                  {t('finances.traceabilityTitle')}
                </p>
                <span className="text-[10px] text-indigo-500 font-mono">Chaîne immuable</span>
              </div>
              <CryptoRow label="Empreinte SHA-256 (Hash)" value={receiptData.hash} keyName="hash" />
              <CryptoRow label="Chaînage précédent (Previous Hash)" value={receiptData.previous_hash} keyName="prev_hash" />
              <CryptoRow
                label="Signature numérique RSA"
                value={
                  receiptData.signature?.length > 80
                    ? `${receiptData.signature.slice(0, 64)}…`
                    : receiptData.signature
                }
                keyName="signature"
              />
            </div>

            {/* Boutons d'actions officielles */}
            <div className="flex flex-col sm:flex-row gap-3 pt-2">
              <button
                type="button"
                onClick={handleDownload}
                disabled={downloading}
                className="flex-1 bg-primary text-white py-2.5 rounded-xl font-semibold hover:bg-primary-hover shadow-sm transition-all inline-flex justify-center items-center gap-2 disabled:opacity-60 text-xs sm:text-sm"
              >
                {downloading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
                {downloading ? t('common.downloading') : 'Télécharger le Reçu PDF Officiel'}
              </button>
              <button
                type="button"
                onClick={handleDownloadKey}
                disabled={keyBusy}
                className="border border-slate-200 bg-white text-slate-700 py-2.5 px-4 rounded-xl font-semibold hover:bg-slate-50 transition-all inline-flex justify-center items-center gap-2 disabled:opacity-60 text-xs sm:text-sm"
              >
                {keyBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <KeyRound className="w-4 h-4" />}
                {keyBusy ? t('common.downloading') : t('finances.downloadPublicKey')}
              </button>
            </div>
          </div>
        )}

        {/* ── Reçu frauduleux ou inexistant ─────────────────────────── */}
        {status === 'invalid' && (
          <div className="space-y-4 animate-in fade-in duration-300">
            <div className="flex flex-col items-center p-6 bg-rose-50 rounded-2xl border border-rose-200 text-center">
              <div className="w-12 h-12 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center mb-2">
                <XCircle size={28} />
              </div>
              <h2 className="text-base font-extrabold text-rose-800">{t('finances.receiptInvalid')}</h2>
              <p className="text-rose-600 text-xs mt-1.5 max-w-sm">
                {errorMessage || t('errors.fraudWarning')}
              </p>
            </div>
          </div>
        )}
      </div>

      {!inApp ? (
        <div className="flex items-center justify-center gap-4 text-xs text-slate-400">
          {isAuthenticated ? (
            <Link to="/finances" className="text-primary font-semibold hover:underline inline-flex items-center gap-1">
              <ArrowLeft className="w-3.5 h-3.5" />
              Retour au module Finances
            </Link>
          ) : (
            <Link to="/login" className="text-primary font-semibold hover:underline inline-flex items-center gap-1">
              Connexion à EduCore
            </Link>
          )}
        </div>
      ) : null}
    </div>
  );
};

export default ReceiptVerification;
