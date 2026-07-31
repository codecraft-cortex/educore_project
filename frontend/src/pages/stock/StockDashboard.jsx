import React, { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, Loader2, Package } from 'lucide-react';
import { fetchArticles, fetchMouvements } from '../../services/stockService';
import { formatDate, formatMoney } from '../../utils/format';

const StockDashboard = () => {
  const { t } = useTranslation();
  const [articles, setArticles] = useState([]);
  const [mouvements, setMouvements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const [a, m] = await Promise.all([
          fetchArticles({ page_size: 100, is_active: true }),
          fetchMouvements({ page_size: 20, ordering: '-date_mvt' }),
        ]);
        setArticles(a.results || []);
        setMouvements(m.results || []);
      } catch {
        setError(t('errors.loadStock'));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const lowStock = useMemo(
    () => articles.filter((a) => a.en_rupture || a.quantite_actuelle <= a.seuil_alerte),
    [articles]
  );

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('stock.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('stock.title')}</h1>
        <p className="text-sm text-gray-500 mt-1">{t('stock.lede')}</p>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
        {t('stock.readOnlyNote')}
      </div>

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
          <div className="p-4 border-b border-slate-200/70 font-bold text-gray-900 flex items-center gap-2">
            <Package className="w-4 h-4 text-slate-500" /> {t('stock.articles')}
          </div>
          <table className="min-w-full divide-y divide-slate-100 text-sm">
            <thead className="bg-slate-50/80">
              <tr>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.article')}</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.quantity')}</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-slate-500 uppercase tracking-wide">{t('common.price')}</th>
              </tr>
            </thead>
            <tbody className="bg-white/60 divide-y divide-slate-100">
              {articles.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3">
                    <span className="font-medium text-slate-900">{a.nom}</span>
                    <span className="block text-xs text-slate-400">{a.reference} · {a.categorie_display}</span>
                  </td>
                  <td className={`px-4 py-3 ${a.en_rupture ? 'text-red-600 font-semibold' : 'text-slate-700'}`}>
                    {a.quantite_actuelle}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{formatMoney(a.prix_vente || a.prix_achat)}</td>
                </tr>
              ))}
              {articles.length === 0 && (
                <tr><td colSpan={3} className="px-4 py-8 text-center text-slate-400">{t('stock.noArticles')}</td></tr>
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
                <span className="text-xs text-slate-400">{m.enregistre_par_nom || ''}</span>
              </li>
            ))}
            {mouvements.length === 0 && (
              <li className="px-4 py-8 text-center text-slate-400 text-sm">{t('stock.noMovements')}</li>
            )}
          </ul>
        </div>
      </div>
    </div>
  );
};

export default StockDashboard;
