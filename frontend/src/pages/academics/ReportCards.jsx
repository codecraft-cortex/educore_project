import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { ArrowLeft, Download, FileText, Loader2, PenLine, RefreshCw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { fetchClassesList } from '../../services/classesService';
import {
  downloadBulletinPdf,
  downloadBulletinsBulkPdf,
  fetchBulletins,
  fetchPeriodes,
  generateBulletins,
  signBulletin,
} from '../../services/academicService';
import { downloadBlob, formatDate, dateLocaleFromI18n } from '../../utils/format';
import { InlineLoader } from '../../components/Loading';

const ReportCards = () => {
  const { t, i18n } = useTranslation();
  const { effectiveRole, user } = useAuth();
  const isAdmin = effectiveRole === 'admin';
  const dateLocale = dateLocaleFromI18n(i18n.language);

  const [classes, setClasses] = useState([]);
  const [periodes, setPeriodes] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [periodeId, setPeriodeId] = useState('');
  const [bulletins, setBulletins] = useState([]);

  const selectedClass = classes.find((c) => String(c.id) === String(classeId));
  const isTitulaire = Boolean(
    selectedClass && (
      selectedClass.titulaire === user?.id ||
      selectedClass.titulaire?.id === user?.id
    )
  );
  const canGenerate = isAdmin || isTitulaire;
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([fetchClassesList({ active: true }), fetchPeriodes({ emises: 1 })])
      .then(([cls, per]) => {
        const classList = Array.isArray(cls) ? cls : cls.results || [];
        const periodeList = Array.isArray(per) ? per : per.results || [];
        setClasses(classList);
        setPeriodes(periodeList);
        if (classList[0]) setClasseId(String(classList[0].id));
        if (periodeList[0]) setPeriodeId(String(periodeList[0].id));
      })
      .catch(() => setError(t('academics.loadClassesPeriodsFailed')));
  }, [t]);

  const loadBulletins = async () => {
    if (!classeId || !periodeId) return;
    setLoading(true);
    setError('');
    try {
      const data = await fetchBulletins({ classe: classeId, periode: periodeId });
      setBulletins(Array.isArray(data) ? data : data.results || []);
    } catch {
      setError(t('errors.loadFailed'));
      setBulletins([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (classeId && periodeId) loadBulletins();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId, periodeId]);

  const handleGenerate = async () => {
    setBusy(true);
    setMessage('');
    setError('');
    try {
      const result = await generateBulletins({
        classe_id: Number(classeId),
        periode_id: Number(periodeId),
      });
      setMessage(result.message || t('academics.bulletinsGenerated', { count: result.generated }));
      await loadBulletins();
    } catch (err) {
      setError(err.response?.data?.error || t('academics.generateFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleSign = async (id) => {
    setBusy(true);
    try {
      await signBulletin(id);
      await loadBulletins();
    } catch (err) {
      setError(err.response?.data?.error || t('academics.signFailed'));
    } finally {
      setBusy(false);
    }
  };

  const [downloadingId, setDownloadingId] = useState(null);

  const handleDownload = async (b, lang = 'fr') => {
    const key = `${b.id}-${lang}`;
    setDownloadingId(key);
    setError('');
    try {
      const blob = await downloadBulletinPdf(b.id, lang);
      downloadBlob(blob, `bulletin-${b.student_matricule || b.id}_${lang.toUpperCase()}.pdf`);
    } catch {
      setError(t('errors.downloadFailed'));
    } finally {
      setDownloadingId(null);
    }
  };

  const handleBulkDownload = async (lang = 'fr') => {
    if (!classeId || !periodeId || bulletins.length === 0) return;
    setBulkBusy(lang);
    setError('');
    try {
      const blob = await downloadBulletinsBulkPdf({
        classeId: Number(classeId),
        periodeId: Number(periodeId),
        lang,
      });
      const cls = classes.find((c) => String(c.id) === String(classeId));
      const per = periodes.find((p) => String(p.id) === String(periodeId));
      const name = `bulletins_${(cls?.nom || 'classe').replace(/\s+/g, '_')}_${(per?.nom || 'periode').replace(/\s+/g, '_')}_${lang.toUpperCase()}.pdf`;
      downloadBlob(blob, name);
    } catch {
      setError(t('errors.downloadFailed'));
    } finally {
      setBulkBusy(false);
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div className="flex items-center space-x-4">
          <Link to="/academics" className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 text-gray-500">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">{t('academics.reportsPageTitle')}</h1>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <div className="inline-flex rounded-lg shadow-2xs border border-gray-200 bg-white p-0.5">
            <button
              type="button"
              onClick={() => handleBulkDownload('fr')}
              disabled={Boolean(bulkBusy) || busy || !classeId || !periodeId || bulletins.length === 0}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-gray-700 hover:text-primary hover:bg-gray-50 disabled:opacity-50 transition-colors"
              title="Télécharger tous les bulletins de la classe en Français"
            >
              {bulkBusy === 'fr' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5 text-primary" />}
              <span>Classe (FR)</span>
            </button>
            <div className="w-[1px] bg-gray-200 my-1" />
            <button
              type="button"
              onClick={() => handleBulkDownload('en')}
              disabled={Boolean(bulkBusy) || busy || !classeId || !periodeId || bulletins.length === 0}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-gray-700 hover:text-indigo-600 hover:bg-indigo-50/50 disabled:opacity-50 transition-colors"
              title="Download all class report cards in English"
            >
              {bulkBusy === 'en' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5 text-indigo-600" />}
              <span>Class (EN)</span>
            </button>
          </div>
          {canGenerate ? (
            <button
              type="button"
              onClick={handleGenerate}
              disabled={busy || !classeId || !periodeId}
              className="bg-primary text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center disabled:opacity-60"
            >
              {busy ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <RefreshCw className="w-4 h-4 mr-2" />}
              {t('academics.generateClass')}
            </button>
          ) : null}
        </div>
      </div>

      {(error || message) && (
        <div className={`rounded-lg px-4 py-3 text-sm ${error ? 'bg-red-50 text-red-700 border border-red-200' : 'bg-green-50 text-green-700 border border-green-200'}`}>
          {error || message}
        </div>
      )}

      <div className="glass-light p-4 rounded-xl flex flex-wrap gap-4">
        <div className="flex-1 min-w-[180px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.class')}</label>
          <Select value={classeId} onChange={(e) => setClasseId(e.target.value)} className="block w-full px-3 py-2 border rounded-lg text-sm">
            {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
          </Select>
        </div>
        <div className="flex-1 min-w-[180px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.period')}</label>
          <Select value={periodeId} onChange={(e) => setPeriodeId(e.target.value)} className="block w-full px-3 py-2 border rounded-lg text-sm">
            {periodes.map((p) => <option key={p.id} value={p.id}>{p.nom_display || p.nom}</option>)}
          </Select>
        </div>
      </div>

      <div className="glass-light rounded-xl overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-gray-500 flex justify-center"><InlineLoader label={t('common.loading')} /></div>
        ) : (
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.student')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.average')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.rank')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.mention')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('academics.decision')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.signature')}</th>
                <th className="px-6 py-3" />
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {bulletins.map((b) => (
                <tr key={b.id}>
                  <td className="px-6 py-4 text-sm font-medium text-gray-900">
                    {b.student_nom}
                    <span className="block text-xs text-gray-400">{b.student_matricule}</span>
                  </td>
                  <td className={`px-6 py-4 text-sm font-semibold ${b.moyenne_generale != null && Number(b.moyenne_generale) < 10 ? 'text-red-600' : 'text-gray-900'}`}>
                    {b.moyenne_generale ?? '—'}
                  </td>
                  <td className="px-6 py-4 text-sm">{b.rang ?? '—'}</td>
                  <td className="px-6 py-4 text-sm">{b.mention_display || b.mention || '—'}</td>
                  <td className="px-6 py-4 text-sm">
                    {b.periode_type === 'annuel' && b.decision
                      ? t(`academics.decision_${b.decision}`, { defaultValue: b.decision })
                      : '—'}
                  </td>
                  <td className="px-6 py-4 text-sm">
                    {b.signature_date ? formatDate(b.signature_date, dateLocale) : t('academics.notSigned')}
                  </td>
                  <td className="px-6 py-4 text-right space-x-2">
                    {!b.signature_date && (
                      <button type="button" onClick={() => handleSign(b.id)} className="inline-flex items-center text-sm text-primary hover:underline">
                        <PenLine className="w-4 h-4 mr-1" /> {t('common.sign')}
                      </button>
                    )}
                    <div className="inline-flex items-center gap-1.5 align-middle">
                      <button
                        type="button"
                        onClick={() => handleDownload(b, 'fr')}
                        disabled={downloadingId === `${b.id}-fr`}
                        title="Télécharger le bulletin en Français"
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs font-semibold border border-slate-200 bg-white hover:bg-primary/10 hover:text-primary hover:border-primary/30 text-slate-700 shadow-2xs transition-all disabled:opacity-50"
                      >
                        {downloadingId === `${b.id}-fr` ? <Loader2 className="w-3 h-3 animate-spin" /> : <FileText className="w-3 h-3 text-primary" />}
                        PDF (FR)
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDownload(b, 'en')}
                        disabled={downloadingId === `${b.id}-en`}
                        title="Download report card in English"
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs font-semibold border border-slate-200 bg-white hover:bg-indigo-50 hover:text-indigo-600 hover:border-indigo-300 text-slate-700 shadow-2xs transition-all disabled:opacity-50"
                      >
                        {downloadingId === `${b.id}-en` ? <Loader2 className="w-3 h-3 animate-spin" /> : <FileText className="w-3 h-3 text-indigo-600" />}
                        PDF (EN)
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {bulletins.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-6 py-10 text-center text-sm text-gray-400">
                    {t('academics.noReportCards')}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default ReportCards;
