import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, Edit3, Loader2, Package, Plus, ArrowLeftRight, Trash2, X } from 'lucide-react';
import ImportExcelButton from '../../components/ImportExcelButton';
import { useAuth } from '../../context/AuthContext';
import {
  createArticle,
  createMouvement,
  deleteMouvement,
  downloadStockArticlesTemplate,
  fetchArticles,
  fetchMouvements,
  importStockArticlesFile,
  updateArticle,
  updateMouvement,
} from '../../services/stockService';
import { fetchFeeTypes } from '../../services/financeService';
import { fetchStudents } from '../../services/studentService';
import { formatImportResultMessage } from '../../services/excelImportService';
import { downloadBlob, formatDate, formatMoney } from '../../utils/format';

const EMPTY_ARTICLE = {
  nom: '',
  reference: '',
  categorie: 'uniforme',
  seuil_alerte: 10,
  prix_achat: '',
  prix_vente: '',
  quantite_initiale: '',
};

const EMPTY_MVT = {
  article: '',
  type_mvt: 'entree',
  quantite: '',
  motif: '',
  link_finance: false,
  student_id: '',
  fee_type_id: '',
  student_q: '',
};

const StockDashboard = () => {
  const { t } = useTranslation();
  const { effectiveRole } = useAuth();
  const canWrite = effectiveRole === 'admin';

  const [articles, setArticles] = useState([]);
  const [mouvements, setMouvements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [modal, setModal] = useState(null); // 'article' | 'mouvement' | null
  const [editingMvtId, setEditingMvtId] = useState(null);
  const [editingArticleId, setEditingArticleId] = useState(null);
  const [showInactive, setShowInactive] = useState(false);
  const [articleForm, setArticleForm] = useState(EMPTY_ARTICLE);
  const [mvtForm, setMvtForm] = useState(EMPTY_MVT);
  const [feeTypes, setFeeTypes] = useState([]);
  const [studentHits, setStudentHits] = useState([]);

  const categories = useMemo(
    () => [
      { value: 'uniforme', label: t('stock.catUniform') },
      { value: 'livre', label: t('stock.catBook') },
      { value: 'materiel', label: t('stock.catMaterial') },
      { value: 'fourniture', label: t('stock.catSupply') },
      { value: 'autre', label: t('stock.catOther') },
    ],
    [t],
  );

  const mvtTypes = useMemo(
    () => [
      { value: 'entree', label: t('stock.mvtIn') },
      { value: 'sortie', label: t('stock.mvtOut') },
      { value: 'retour', label: t('stock.mvtReturn') },
    ],
    [t],
  );

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const articleParams = { page_size: 100 };
      if (!showInactive) articleParams.is_active = true;
      const [a, m] = await Promise.all([
        fetchArticles(articleParams),
        fetchMouvements({ page_size: 20, ordering: '-date_mvt' }),
      ]);
      setArticles(a.results || []);
      setMouvements(m.results || []);
      setError('');
    } catch {
      setError(t('errors.loadStock'));
    } finally {
      setLoading(false);
    }
  }, [t, showInactive]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!canWrite) return undefined;
    let cancelled = false;
    fetchFeeTypes({ active: true })
      .then((data) => {
        if (!cancelled) setFeeTypes(Array.isArray(data) ? data : data.results || []);
      })
      .catch(() => {
        if (!cancelled) setFeeTypes([]);
      });
    return () => { cancelled = true; };
  }, [canWrite]);

  useEffect(() => {
    if (!mvtForm.link_finance || mvtForm.type_mvt !== 'sortie') {
      setStudentHits([]);
      return undefined;
    }
    const q = (mvtForm.student_q || '').trim();
    if (q.length < 2) {
      setStudentHits([]);
      return undefined;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      fetchStudents({ search: q, pageSize: 8 })
        .then((data) => {
          if (!cancelled) setStudentHits(data?.results || data || []);
        })
        .catch(() => {
          if (!cancelled) setStudentHits([]);
        });
    }, 250);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [mvtForm.link_finance, mvtForm.type_mvt, mvtForm.student_q]);

  const lowStock = useMemo(
    () => articles.filter((a) => a.en_rupture || a.quantite_actuelle <= a.seuil_alerte),
    [articles],
  );

  const closeModal = () => {
    setModal(null);
    setEditingMvtId(null);
    setEditingArticleId(null);
    setArticleForm(EMPTY_ARTICLE);
    setMvtForm(EMPTY_MVT);
  };

  const openCreateArticle = () => {
    setEditingArticleId(null);
    setArticleForm(EMPTY_ARTICLE);
    setModal('article');
  };

  const openEditArticle = (a) => {
    setEditingArticleId(a.id);
    setArticleForm({
      nom: a.nom || '',
      reference: a.reference || '',
      categorie: a.categorie || 'uniforme',
      seuil_alerte: a.seuil_alerte ?? 10,
      prix_achat: a.prix_achat != null ? String(a.prix_achat) : '',
      prix_vente: a.prix_vente != null ? String(a.prix_vente) : '',
      quantite_initiale: '',
      is_active: a.is_active !== false,
    });
    setModal('article');
  };

  const openEditMouvement = (m) => {
    setEditingMvtId(m.id);
    setMvtForm({
      ...EMPTY_MVT,
      article: String(m.article),
      type_mvt: m.type_mvt || 'entree',
      quantite: String(m.quantite ?? ''),
      motif: m.motif || '',
    });
    setModal('mouvement');
  };

  const handleCreateArticle = async (e) => {
    e.preventDefault();
    if (!articleForm.nom.trim()) return;
    setBusy(true);
    setError('');
    try {
      const base = {
        nom: articleForm.nom.trim(),
        reference: articleForm.reference.trim(),
        categorie: articleForm.categorie,
        seuil_alerte: Number(articleForm.seuil_alerte) || 10,
        prix_achat: Number(articleForm.prix_achat) || 0,
        prix_vente: Number(articleForm.prix_vente) || 0,
      };
      if (editingArticleId) {
        await updateArticle(editingArticleId, {
          ...base,
          is_active: articleForm.is_active !== false,
        });
      } else {
        const qty = Number(articleForm.quantite_initiale) || 0;
        const created = await createArticle({
          ...base,
          quantite_actuelle: 0,
          is_active: true,
        });
        if (qty > 0) {
          await createMouvement({
            article: created.id,
            type_mvt: 'entree',
            quantite: qty,
            motif: t('stock.initialStock'),
          });
        }
      }
      closeModal();
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.nom?.[0] || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleDeactivateArticle = async (a) => {
    if (!canWrite) return;
    if (!window.confirm(t('stock.deactivateConfirm', { name: a.nom }))) return;
    setBusy(true);
    setError('');
    try {
      await updateArticle(a.id, { is_active: false });
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateMouvement = async (e) => {
    e.preventDefault();
    if (!mvtForm.article || !mvtForm.quantite) return;
    setBusy(true);
    setError('');
    try {
      const payload = {
        article: Number(mvtForm.article),
        type_mvt: mvtForm.type_mvt,
        quantite: Number(mvtForm.quantite),
        motif: mvtForm.motif.trim(),
      };
      if (
        !editingMvtId
        && mvtForm.type_mvt === 'sortie'
        && mvtForm.link_finance
        && mvtForm.student_id
        && mvtForm.fee_type_id
      ) {
        payload.link_finance = true;
        payload.student_id = Number(mvtForm.student_id);
        payload.fee_type_id = Number(mvtForm.fee_type_id);
      }
      if (editingMvtId) {
        await updateMouvement(editingMvtId, payload);
      } else {
        const created = await createMouvement(payload);
        if (created?.finance_warning) {
          setError(created.finance_warning);
        }
      }
      closeModal();
      await load();
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg = Array.isArray(detail) ? detail[0] : detail;
      setError(msg || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteMouvement = async (id) => {
    if (!canWrite) return;
    if (!window.confirm(t('stock.deleteMvtConfirm'))) return;
    setBusy(true);
    setError('');
    try {
      await deleteMouvement(id);
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleImportArticles = async (file) => {
    try {
      const result = await importStockArticlesFile(file);
      alert(formatImportResultMessage(result, t));
      await load();
    } catch (err) {
      const data = err?.response?.data;
      alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
    }
  };

  const handleDownloadStockTemplate = async () => {
    const blob = await downloadStockArticlesTemplate();
    downloadBlob(blob, 'template_import_stock_articles.xlsx');
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('stock.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('stock.title')}</h1>
          <p className="text-sm text-gray-500 mt-1">{t('stock.lede')}</p>
        </div>
        {canWrite ? (
          <div className="flex flex-wrap gap-2 items-center">
            <ImportExcelButton
              label={t('common.importExcel')}
              importingLabel={t('common.importing')}
              templateLabel={t('common.importTemplate')}
              onImport={handleImportArticles}
              onDownloadTemplate={handleDownloadStockTemplate}
            />
            <button
              type="button"
              onClick={() => setModal('mouvement')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-gray-200 bg-white text-sm font-medium text-gray-700 hover:bg-gray-50 shadow-sm"
            >
              <ArrowLeftRight className="w-4 h-4" />
              {t('stock.newMovement')}
            </button>
            <button
              type="button"
              onClick={openCreateArticle}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-medium hover:bg-primary-hover shadow-md shadow-primary/25"
            >
              <Plus className="w-4 h-4" />
              {t('stock.newArticle')}
            </button>
          </div>
        ) : (
          <p className="text-xs text-slate-500 max-w-xs sm:text-right">{t('stock.readOnlyNote')}</p>
        )}
      </div>

      {error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      ) : null}

      {lowStock.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
          <div className="flex items-center gap-2 font-semibold text-amber-800 mb-2">
            <AlertTriangle className="w-4 h-4" /> {t('stock.lowStockAlert', { count: lowStock.length })}
          </div>
          <ul className="text-sm text-amber-900 space-y-1">
            {lowStock.slice(0, 5).map((a) => (
              <li key={a.id}>
                {t('stock.remainingThreshold', {
                  name: a.nom,
                  qty: a.quantite_actuelle,
                  threshold: a.seuil_alerte,
                })}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-light rounded-xl overflow-hidden">
          <div className="p-4 border-b border-slate-200/70 font-bold text-gray-900 flex flex-wrap items-center justify-between gap-2">
            <span className="inline-flex items-center gap-2">
              <Package className="w-4 h-4 text-slate-500" /> {t('stock.articles')}
            </span>
            {canWrite ? (
              <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-600">
                <input
                  type="checkbox"
                  checked={showInactive}
                  onChange={(e) => setShowInactive(e.target.checked)}
                  className="rounded border-slate-300 text-primary"
                />
                {t('stock.showInactive')}
              </label>
            ) : null}
          </div>
          <table className="min-w-full divide-y divide-slate-100 text-sm">
            <thead className="bg-slate-50/80">
              <tr>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.article')}</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.quantity')}</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.price')}</th>
                {canWrite ? (
                  <th className="px-4 py-2.5 text-right text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.actions')}</th>
                ) : null}
              </tr>
            </thead>
            <tbody className="bg-white/60 divide-y divide-slate-100">
              {articles.map((a) => (
                <tr key={a.id} className={`hover:bg-slate-50/70 transition-colors ${a.is_active === false ? 'opacity-60' : ''}`}>
                  <td className="px-4 py-3">
                    <span className="font-medium text-slate-900">{a.nom}</span>
                    <span className="block text-xs text-slate-400">
                      {a.reference} · {a.categorie_display || a.categorie}
                      {a.is_active === false ? ` · ${t('common.inactive')}` : ''}
                    </span>
                  </td>
                  <td className={`px-4 py-3 ${a.en_rupture ? 'text-red-600 font-semibold' : 'text-slate-700'}`}>
                    {a.quantite_actuelle}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{formatMoney(a.prix_vente || a.prix_achat)}</td>
                  {canWrite ? (
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => openEditArticle(a)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium text-primary hover:bg-primary/10"
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                        {t('common.edit')}
                      </button>
                      {a.is_active !== false ? (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => handleDeactivateArticle(a)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
                        >
                          {t('stock.deactivate')}
                        </button>
                      ) : null}
                    </td>
                  ) : null}
                </tr>
              ))}
              {articles.length === 0 && (
                <tr><td colSpan={canWrite ? 4 : 3} className="px-4 py-8 text-center text-slate-400">{t('stock.noArticles')}</td></tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="glass-light rounded-xl overflow-hidden">
          <div className="p-4 border-b border-slate-200/70 font-bold text-gray-900">{t('stock.recentMovements')}</div>
          <ul className="divide-y divide-slate-100 bg-white/60">
            {mouvements.map((m) => (
              <li key={m.id} className="px-4 py-3 text-sm flex justify-between gap-3 hover:bg-slate-50/70 transition-colors">
                <div>
                  <p className="font-medium text-gray-900">{m.article_nom}</p>
                  <p className="text-slate-500">
                    {m.type_mvt_display} · {m.quantite} · {formatDate(m.date_mvt)}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-400">{m.enregistre_par_nom || ''}</span>
                  {canWrite ? (
                    <>
                      <button
                        type="button"
                        onClick={() => openEditMouvement(m)}
                        className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-primary"
                        title={t('common.edit')}
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteMouvement(m.id)}
                        className="p-1.5 rounded-lg text-slate-500 hover:bg-red-50 hover:text-red-600"
                        title={t('common.delete')}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </>
                  ) : null}
                </div>
              </li>
            ))}
            {mouvements.length === 0 && (
              <li className="px-4 py-8 text-center text-slate-400 text-sm">{t('stock.noMovements')}</li>
            )}
          </ul>
        </div>
      </div>

      {modal ? (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/40" onClick={closeModal}>
          <div
            className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-5"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">
                {modal === 'article'
                  ? (editingArticleId ? t('stock.editArticle') : t('stock.newArticle'))
                  : editingMvtId
                    ? t('stock.editMovement')
                    : t('stock.newMovement')}
              </h2>
              <button type="button" onClick={closeModal} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500" aria-label={t('common.close')}>
                <X className="w-4 h-4" />
              </button>
            </div>

            {modal === 'article' ? (
              <form onSubmit={handleCreateArticle} className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldName')}</label>
                  <input
                    required
                    value={articleForm.nom}
                    onChange={(e) => setArticleForm((f) => ({ ...f, nom: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldRef')}</label>
                    <input
                      value={articleForm.reference}
                      onChange={(e) => setArticleForm((f) => ({ ...f, reference: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldCategory')}</label>
                    <select
                      value={articleForm.categorie}
                      onChange={(e) => setArticleForm((f) => ({ ...f, categorie: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                    >
                      {categories.map((c) => (
                        <option key={c.value} value={c.value}>{c.label}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldBuyPrice')}</label>
                    <input
                      type="number"
                      min="0"
                      value={articleForm.prix_achat}
                      onChange={(e) => setArticleForm((f) => ({ ...f, prix_achat: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldSellPrice')}</label>
                    <input
                      type="number"
                      min="0"
                      value={articleForm.prix_vente}
                      onChange={(e) => setArticleForm((f) => ({ ...f, prix_vente: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  {!editingArticleId ? (
                    <div>
                      <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldInitialQty')}</label>
                      <input
                        type="number"
                        min="0"
                        value={articleForm.quantite_initiale}
                        onChange={(e) => setArticleForm((f) => ({ ...f, quantite_initiale: e.target.value }))}
                        className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                      />
                    </div>
                  ) : null}
                  <div className={editingArticleId ? 'col-span-2' : ''}>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldAlert')}</label>
                    <input
                      type="number"
                      min="0"
                      value={articleForm.seuil_alerte}
                      onChange={(e) => setArticleForm((f) => ({ ...f, seuil_alerte: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                {editingArticleId ? (
                  <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                    <input
                      type="checkbox"
                      checked={articleForm.is_active !== false}
                      onChange={(e) => setArticleForm((f) => ({ ...f, is_active: e.target.checked }))}
                      className="rounded border-slate-300 text-primary"
                    />
                    {t('common.active')}
                  </label>
                ) : null}
                <button
                  type="submit"
                  disabled={busy}
                  className="w-full mt-2 inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  {t('common.save')}
                </button>
              </form>
            ) : (
              <form onSubmit={handleCreateMouvement} className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.article')}</label>
                  <select
                    required
                    value={mvtForm.article}
                    onChange={(e) => setMvtForm((f) => ({ ...f, article: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                  >
                    <option value="">{t('stock.selectArticle')}</option>
                    {articles.map((a) => (
                      <option key={a.id} value={a.id}>{a.nom} ({a.quantite_actuelle})</option>
                    ))}
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.colType')}</label>
                    <select
                      value={mvtForm.type_mvt}
                      onChange={(e) => setMvtForm((f) => ({ ...f, type_mvt: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                    >
                      {mvtTypes.map((m) => (
                        <option key={m.value} value={m.value}>{m.label}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.quantity')}</label>
                    <input
                      required
                      type="number"
                      min="1"
                      value={mvtForm.quantite}
                      onChange={(e) => setMvtForm((f) => ({ ...f, quantite: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">{t('stock.fieldMotif')}</label>
                  <input
                    value={mvtForm.motif}
                    onChange={(e) => setMvtForm((f) => ({ ...f, motif: e.target.value }))}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                    placeholder={t('stock.motifPlaceholder')}
                  />
                </div>
                {!editingMvtId && mvtForm.type_mvt === 'sortie' ? (
                  <div className="space-y-2 border-t border-slate-100 pt-3">
                    <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                      <input
                        type="checkbox"
                        checked={mvtForm.link_finance}
                        onChange={(e) => setMvtForm((f) => ({
                          ...f,
                          link_finance: e.target.checked,
                          student_id: e.target.checked ? f.student_id : '',
                        }))}
                        className="rounded border-slate-300 text-primary"
                      />
                      {t('stock.linkFinance')}
                    </label>
                    {mvtForm.link_finance ? (
                      <>
                        <p className="text-xs text-slate-500">{t('stock.linkFinanceHint')}</p>
                        <div>
                          <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.student')}</label>
                          <input
                            value={mvtForm.student_q}
                            onChange={(e) => setMvtForm((f) => ({ ...f, student_q: e.target.value, student_id: '' }))}
                            className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                            placeholder={t('finances.searchStudentPlaceholder')}
                          />
                          {studentHits.length > 0 ? (
                            <ul className="mt-1 border border-slate-200 rounded-lg max-h-36 overflow-y-auto bg-white text-sm">
                              {studentHits.map((s) => (
                                <li key={s.id}>
                                  <button
                                    type="button"
                                    className={`w-full text-left px-3 py-1.5 hover:bg-slate-50 ${
                                      String(mvtForm.student_id) === String(s.id) ? 'bg-primary/10' : ''
                                    }`}
                                    onClick={() => setMvtForm((f) => ({
                                      ...f,
                                      student_id: String(s.id),
                                      student_q: `${s.prenom || ''} ${s.nom || ''}`.trim() || s.matricule,
                                    }))}
                                  >
                                    {s.prenom} {s.nom}
                                    <span className="text-xs text-slate-400 ml-1">{s.matricule}</span>
                                  </button>
                                </li>
                              ))}
                            </ul>
                          ) : null}
                        </div>
                        <div>
                          <label className="block text-xs font-medium text-slate-500 mb-1">{t('common.feeType')}</label>
                          <select
                            required={mvtForm.link_finance}
                            value={mvtForm.fee_type_id}
                            onChange={(e) => setMvtForm((f) => ({ ...f, fee_type_id: e.target.value }))}
                            className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"
                          >
                            <option value="">{t('finances.selectFeeType')}</option>
                            {feeTypes.map((ft) => (
                              <option key={ft.id} value={ft.id}>{ft.name}</option>
                            ))}
                          </select>
                        </div>
                      </>
                    ) : null}
                  </div>
                ) : null}
                <button
                  type="submit"
                  disabled={
                    busy
                    || articles.length === 0
                    || (mvtForm.link_finance && mvtForm.type_mvt === 'sortie' && (!mvtForm.student_id || !mvtForm.fee_type_id))
                  }
                  className="w-full mt-2 inline-flex justify-center items-center gap-2 rounded-xl bg-primary text-white py-2.5 text-sm font-medium disabled:opacity-60"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowLeftRight className="w-4 h-4" />}
                  {t('common.save')}
                </button>
              </form>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default StockDashboard;
