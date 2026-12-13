import Select from '../../components/Select';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  AlertTriangle,
  ArrowDownLeft,
  ArrowLeftRight,
  ArrowUpRight,
  Box,
  CheckCircle2,
  DollarSign,
  Edit3,
  Layers,
  Loader2,
  Package,
  Plus,
  RefreshCw,
  Search,
  Tag,
  Trash2,
  Wallet,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import {
  createArticle,
  createMouvement,
  deleteMouvement,
  fetchArticles,
  fetchMouvements,
  updateArticle,
  updateMouvement,
} from '../../services/stockService';
import { fetchFeeTypes } from '../../services/financeService';
import { fetchStudents } from '../../services/studentService';
import { formatDate, formatMoney } from '../../utils/format';
import { InlineLoader } from '../../components/Loading';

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
  const [search, setSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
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
        fetchMouvements({ page_size: 30, ordering: '-date_mvt' }),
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

  const totalStockValue = useMemo(() => {
    return articles.reduce((acc, a) => {
      const p = Number(a.prix_vente || a.prix_achat || 0);
      return acc + (p * Number(a.quantite_actuelle || 0));
    }, 0);
  }, [articles]);

  const filteredArticles = useMemo(() => {
    let list = articles;
    if (selectedCategory !== 'all') {
      list = list.filter((a) => a.categorie === selectedCategory);
    }
    if (search.trim()) {
      const q = search.trim().toLowerCase();
      list = list.filter((a) => `${a.nom} ${a.reference}`.toLowerCase().includes(q));
    }
    return list;
  }, [articles, selectedCategory, search]);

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

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <InlineLoader label={t('stock.loading')} />
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* ── En-tête Pro SaaS ─────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-50 border border-blue-200/60 text-[11px] font-semibold text-blue-700 tracking-wide uppercase mb-1">
            <Package className="w-3 h-3" />
            {t('stock.badge', { defaultValue: 'Inventaire & Fournitures Scolaires' })}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('stock.title')}
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">{t('stock.lede')}</p>
        </div>

        {canWrite ? (
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setModal('mouvement')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 bg-white text-xs sm:text-sm font-semibold text-slate-700 hover:bg-slate-50 shadow-2xs transition-all"
            >
              <ArrowLeftRight className="w-4 h-4 text-primary" />
              {t('stock.newMovement')}
            </button>
            <button
              type="button"
              onClick={openCreateArticle}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-primary text-white text-xs sm:text-sm font-semibold hover:bg-primary-hover shadow-sm shadow-primary/20 transition-all"
            >
              <Plus className="w-4 h-4" />
              {t('stock.newArticle')}
            </button>
          </div>
        ) : (
          <p className="text-xs text-slate-400 sm:text-right">{t('stock.readOnlyNote')}</p>
        )}
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      )}

      {/* ── 4 Cartes Métriques Stocks ───────────────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-blue-100 bg-white p-4 shadow-2xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{t('stock.items')}</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
              <Box className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold text-slate-900">{articles.length}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('stock.itemsSub', { defaultValue: 'Références en catalogue' })}</p>
        </div>

        <div className="rounded-2xl border border-emerald-100 bg-white p-4 shadow-2xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{t('stock.stockValue', { defaultValue: 'Valeur Stock' })}</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <Wallet className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold text-emerald-700">{formatMoney(totalStockValue)}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('stock.stockValueSub', { defaultValue: 'Valorisation estimée' })}</p>
        </div>

        <div className={`rounded-2xl border p-4 shadow-2xs ${
          lowStock.length > 0 ? 'border-amber-200 bg-amber-50/40' : 'border-slate-200/90 bg-white'
        }`}>
          <div className="flex items-center justify-between mb-2">
            <span className={`text-[11px] font-semibold uppercase tracking-wider ${
              lowStock.length > 0 ? 'text-amber-800' : 'text-slate-400'
            }`}>{t('stock.alertsLow', { defaultValue: 'Alertes Rupture' })}</span>
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
              lowStock.length > 0 ? 'bg-amber-100 text-amber-700' : 'bg-slate-100 text-slate-400'
            }`}>
              <AlertTriangle className="w-4 h-4" />
            </div>
          </div>
          <p className={`text-2xl font-extrabold ${lowStock.length > 0 ? 'text-amber-800' : 'text-slate-900'}`}>
            {lowStock.length}
          </p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('stock.alertsLowSub', { defaultValue: "Sous le seuil d'alerte" })}</p>
        </div>

        <div className="rounded-2xl border border-indigo-100 bg-white p-4 shadow-2xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{t('stock.movements')}</span>
            <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <ArrowLeftRight className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold text-indigo-700">{mouvements.length}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">{t('stock.movementsSub', { defaultValue: 'Dernières opérations' })}</p>
        </div>
      </div>

      {/* ── Bannière Alertes Stock Faible ────────────────────────────── */}
      {lowStock.length > 0 && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-4">
          <div className="flex items-center gap-2 font-bold text-xs text-amber-900 mb-2">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            {t('stock.lowStockAlert', { count: lowStock.length })}
          </div>
          <div className="flex flex-wrap gap-2">
            {lowStock.slice(0, 8).map((a) => (
              <span
                key={a.id}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl bg-white border border-amber-200 text-xs font-semibold text-amber-900 shadow-2xs"
              >
                <span>{a.nom}</span>
                <span className={`font-mono px-1.5 py-0.2 rounded text-[10px] ${
                  a.en_rupture ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'
                }`}>
                  {a.quantite_actuelle} restant(s)
                </span>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* ── Table des articles & Historique des flux ─────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Colonne Articles (large) */}
        <div className="lg:col-span-7 bg-white border border-slate-200/90 rounded-2xl shadow-sm overflow-hidden">
          <div className="p-4 border-b border-slate-100 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <Package size={16} className="text-primary" />
                {t('stock.articles')}
              </h2>
              {canWrite && (
                <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-500 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={showInactive}
                    onChange={(e) => setShowInactive(e.target.checked)}
                    className="rounded border-slate-300 text-primary"
                  />
                  {t('stock.showInactive')}
                </label>
              )}
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-2.5 text-slate-400" size={14} />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Rechercher par nom ou référence..."
                  className="w-full pl-8 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-primary/20"
                />
              </div>
              <Select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-semibold text-slate-700"
              >
                <option value="all">Toutes les catégories</option>
                {categories.map((c) => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </Select>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100 text-xs">
              <thead className="bg-slate-50">
                <tr className="text-left font-bold text-slate-400 uppercase tracking-wider">
                  <th className="px-4 py-3">{t('common.article')}</th>
                  <th className="px-4 py-3 text-center">{t('common.quantity')}</th>
                  <th className="px-4 py-3 text-right">{t('common.price')}</th>
                  {canWrite && <th className="px-4 py-3 text-right">{t('common.actions')}</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredArticles.map((a) => {
                  const isRupture = a.en_rupture || a.quantite_actuelle <= 0;
                  const isWarning = !isRupture && a.quantite_actuelle <= a.seuil_alerte;
                  return (
                    <tr key={a.id} className="hover:bg-slate-50/80 transition-colors">
                      <td className="px-4 py-3">
                        <p className="font-bold text-slate-900">{a.nom}</p>
                        <span className="text-[11px] text-slate-400 block mt-0.5">
                          {a.reference || 'Sans réf.'} · {a.categorie_display || a.categorie}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className={`inline-block px-2.5 py-0.5 rounded-full font-bold text-[11px] ${
                          isRupture
                            ? 'bg-rose-100 text-rose-800 border border-rose-200'
                            : isWarning
                            ? 'bg-amber-100 text-amber-800 border border-amber-200'
                            : 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                        }`}>
                          {a.quantite_actuelle}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right font-semibold text-slate-700">
                        {formatMoney(a.prix_vente || a.prix_achat)}
                      </td>
                      {canWrite && (
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            onClick={() => openEditArticle(a)}
                            className="p-1 rounded-lg text-primary hover:bg-primary/10 transition-colors mr-1"
                            title={t('common.edit')}
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                          {a.is_active !== false && (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => handleDeactivateArticle(a)}
                              className="p-1 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors disabled:opacity-50"
                              title={t('stock.deactivate')}
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          )}
                        </td>
                      )}
                    </tr>
                  );
                })}
                {filteredArticles.length === 0 && (
                  <tr>
                    <td colSpan={canWrite ? 4 : 3} className="px-4 py-12 text-center text-slate-400 text-xs">
                      {t('stock.noArticles')}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Colonne Mouvements Récents */}
        <div className="lg:col-span-5 bg-white border border-slate-200/90 rounded-2xl shadow-sm overflow-hidden">
          <div className="p-4 border-b border-slate-100 flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <ArrowLeftRight size={16} className="text-blue-600" />
              {t('stock.recentMovements')}
            </h2>
            <span className="text-[11px] text-slate-400 font-medium">
              {mouvements.length} opération(s)
            </span>
          </div>

          <div className="divide-y divide-slate-100 max-h-[500px] overflow-y-auto custom-scrollbar">
            {mouvements.map((m) => {
              const isIn = m.type_mvt === 'entree';
              const isOut = m.type_mvt === 'sortie';
              return (
                <div
                  key={m.id}
                  className="p-3.5 flex items-center justify-between gap-3 hover:bg-slate-50 transition-colors text-xs"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 ${
                      isIn ? 'bg-emerald-50 text-emerald-600' : isOut ? 'bg-rose-50 text-rose-600' : 'bg-blue-50 text-blue-600'
                    }`}>
                      {isIn ? <ArrowDownLeft size={14} /> : isOut ? <ArrowUpRight size={14} /> : <RefreshCw size={14} />}
                    </div>
                    <div className="truncate">
                      <p className="font-bold text-slate-900 truncate">{m.article_nom}</p>
                      <p className="text-[10px] text-slate-400 mt-0.5">
                        {m.motif || m.type_mvt_display} · {formatDate(m.date_mvt)}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <span className={`font-extrabold ${isIn ? 'text-emerald-700' : isOut ? 'text-rose-700' : 'text-blue-700'}`}>
                      {isIn ? '+' : isOut ? '-' : ''}{m.quantite}
                    </span>
                    {canWrite && (
                      <button
                        type="button"
                        onClick={() => handleDeleteMouvement(m.id)}
                        className="p-1 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                        title={t('common.delete')}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              );
            })}

            {mouvements.length === 0 && (
              <div className="p-12 text-center text-slate-400 text-xs">
                {t('stock.noMovements')}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ── Modals Article & Mouvement ───────────────────────────────── */}
      {modal && (
        <div className="fixed inset-0 z-[10040] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs" onClick={closeModal}>
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-6" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100">
              <h2 className="text-base font-bold text-slate-900">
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
              <form onSubmit={handleCreateArticle} className="space-y-3.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldName')}</label>
                  <input
                    required
                    value={articleForm.nom}
                    onChange={(e) => setArticleForm((f) => ({ ...f, nom: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    placeholder="Ex: Polo Bleu Marine Manches Courtes"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldRef')}</label>
                    <input
                      value={articleForm.reference}
                      onChange={(e) => setArticleForm((f) => ({ ...f, reference: e.target.value }))}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                      placeholder="UNI-001"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldCategory')}</label>
                    <Select
                      value={articleForm.categorie}
                      onChange={(e) => setArticleForm((f) => ({ ...f, categorie: e.target.value }))}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    >
                      {categories.map((c) => (
                        <option key={c.value} value={c.value}>{c.label}</option>
                      ))}
                    </Select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldBuyPrice')}</label>
                    <input
                      type="number"
                      min="0"
                      value={articleForm.prix_achat}
                      onChange={(e) => setArticleForm((f) => ({ ...f, prix_achat: e.target.value }))}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldSellPrice')}</label>
                    <input
                      type="number"
                      min="0"
                      value={articleForm.prix_vente}
                      onChange={(e) => setArticleForm((f) => ({ ...f, prix_vente: e.target.value }))}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  {!editingArticleId && (
                    <div>
                      <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldInitialQty')}</label>
                      <input
                        type="number"
                        min="0"
                        value={articleForm.quantite_initiale}
                        onChange={(e) => setArticleForm((f) => ({ ...f, quantite_initiale: e.target.value }))}
                        className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                      />
                    </div>
                  )}
                  <div className={editingArticleId ? 'col-span-2' : ''}>
                    <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldAlert')}</label>
                    <input
                      type="number"
                      min="0"
                      value={articleForm.seuil_alerte}
                      onChange={(e) => setArticleForm((f) => ({ ...f, seuil_alerte: e.target.value }))}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                  <button type="button" onClick={closeModal} className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50">
                    {t('common.cancel')}
                  </button>
                  <button type="submit" disabled={busy} className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm disabled:opacity-50">
                    {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : t('common.save')}
                  </button>
                </div>
              </form>
            ) : (
              <form onSubmit={handleCreateMouvement} className="space-y-3.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.article')}</label>
                  <Select
                    required
                    value={mvtForm.article}
                    onChange={(e) => setMvtForm((f) => ({ ...f, article: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                  >
                    <option value="">{t('stock.selectArticle')}</option>
                    {articles.map((a) => (
                      <option key={a.id} value={a.id}>{a.nom} (Stock actuel : {a.quantite_actuelle})</option>
                    ))}
                  </Select>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.colType')}</label>
                    <Select
                      value={mvtForm.type_mvt}
                      onChange={(e) => setMvtForm((f) => ({ ...f, type_mvt: e.target.value }))}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    >
                      {mvtTypes.map((m) => (
                        <option key={m.value} value={m.value}>{m.label}</option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('common.quantity')}</label>
                    <input
                      required
                      type="number"
                      min="1"
                      value={mvtForm.quantite}
                      onChange={(e) => setMvtForm((f) => ({ ...f, quantite: e.target.value }))}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{t('stock.fieldMotif')}</label>
                  <input
                    value={mvtForm.motif}
                    onChange={(e) => setMvtForm((f) => ({ ...f, motif: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
                    placeholder="Ex: Réapprovisionnement fournisseur..."
                  />
                </div>

                {!editingMvtId && mvtForm.type_mvt === 'sortie' && (
                  <div className="space-y-2.5 border-t border-slate-100 pt-3">
                    <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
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

                    {mvtForm.link_finance && (
                      <div className="space-y-2 bg-slate-50 p-3 rounded-xl border border-slate-200">
                        <div>
                          <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('common.student')}</label>
                          <input
                            value={mvtForm.student_q}
                            onChange={(e) => setMvtForm((f) => ({ ...f, student_q: e.target.value, student_id: '' }))}
                            className="w-full rounded-lg border border-slate-200 px-3 py-1.5 text-xs bg-white"
                            placeholder={t('finances.searchStudentPlaceholder')}
                          />
                          {studentHits.length > 0 && (
                            <ul className="mt-1 border border-slate-200 rounded-lg max-h-32 overflow-y-auto bg-white text-xs divide-y divide-slate-100">
                              {studentHits.map((s) => (
                                <li key={s.id}>
                                  <button
                                    type="button"
                                    className={`w-full text-left px-2.5 py-1.5 hover:bg-slate-50 ${
                                      String(mvtForm.student_id) === String(s.id) ? 'bg-primary/10 font-bold' : ''
                                    }`}
                                    onClick={() => setMvtForm((f) => ({
                                      ...f,
                                      student_id: String(s.id),
                                      student_q: `${s.prenom || ''} ${s.nom || ''}`.trim() || s.matricule,
                                    }))}
                                  >
                                    {s.prenom} {s.nom} <span className="text-slate-400">({s.matricule})</span>
                                  </button>
                                </li>
                              ))}
                            </ul>
                          )}
                        </div>

                        <div>
                          <label className="block text-[11px] font-semibold text-slate-500 mb-1">{t('common.feeType')}</label>
                          <Select
                            required={mvtForm.link_finance}
                            value={mvtForm.fee_type_id}
                            onChange={(e) => setMvtForm((f) => ({ ...f, fee_type_id: e.target.value }))}
                            className="w-full rounded-lg border border-slate-200 px-3 py-1.5 text-xs bg-white"
                          >
                            <option value="">{t('finances.selectFeeType')}</option>
                            {feeTypes.map((ft) => (
                              <option key={ft.id} value={ft.id}>{ft.name}</option>
                            ))}
                          </Select>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                  <button type="button" onClick={closeModal} className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50">
                    {t('common.cancel')}
                  </button>
                  <button
                    type="submit"
                    disabled={
                      busy
                      || articles.length === 0
                      || (mvtForm.link_finance && mvtForm.type_mvt === 'sortie' && (!mvtForm.student_id || !mvtForm.fee_type_id))
                    }
                    className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm disabled:opacity-50"
                  >
                    {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : t('common.save')}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default StockDashboard;
