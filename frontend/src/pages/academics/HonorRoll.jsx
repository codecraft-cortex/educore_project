import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { ArrowLeft, Award, Download, Loader2, RefreshCw, Trash2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { fetchClassesList } from '../../services/classesService';
import {
  downloadHonorRollPdf,
  downloadHonorRollBulkPdf,
  fetchHonorRollAwards,
  fetchHonorRollEligible,
  fetchPeriodes,
  issueHonorRoll,
  revokeHonorRoll,
} from '../../services/academicService';
import { downloadBlob } from '../../utils/format';

const HonorRoll = () => {
  const { t } = useTranslation();
  const { effectiveRole, user } = useAuth();
  const isAdmin = effectiveRole === 'admin';

  const [classes, setClasses] = useState([]);
  const [periodes, setPeriodes] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [periodeId, setPeriodeId] = useState('');
  const [criterion, setCriterion] = useState('top_n');
  const [topN, setTopN] = useState('5');
  const [minAverage, setMinAverage] = useState('12');
  const [reason, setReason] = useState('');
  const [eligible, setEligible] = useState([]);
  const [selected, setSelected] = useState([]);
  const [awards, setAwards] = useState([]);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [hint, setHint] = useState('');

  const selectedClass = classes.find((c) => String(c.id) === String(classeId));
  const isTitulaire = Boolean(
    selectedClass && (
      selectedClass.titulaire === user?.id ||
      selectedClass.titulaire?.id === user?.id
    )
  );
  const canIssue = isAdmin || isTitulaire;

  useEffect(() => {
    Promise.all([fetchClassesList({ active: true }), fetchPeriodes()])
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

  const loadEligible = async () => {
    if (!classeId || !periodeId) return;
    setLoading(true);
    setError('');
    setHint('');
    try {
      const parsedTopN = parseInt(topN, 10) || 5;
      const parsedMinAvg = isNaN(parseFloat(minAverage)) ? 12 : parseFloat(minAverage);
      const data = await fetchHonorRollEligible({
        classe_id: classeId,
        periode_id: periodeId,
        criterion,
        top_n: parsedTopN,
        min_average: parsedMinAvg,
      });
      const rows = data.eligible || [];
      setEligible(rows);
      setSelected(rows.map((r) => r.student_id));
      setHint(data.hint || '');
      // Ne jamais préremplir avec le motif du 1er élève (sinon même reason pour tous)
      setReason('');
    } catch (err) {
      setError(err.response?.data?.error || t('errors.loadFailed'));
      setEligible([]);
    } finally {
      setLoading(false);
    }
  };

  const loadAwards = async () => {
    if (!classeId || !periodeId) return;
    try {
      const data = await fetchHonorRollAwards({ classe: classeId, periode: periodeId });
      setAwards(Array.isArray(data) ? data : data.results || []);
    } catch {
      setAwards([]);
    }
  };

  useEffect(() => {
    if (classeId && periodeId) {
      loadEligible();
      loadAwards();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId, periodeId, criterion, topN, minAverage]);

  const toggleStudent = (id) => {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  };

  const handleIssue = async () => {
    if (!selected.length) {
      setError(t('academics.honorRollSelectStudents'));
      return;
    }
    setBusy(true);
    setMessage('');
    setError('');
    try {
      const custom = reason.trim();
      const parsedTopN = parseInt(topN, 10) || 5;
      const parsedMinAvg = isNaN(parseFloat(minAverage)) ? 12 : parseFloat(minAverage);
      const result = await issueHonorRoll({
        classe_id: Number(classeId),
        periode_id: Number(periodeId),
        criterion,
        top_n: parsedTopN,
        min_average: parsedMinAvg,
        // Motif personnalisé par élève sauf texte libre partagé saisi
        reason: custom,
        shared_reason: Boolean(custom),
        student_ids: selected,
      });
      setMessage(result.message || t('academics.honorRollIssued', { count: result.issued }));
      await Promise.all([loadAwards(), loadEligible()]);
    } catch (err) {
      setError(err.response?.data?.error || t('academics.honorRollIssueFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleDownload = async (award) => {
    try {
      const blob = await downloadHonorRollPdf(award.id);
      downloadBlob(blob, `tableau-honneur-${award.student_matricule || award.id}.pdf`);
    } catch {
      setError(t('errors.downloadFailed'));
    }
  };

  const handleBulkDownload = async () => {
    if (!classeId || !periodeId || awards.length === 0) return;
    setBulkBusy(true);
    setError('');
    try {
      const blob = await downloadHonorRollBulkPdf({
        classeId: Number(classeId),
        periodeId: Number(periodeId),
      });
      const cls = classes.find((c) => String(c.id) === String(classeId));
      const per = periodes.find((p) => String(p.id) === String(periodeId));
      const name = `tableaux_honneur_${(cls?.nom || 'classe').replace(/\s+/g, '_')}_${(per?.nom || 'periode').replace(/\s+/g, '_')}.pdf`;
      downloadBlob(blob, name);
    } catch {
      setError(t('errors.downloadFailed'));
    } finally {
      setBulkBusy(false);
    }
  };

  const handleRevoke = async (award) => {
    if (!window.confirm(t('academics.honorRollRevokeConfirm'))) return;
    setBusy(true);
    setError('');
    try {
      await revokeHonorRoll(award.id);
      setMessage(t('academics.honorRollRevoked'));
      await Promise.all([loadAwards(), loadEligible()]);
    } catch (err) {
      setError(err?.response?.data?.error || t('academics.honorRollRevokeFailed'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div className="flex items-center gap-3">
          <Link to="/academics" className="p-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-500 shadow-2xs">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-amber-50 border border-amber-200/60 text-[11px] font-semibold text-amber-700 tracking-wide uppercase mb-1">
              <Award className="w-3 h-3" />
              Certificats Officiels & Tableaux d&apos;Honneur
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">{t('academics.honorRollTitle')}</h1>
            <p className="text-xs sm:text-sm text-slate-500 mt-0.5">{t('academics.honorRollLede')}</p>
          </div>
        </div>

        {isAdmin && (
          <Link
            to="/settings?tab=school"
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-amber-200 bg-amber-50/70 hover:bg-amber-100 text-xs font-semibold text-amber-900 shadow-2xs transition-colors"
          >
            <span className="w-2 h-2 rounded-full bg-amber-500" />
            Personnaliser le modèle & les ornements
          </Link>
        )}
      </div>

      <div className="bg-white border border-gray-200 rounded-2xl p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <label className="block text-sm">
            <span className="text-gray-600 font-medium">{t('common.class')}</span>
            <Select
              className="mt-1 w-full border border-gray-200 rounded-xl px-3 py-2"
              value={classeId}
              onChange={(e) => setClasseId(e.target.value)}
            >
              {classes.map((c) => (
                <option key={c.id} value={c.id}>{c.nom}</option>
              ))}
            </Select>
          </label>

          <label className="block text-sm">
            <span className="text-gray-600 font-medium">{t('common.period')}</span>
            <Select
              className="mt-1 w-full border border-gray-200 rounded-xl px-3 py-2"
              value={periodeId}
              onChange={(e) => setPeriodeId(e.target.value)}
            >
              {periodes.map((p) => (
                <option key={p.id} value={p.id}>{p.nom_display || p.nom}</option>
              ))}
            </Select>
          </label>

          <label className="block text-sm">
            <span className="text-gray-600 font-medium">{t('academics.honorRollCriterion')}</span>
            <Select
              className="mt-1 w-full border border-gray-200 rounded-xl px-3 py-2"
              value={criterion}
              onChange={(e) => setCriterion(e.target.value)}
            >
              <option value="top_n">{t('academics.honorRollTopN')}</option>
              <option value="min_average">{t('academics.honorRollMinAvg')}</option>
            </Select>
          </label>

          {criterion === 'top_n' ? (
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('academics.honorRollTopNValue')}</span>
              <input
                type="number"
                min={1}
                max={50}
                className="mt-1 w-full border border-gray-200 rounded-xl px-3 py-2"
                value={topN}
                onChange={(e) => setTopN(e.target.value)}
                onBlur={() => {
                  const val = parseInt(topN, 10);
                  if (!val || val < 1) setTopN('5');
                  else if (val > 50) setTopN('50');
                }}
              />
            </label>
          ) : (
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('academics.honorRollMinAvgValue')}</span>
              <input
                type="number"
                min={0}
                max={20}
                step={0.5}
                className="mt-1 w-full border border-gray-200 rounded-xl px-3 py-2"
                value={minAverage}
                onChange={(e) => setMinAverage(e.target.value)}
                onBlur={() => {
                  const val = parseFloat(minAverage);
                  if (isNaN(val) || val < 0) setMinAverage('12');
                  else if (val > 20) setMinAverage('20');
                }}
              />
            </label>
          )}
        </div>

        <label className="block text-sm">
          <span className="text-gray-600 font-medium">{t('academics.honorRollReason')}</span>
          <textarea
            className="mt-1 w-full border border-gray-200 rounded-xl px-3 py-2 min-h-[88px]"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder={t('academics.honorRollReasonPlaceholder')}
          />
          <span className="text-xs text-gray-400 mt-1 block">{t('academics.honorRollReasonHelp')}</span>
        </label>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={loadEligible}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-gray-200 text-sm font-medium hover:bg-gray-50"
          >
            <RefreshCw className="w-4 h-4" />
            {t('common.refresh')}
          </button>
          {canIssue ? (
            <button
              type="button"
              disabled={busy || !selected.length}
              onClick={handleIssue}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-primary text-white text-sm font-medium disabled:opacity-50"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Award className="w-4 h-4" />}
              {t('academics.honorRollIssue')}
            </button>
          ) : null}
        </div>

        {message ? <p className="text-sm text-green-700 bg-green-50 rounded-xl px-3 py-2">{message}</p> : null}
        {error ? <p className="text-sm text-red-700 bg-red-50 rounded-xl px-3 py-2">{error}</p> : null}
        {hint ? <p className="text-sm text-amber-700 bg-amber-50 rounded-xl px-3 py-2">{hint}</p> : null}
      </div>

      <div className="bg-white border border-gray-200 rounded-2xl overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-100 flex items-center justify-between">
          <h2 className="font-semibold text-gray-900">
            {t('academics.honorRollEligible')} ({eligible.length})
          </h2>
          {loading ? <Loader2 className="w-4 h-4 animate-spin text-gray-400" /> : null}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-gray-500">
              <tr>
                <th className="px-4 py-2 text-left w-10" />
                <th className="px-4 py-2 text-left">{t('common.student')}</th>
                <th className="px-4 py-2 text-left">{t('common.matricule')}</th>
                <th className="px-4 py-2 text-left">{t('common.average')}</th>
                <th className="px-4 py-2 text-left">{t('common.rank')}</th>
                <th className="px-4 py-2 text-left">{t('common.mention')}</th>
              </tr>
            </thead>
            <tbody>
              {eligible.map((row) => (
                <tr key={row.student_id} className="border-t border-gray-100">
                  <td className="px-4 py-2">
                    <input
                      type="checkbox"
                      checked={selected.includes(row.student_id)}
                      onChange={() => toggleStudent(row.student_id)}
                    />
                  </td>
                  <td className="px-4 py-2 font-medium text-gray-900">{row.student_nom}</td>
                  <td className="px-4 py-2 text-gray-600">{row.student_matricule}</td>
                  <td className="px-4 py-2">{row.moyenne_generale}</td>
                  <td className="px-4 py-2">
                    {row.rang != null ? `${row.rang}${row.effectif_classe ? `/${row.effectif_classe}` : ''}` : '—'}
                  </td>
                  <td className="px-4 py-2">{row.mention_display || row.mention || '—'}</td>
                </tr>
              ))}
              {!loading && !eligible.length ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-gray-400">
                    {t('academics.honorRollEmpty')}
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </div>

      <div className="bg-white border border-gray-200 rounded-2xl overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-100 flex items-center justify-between gap-3 flex-wrap">
          <h2 className="font-semibold text-gray-900">
            {t('academics.honorRollIssuedList')} ({awards.length})
          </h2>
          <button
            type="button"
            onClick={handleBulkDownload}
            disabled={bulkBusy || busy || !classeId || !periodeId || awards.length === 0}
            className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-gray-200 text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
          >
            {bulkBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            {t('academics.downloadClassHonorRoll')}
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-gray-500">
              <tr>
                <th className="px-4 py-2 text-left">{t('common.student')}</th>
                <th className="px-4 py-2 text-left">{t('common.average')}</th>
                <th className="px-4 py-2 text-left">{t('academics.honorRollReason')}</th>
                <th className="px-4 py-2 text-right">{t('common.actions')}</th>
              </tr>
            </thead>
            <tbody>
              {awards.map((a) => (
                <tr key={a.id} className="border-t border-gray-100">
                  <td className="px-4 py-2 font-medium">{a.student_nom}</td>
                  <td className="px-4 py-2">{a.moyenne}</td>
                  <td className="px-4 py-2 text-gray-600 max-w-md truncate" title={a.reason}>{a.reason}</td>
                  <td className="px-4 py-2 text-right">
                    <div className="inline-flex items-center gap-3">
                      <button
                        type="button"
                        onClick={() => handleDownload(a)}
                        className="inline-flex items-center gap-1 text-primary hover:underline"
                      >
                        <Download className="w-4 h-4" />
                        PDF
                      </button>
                      {canIssue ? (
                        <button
                          type="button"
                          onClick={() => handleRevoke(a)}
                          disabled={busy}
                          className="inline-flex items-center gap-1 text-rose-600 hover:underline disabled:opacity-50"
                        >
                          <Trash2 className="w-4 h-4" />
                          {t('academics.honorRollRevoke')}
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
              {!awards.length ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-gray-400">
                    {t('academics.honorRollNoAwards')}
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default HonorRoll;
