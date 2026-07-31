import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { CheckCircle, XCircle, FileText, ArrowLeft } from 'lucide-react';
import logo from '../../assets/logo.png';
import { verifyReceiptPublic, downloadVerifiedReceiptPdf } from '../../services/financeService';
import { dateLocaleFromI18n, downloadBlob, formatDate, formatMoney } from '../../utils/format';

const ReceiptVerification = () => {
  const { t, i18n } = useTranslation();
  const dateLocale = dateLocaleFromI18n(i18n.language);
  const { id } = useParams();
  const [status, setStatus] = useState('loading'); // loading | valid | invalid
  const [receiptData, setReceiptData] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const run = async () => {
      setStatus('loading');
      setErrorMessage('');
      try {
        const data = await verifyReceiptPublic(id);
        if (cancelled) return;
        if (data?.valid) {
          setReceiptData(data);
          setStatus('valid');
        } else {
          setStatus('invalid');
          setErrorMessage(data?.error || t('errors.receiptAuthFailed'));
        }
      } catch (err) {
        if (cancelled) return;
        setStatus('invalid');
        setErrorMessage(
          err.response?.data?.error ||
            t('errors.documentAuthFailed')
        );
      }
    };

    if (id) run();
    return () => {
      cancelled = true;
    };
  }, [id, t]);

  const handleDownload = async () => {
    setDownloading(true);
    try {
      const blob = await downloadVerifiedReceiptPdf(id);
      downloadBlob(blob, `${receiptData?.receipt_number || 'recu'}.pdf`);
    } catch {
      setErrorMessage(t('errors.downloadFailed'));
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center items-center py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8 bg-white p-8 rounded-2xl shadow-xl border border-gray-100 relative overflow-hidden">
        <div className="absolute top-0 right-0 -mt-4 -mr-4 w-24 h-24 bg-primary/10 rounded-full blur-xl" />

        <div className="flex flex-col items-center">
          <img src={logo} alt="EduCore" className="h-12 w-auto mb-6" />
          <h2 className="text-2xl font-bold text-gray-900 text-center">{t('finances.receiptVerifyTitle')}</h2>
          <p className="text-gray-500 text-sm mt-1 text-center">{t('finances.receiptVerifySub')}</p>
        </div>

        <div className="mt-8">
          {status === 'loading' && (
            <div className="flex flex-col items-center justify-center py-8">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary" />
              <p className="mt-4 text-gray-600 font-medium">{t('finances.verifying')}</p>
            </div>
          )}

          {status === 'valid' && receiptData && (
            <div className="space-y-6">
              <div className="flex flex-col items-center justify-center py-4 bg-green-50 rounded-xl border border-green-100">
                <CheckCircle className="h-16 w-16 text-green-500 mb-2" />
                <h3 className="text-xl font-bold text-green-700">{t('finances.receiptValid')}</h3>
                <p className="text-xs text-green-600 mt-1">
                  {t('finances.hashSignature', {
                    hash: receiptData.hash_valid ? t('finances.hashOk') : t('finances.hashKo'),
                    signature: receiptData.signature_valid ? t('finances.hashOk') : t('finances.hashKo'),
                  })}
                </p>
              </div>

              <div className="bg-gray-50 rounded-xl p-5 border border-gray-200 space-y-3">
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">{t('common.reference')}</span>
                  <span className="font-bold text-gray-900">{receiptData.receipt_number}</span>
                </div>
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">{t('common.date')}</span>
                  <span className="font-medium text-gray-900">{formatDate(receiptData.date, dateLocale)}</span>
                </div>
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">{t('common.school')}</span>
                  <span className="font-medium text-gray-900">{receiptData.school}</span>
                </div>
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">{t('common.student')}</span>
                  <span className="font-medium text-gray-900">
                    {receiptData.student}
                    {receiptData.student_matricule ? ` (${receiptData.student_matricule})` : ''}
                  </span>
                </div>
                <div className="flex justify-between pb-3 border-b border-gray-200">
                  <span className="text-gray-500 text-sm">{t('common.feeType')}</span>
                  <span className="font-medium text-gray-900">{receiptData.fee_type}</span>
                </div>
                <div className="flex justify-between pt-1">
                  <span className="text-gray-500 text-sm">{t('common.amount')}</span>
                  <span className="font-bold text-primary">{formatMoney(receiptData.amount)}</span>
                </div>
              </div>

              <button
                type="button"
                onClick={handleDownload}
                disabled={downloading}
                className="w-full bg-primary text-white py-3 rounded-lg font-medium hover:bg-primary-hover transition-colors shadow-sm flex justify-center items-center disabled:opacity-60"
              >
                <FileText className="w-5 h-5 mr-2" />
                {downloading ? t('common.downloading') : t('common.downloadPdf')}
              </button>
            </div>
          )}

          {status === 'invalid' && (
            <div className="space-y-6">
              <div className="flex flex-col items-center justify-center py-6 bg-red-50 rounded-xl border border-red-100">
                <XCircle className="h-16 w-16 text-red-500 mb-2" />
                <h3 className="text-xl font-bold text-red-700">{t('finances.receiptInvalid')}</h3>
                <p className="text-red-500 text-sm text-center mt-2 px-4">
                  {errorMessage || t('errors.fraudWarning')}
                </p>
              </div>
              <div className="text-center">
                <Link to="/login" className="text-primary font-medium hover:underline text-sm flex items-center justify-center">
                  <ArrowLeft className="w-4 h-4 mr-1" />
                  {t('common.back')}
                </Link>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ReceiptVerification;
