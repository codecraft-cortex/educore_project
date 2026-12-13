import Select from '../../components/Select';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Loader2, Pencil, Plus, Trash2 } from 'lucide-react';
import {
  createFeeType,
  deactivateFeeType,
  fetchFeeTypes,
  fetchRecurringFeesChecklist,
  updateFeeType,
} from '../../services/financeService';
import { fetchClassesList } from '../../services/classesService';
import { formatMoney } from '../../utils/format';

const EMPTY_FORM = {
  name: '',
  amount: '',
  description: '',
  is_active: true,
  is_recurring: false,
  category: 'standard',
};

const EMPTY_TRANCHE = () => ({
  key: `${Date.now()}-${Math.random()}`,
  id: null,
  name: '',
  amount: '',
  due_month: '',
  due_year: '',
  /** Grille propre à la tranche (override direct) : id → montant (string) */
  niveau_amounts: {},
  serie_amounts: {},
  class_amounts: {},
});

/** [{niveau_id, amount}] → Record<id, string> pour l'état local */
const mapAmountRows = (rows, idKey) => {
  const map = {};
  if (Array.isArray(rows)) {
    rows.forEach((row) => {
      if (row?.[idKey] != null) map[String(row[idKey])] = String(row.amount ?? '');
    });
  }
  return map;
};

const MONTH_OPTIONS = [
  { value: 1, key: 'jan' },
  { value: 2, key: 'feb' },
  { value: 3, key: 'mar' },
  { value: 4, key: 'apr' },
  { value: 5, key: 'may' },
  { value: 6, key: 'jun' },
  { value: 7, key: 'jul' },
  { value: 8, key: 'aug' },
  { value: 9, key: 'sep' },
  { value: 10, key: 'oct' },
  { value: 11, key: 'nov' },
  { value: 12, key: 'dec' },
];

/** Form 4/5 / L6 / U6 Arts–Science streams → montant par classe ; sinon par niveau. */
const STREAM_VARIANT_CODES = new Set(['ARTS', 'SCIENCE', 'LSA', 'LSS', 'USA', 'USS']);

function isStreamClass(cl) {
  const variant = String(cl?.variant_code || '').trim().toUpperCase();
  if (STREAM_VARIANT_CODES.has(variant)) return true;
  const serie = String(cl?.serie_nom || '').trim().toUpperCase();
  if (STREAM_VARIANT_CODES.has(serie)) return true;
  const nom = String(cl?.nom || '').trim().toUpperCase();
  if (STREAM_VARIANT_CODES.has(nom)) return true;
  const tokens = new Set(nom.replace(/-/g, ' ').split(/\s+/).filter(Boolean));
  for (const code of STREAM_VARIANT_CODES) {
    if (tokens.has(code)) return true;
  }
  return false;
}

const formatFeeTypeName = (name, isEn) => {
  if (!name || !isEn) return name;
  if (/frais d['’]inscription/i.test(name)) return 'Registration Fees';
  if (/pension scolaire/i.test(name)) return 'Tuition / School Fees';
  return name;
};

const formatFeeTypeDesc = (desc, isEn) => {
  if (!desc || !isEn) return desc;
  if (/frais obligatoires à l['’]inscription/i.test(desc)) return 'Mandatory registration fee';
  if (/pension annuelle payable par tranche/i.test(desc)) return 'Annual tuition payable in installments';
  return desc;
};

const now = new Date();

const FeeTypesSettings = () => {
  const { t, i18n } = useTranslation();
  const isEn = i18n.language?.startsWith('en');
  const [feeTypes, setFeeTypes] = useState([]);
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [tranches, setTranches] = useState([]);
  /** @type {Record<string, string>} classeId → montant (streams Arts/Science) */
  const [classAmounts, setClassAmounts] = useState({});
  /** @type {Record<string, string>} niveauId → montant (niveaux ABC / groupes) */
  const [niveauAmounts, setNiveauAmounts] = useState({});
  /** @type {Record<string, string>} serieId → montant (séries : ALL/ESP, A/C/D, F1–F8…) */
  const [serieAmounts, setSerieAmounts] = useState({});
  const [checkYear, setCheckYear] = useState(now.getFullYear());
  const [checkMonth, setCheckMonth] = useState(now.getMonth() + 1);
  const [checklist, setChecklist] = useState(null);
  const [checkBusy, setCheckBusy] = useState(false);

  const loadFeeTypes = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [feesData, classesData] = await Promise.all([
        fetchFeeTypes({ active: undefined }),
        fetchClassesList({ active: true }).catch(() => []),
      ]);
      setFeeTypes(Array.isArray(feesData) ? feesData : feesData.results || []);
      const classList = Array.isArray(classesData)
        ? classesData
        : classesData.results || [];
      setClasses(classList);
    } catch {
      setError(t('errors.loadFailed'));
      setFeeTypes([]);
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadFeeTypes();
  }, [loadFeeTypes]);

  const streamClasses = useMemo(() => {
    return [...classes]
      .filter(isStreamClass)
      .sort((a, b) => {
        const na = a.niveau_nom || '';
        const nb = b.niveau_nom || '';
        if (na !== nb) return na.localeCompare(nb, 'fr');
        return (a.nom || '').localeCompare(b.nom || '', 'fr');
      });
  }, [classes]);

  /**
   * Lignes « par niveau » : UNIQUEMENT les niveaux qui n'ont AUCUNE série
   * (6ème, 5ème, Form 1–3 A/B/C, F1/F2/F3 groupés…). Les niveaux à séries
   * (4ème ALL/ESP/…, 2nde A/C/D, technique, streams) se tarifent par série.
   */
  const niveauRows = useMemo(() => {
    const niveauxSansSerie = new Map(); // niveauId → {id, nom}
    const niveauxAvecSerie = new Set();
    for (const cl of classes) {
      const nid = cl.niveau;
      if (nid == null) continue;
      if (cl.serie != null || cl.serie_id != null) {
        niveauxAvecSerie.add(String(nid));
        continue;
      }
      const key = String(nid);
      if (!niveauxSansSerie.has(key)) {
        niveauxSansSerie.set(key, { id: nid, nom: cl.niveau_nom || `#${nid}` });
      }
    }
    for (const nid of niveauxAvecSerie) niveauxSansSerie.delete(nid);
    return [...niveauxSansSerie.values()].sort((a, b) =>
      (a.nom || '').localeCompare(b.nom || '', 'fr'),
    );
  }, [classes]);

  /** Séries (streams Arts/Science INCLUS) : toutes les classes à série. */
  const serieRows = useMemo(() => {
    const map = new Map();
    for (const cl of classes) {
      const sid = cl.serie ?? cl.serie_id;
      if (sid == null) continue;
      const key = String(sid);
      if (!map.has(key)) {
        map.set(key, {
          id: sid,
          nom: cl.serie_nom || `#${sid}`,
          niveau_id: cl.niveau,
          niveau_nom: cl.niveau_nom || '',
        });
      }
    }
    return [...map.values()].sort((a, b) => {
      const na = a.niveau_nom || '';
      const nb = b.niveau_nom || '';
      if (na !== nb) return na.localeCompare(nb, 'fr');
      return (a.nom || '').localeCompare(b.nom || '', 'fr');
    });
  }, [classes]);

  /**
   * Classes streams legacy SANS série (ni montant par classe héritable) :
   * fallback — elles ne se résolvent que par override de classe.
   */
  const orphanStreamClasses = useMemo(() => {
    return streamClasses
      .filter((cl) => (cl.serie ?? cl.serie_id) == null)
      .sort((a, b) => (a.nom || '').localeCompare(b.nom || '', 'fr'));
  }, [streamClasses]);

  /** Tranches réellement définies = celles qui ont un libellé (le montant
   * de référence est optionnel : sans lui → répartition égale). */
  const namedTranches = useMemo(
    () => tranches.filter((tr) => tr.name.trim()),
    [tranches],
  );

  /**
   * Totaux de ligne auto-dérivés : si le montant racine d'une ligne (niveau /
   * série / classe) est vide mais que TOUTES ses cellules de tranche sont
   * remplies, le total = somme des cellules — l'école saisit directement les
   * tranches de chaque classe, le total se déduit tout seul.
   */
  const finalAmountMaps = useMemo(() => {
    const derive = (map, rows, kind) => {
      const out = { ...map };
      for (const row of rows) {
        const cur = map[String(row.id)];
        if (cur != null && cur !== '' && Number(cur) > 0) continue;
        if (namedTranches.length === 0) continue;
        const cells = namedTranches.map((tr) => (tr[kind] || {})[String(row.id)]);
        const allFilled = cells.every(
          (v) => v !== '' && v != null && !Number.isNaN(Number(v)),
        );
        if (allFilled) {
          out[String(row.id)] = String(cells.reduce((acc, v) => acc + Number(v), 0));
        }
      }
      return out;
    };
    return {
      serieAmountsFinal: derive(serieAmounts, serieRows, 'serie_amounts'),
      niveauAmountsFinal: derive(niveauAmounts, niveauRows, 'niveau_amounts'),
      classAmountsFinal: derive(classAmounts, orphanStreamClasses, 'class_amounts'),
    };
  }, [
    serieAmounts, serieRows, niveauAmounts, niveauRows,
    classAmounts, orphanStreamClasses, namedTranches,
  ]);

  /**
   * Aperçu du montant réellement dû par ligne de la grille + répartition
   * des tranches. Réplique le calcul backend :
   * chaque tranche j = override_tranche_j_ligne SI défini, sinon
   *   - prorata selon la référence de la tranche (si définie),
   *   - sinon répartition ÉGALE du montant de la ligne.
   */
  const gridPreview = useMemo(() => {
    const rows = [];
    for (const sr of serieRows) {
      const amount = finalAmountMaps.serieAmountsFinal[String(sr.id)];
      if (amount != null && amount !== '' && Number(amount) > 0) {
        rows.push({
          key: `serie-${sr.id}`,
          kind: 'serie_amounts',
          targetId: String(sr.id),
          label: [sr.niveau_nom, sr.nom].filter(Boolean).join(' — '),
          amount: Number(amount),
        });
      }
    }
    for (const nv of niveauRows) {
      const amount = finalAmountMaps.niveauAmountsFinal[String(nv.id)];
      if (amount != null && amount !== '' && Number(amount) > 0) {
        rows.push({
          key: `niveau-${nv.id}`,
          kind: 'niveau_amounts',
          targetId: String(nv.id),
          label: nv.nom,
          amount: Number(amount),
        });
      }
    }
    for (const cl of orphanStreamClasses) {
      const amount = finalAmountMaps.classAmountsFinal[String(cl.id)];
      if (amount != null && amount !== '' && Number(amount) > 0) {
        rows.push({
          key: `classe-${cl.id}`,
          kind: 'class_amounts',
          targetId: String(cl.id),
          label: cl.nom || `#${cl.id}`,
          amount: Number(amount),
        });
      }
    }
    const scale = namedTranches.reduce((acc, tr) => acc + (Number(tr.amount) || 0), 0);
    return {
      rows,
      tranches: namedTranches,
      scale,
      exact: rows.length > 0 && namedTranches.length > 0,
    };
  }, [serieRows, niveauRows, orphanStreamClasses, finalAmountMaps, namedTranches]);

  /** Montant affiché pour une cellule tranche×ligne : override, prorata ou part égale. */
  const trancheCell = (tr, row) => {
    const override = tr[row.kind]?.[row.targetId];
    if (override !== '' && override != null && !Number.isNaN(Number(override))) {
      return { value: Number(override), isOverride: true };
    }
    const ref = Number(tr.amount) || 0;
    if (ref > 0 && gridPreview.scale > 0) {
      return { value: (ref * row.amount) / gridPreview.scale, isOverride: false };
    }
    // Tranche sans montant de référence → répartition égale automatique
    return { value: row.amount / Math.max(gridPreview.tranches.length, 1), isOverride: false };
  };

  const setTrancheCell = (trKey, row, raw) => {
    setTranches((list) => list.map((tr) => (
      tr.key === trKey
        ? { ...tr, [row.kind]: { ...(tr[row.kind] || {}), [row.targetId]: raw } }
        : tr
    )));
  };

  const pensions = useMemo(
    () => feeTypes.filter((f) => f.category === 'pension'),
    [feeTypes],
  );
  const otherFees = useMemo(
    () => feeTypes.filter((f) => f.category !== 'pension'),
    [feeTypes],
  );

  const trancheSum = useMemo(
    () => namedTranches.reduce((acc, tr) => acc + (Number(tr.amount) || 0), 0),
    [namedTranches],
  );

  const openCreate = (category = 'standard') => {
    setEditingId(null);
    setForm({ ...EMPTY_FORM, category });
    setTranches(category === 'pension' ? [EMPTY_TRANCHE(), EMPTY_TRANCHE(), EMPTY_TRANCHE()] : []);
    setClassAmounts({});
    setNiveauAmounts({});
    setSerieAmounts({});
    setShowForm(true);
    setError('');
  };

  const openEdit = (ft) => {
    setEditingId(ft.id);
    setForm({
      name: ft.name || '',
      amount: String(ft.amount ?? ''),
      description: ft.description || '',
      is_active: ft.is_active !== false,
      is_recurring: Boolean(ft.is_recurring),
      category: ft.category || 'standard',
    });
    if (ft.category === 'pension') {
      const list = Array.isArray(ft.installments) ? ft.installments : [];
      setTranches(
        list.length
          ? list.map((tr) => ({
            key: `id-${tr.id}`,
            id: tr.id,
            name: tr.name || '',
            amount: Number(tr.amount) > 0 ? String(tr.amount) : '',
            is_active: tr.is_active !== false,
            due_month: tr.due_month != null ? String(tr.due_month) : '',
            due_year: tr.due_year != null ? String(tr.due_year) : '',
            niveau_amounts: mapAmountRows(tr.niveau_amounts, 'niveau_id'),
            serie_amounts: mapAmountRows(tr.serie_amounts, 'serie_id'),
            class_amounts: mapAmountRows(tr.class_amounts, 'classe_id'),
          }))
          : [],
      );
    } else {
      setTranches([]);
    }
    const ca = {};
    if (Array.isArray(ft.class_amounts)) {
      ft.class_amounts.forEach((row) => {
        if (row.classe_id != null) ca[String(row.classe_id)] = String(row.amount ?? '');
      });
    }
    setClassAmounts(ca);
    const na = {};
    if (Array.isArray(ft.niveau_amounts)) {
      ft.niveau_amounts.forEach((row) => {
        if (row.niveau_id != null) na[String(row.niveau_id)] = String(row.amount ?? '');
      });
    }
    setNiveauAmounts(na);
    const sa = {};
    if (Array.isArray(ft.serie_amounts)) {
      ft.serie_amounts.forEach((row) => {
        if (row.serie_id != null) sa[String(row.serie_id)] = String(row.amount ?? '');
      });
    }
    setSerieAmounts(sa);
    setShowForm(true);
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    const isPension = form.category === 'pension';
    // Pension : AUCUN montant par défaut — la grille est définie par
    // niveau / série / classe ci-dessous. Les tranches servent de
    // répartition envoyée au prorata du montant réel de chaque classe.
    const payload = {
      name: form.name.trim(),
      amount: isPension ? 0 : Number(form.amount),
      description: form.description.trim(),
      is_active: form.is_active,
      is_recurring: isPension ? false : form.is_recurring,
      category: form.category,
    };
    if (isPension) {
      /** [{id, amount|null}] — amount null → ligne de grille supprimée côté API */
      const gridPayload = (map, idKey) => Object.entries(map)
        .filter(([, amount]) => amount !== '' && amount != null)
        .map(([id, amount]) => ({
          [idKey]: Number(id),
          amount: Number.isNaN(Number(amount)) ? null : Number(amount),
        }));
      // Tranches = libellés + échéances ; le montant de référence est
      // OPTIONNEL (poids du prorata). Les montants réels de chaque classe
      // sont saisis directement dans la grille de répartition ci-dessous.
      payload.installments = tranches
        .filter((tr) => tr.name.trim())
        .map((tr, idx) => {
          const dueMonth = tr.due_month !== '' && tr.due_month != null ? Number(tr.due_month) : null;
          const dueYear = tr.due_year !== '' && tr.due_year != null ? Number(tr.due_year) : null;
          const inst = {
            ...(tr.id ? { id: tr.id } : {}),
            name: tr.name.trim(),
            amount: Number(tr.amount) || 0,
            sort_order: idx + 1,
            is_active: tr.is_active !== false,
            due_month: dueMonth,
            due_year: dueYear,
          };
          // Grille propre de la tranche : envoyée dès qu'une cellule est
          // touchée (fonctionne aussi à la création — match par libellé).
          const hasGrid = ['niveau_amounts', 'serie_amounts', 'class_amounts']
            .some((k) => Object.values(tr[k] || {}).some((v) => v !== '' && v != null));
          if (hasGrid) {
            inst.niveau_amounts = gridPayload(tr.niveau_amounts, 'niveau_id');
            inst.serie_amounts = gridPayload(tr.serie_amounts, 'serie_id');
            inst.class_amounts = gridPayload(tr.class_amounts, 'classe_id');
          }
          return inst;
        });
      payload.class_amounts = Object.entries(finalAmountMaps.classAmountsFinal)
        .filter(([, amount]) => amount !== '' && amount != null && !Number.isNaN(Number(amount)))
        .map(([classeId, amount]) => ({
          classe_id: Number(classeId),
          amount: Number(amount),
        }));
      payload.niveau_amounts = Object.entries(finalAmountMaps.niveauAmountsFinal)
        .filter(([, amount]) => amount !== '' && amount != null && !Number.isNaN(Number(amount)))
        .map(([niveauId, amount]) => ({
          niveau_id: Number(niveauId),
          amount: Number(amount),
        }));
      payload.serie_amounts = Object.entries(finalAmountMaps.serieAmountsFinal)
        .filter(([, amount]) => amount !== '' && amount != null && !Number.isNaN(Number(amount)))
        .map(([serieId, amount]) => ({
          serie_id: Number(serieId),
          amount: Number(amount),
        }));
    }
    try {
      if (editingId) {
        await updateFeeType(editingId, payload);
      } else {
        await createFeeType(payload);
      }
      setShowForm(false);
      setEditingId(null);
      setClassAmounts({});
      setNiveauAmounts({});
      setSerieAmounts({});
      await loadFeeTypes();
    } catch (err) {
      const data = err?.response?.data;
      const msg =
        data?.installments?.[0]
        || data?.class_amounts?.[0]
        || data?.niveau_amounts?.[0]
        || data?.serie_amounts?.[0]
        || data?.name?.[0]
        || data?.amount?.[0]
        || data?.error
        || t('errors.saveFailed');
      setError(typeof msg === 'string' ? msg : t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleDeactivate = async (ft) => {
    if (!window.confirm(t('finances.deactivateFeeTypeConfirm', { name: ft.name }))) return;
    setBusy(true);
    try {
      await deactivateFeeType(ft.id);
      await loadFeeTypes();
    } catch {
      setError(t('errors.saveFailed'));
    } finally {
      setBusy(false);
    }
  };

  const handleLoadChecklist = async () => {
    setCheckBusy(true);
    setError('');
    try {
      const data = await fetchRecurringFeesChecklist({ year: checkYear, month: checkMonth });
      setChecklist(data);
    } catch (err) {
      setChecklist(null);
      setError(err?.response?.data?.error || t('errors.loadFailed'));
    } finally {
      setCheckBusy(false);
    }
  };

  const renderFeeRow = (ft) => (
    <div
      key={ft.id}
      className={`border rounded-xl p-4 ${ft.is_active === false ? 'opacity-60 border-gray-100' : 'border-gray-200'}`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="font-semibold text-gray-900">{formatFeeTypeName(ft.name, isEn)}</h4>
            {ft.category === 'pension' ? (
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-100">
                {t('finances.categoryPension')}
              </span>
            ) : null}
            {ft.category === 'inscription' ? (
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-100">
                {t('finances.categoryInscription')}
              </span>
            ) : null}
            {ft.is_recurring ? (
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-100">
                {t('finances.feeRecurringShort')}
              </span>
            ) : null}
            {ft.is_active === false ? (
              <span className="text-xs text-slate-500">{t('common.inactive')}</span>
            ) : null}
          </div>
          <p className="text-sm text-gray-600 mt-1">
            {ft.category === 'pension' ? (
              <span className="text-slate-400">{t('finances.pensionByClassShort')}</span>
            ) : (
              formatMoney(ft.amount)
            )}
            {ft.category === 'pension' && Array.isArray(ft.installments) && ft.installments.filter((i) => i.is_active !== false).length > 0
              ? ` · ${t('finances.tranchesCount', { count: ft.installments.filter((i) => i.is_active !== false).length })}`
              : null}
            {ft.category === 'pension' && Array.isArray(ft.niveau_amounts) && ft.niveau_amounts.length > 0
              ? ` · ${t('finances.niveauAmountsCount', { count: ft.niveau_amounts.length })}`
              : null}
            {ft.category === 'pension' && Array.isArray(ft.serie_amounts) && ft.serie_amounts.length > 0
              ? ` · ${t('finances.serieAmountsCount', { count: ft.serie_amounts.length })}`
              : null}
            {ft.category === 'pension' && Array.isArray(ft.class_amounts) && ft.class_amounts.length > 0
              ? ` · ${t('finances.classAmountsCount', { count: ft.class_amounts.length })}`
              : null}
          </p>
          {ft.description ? (
            <p className="text-xs text-slate-500 mt-1">{formatFeeTypeDesc(ft.description, isEn)}</p>
          ) : null}
          {ft.category === 'pension' && Array.isArray(ft.niveau_amounts) && ft.niveau_amounts.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {ft.niveau_amounts.map((row) => (
                <li key={row.niveau_id} className="flex justify-between gap-4 max-w-md">
                  <span>{row.niveau_nom || `#${row.niveau_id}`}</span>
                  <span className="font-medium tabular-nums">{formatMoney(row.amount)}</span>
                </li>
              ))}
            </ul>
          ) : null}
          {ft.category === 'pension' && Array.isArray(ft.serie_amounts) && ft.serie_amounts.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {ft.serie_amounts.map((row) => (
                <li key={row.serie_id} className="flex justify-between gap-4 max-w-md">
                  <span>
                    {row.serie_nom || `#${row.serie_id}`}
                    {row.niveau_nom ? (
                      <span className="text-xs text-slate-500 ml-1.5">{row.niveau_nom}</span>
                    ) : null}
                  </span>
                  <span className="font-medium tabular-nums">{formatMoney(row.amount)}</span>
                </li>
              ))}
            </ul>
          ) : null}
          {ft.category === 'pension' && Array.isArray(ft.class_amounts) && ft.class_amounts.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {ft.class_amounts.map((row) => (
                <li key={row.classe_id} className="flex justify-between gap-4 max-w-md">
                  <span>{row.classe_nom || `#${row.classe_id}`}</span>
                  <span className="font-medium tabular-nums">{formatMoney(row.amount)}</span>
                </li>
              ))}
            </ul>
          ) : null}
          {ft.category === 'pension' && Array.isArray(ft.installments) && ft.installments.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {ft.installments.filter((i) => i.is_active !== false).map((tr) => (
                <li key={tr.id} className="flex justify-between gap-4 max-w-md">
                  <span>
                    {tr.name}
                    {tr.due_month && tr.due_year
                      ? ` · ${t(`finances.monthShort.${MONTH_OPTIONS.find((m) => m.value === Number(tr.due_month))?.key || 'jan'}`)} ${tr.due_year}`
                      : ''}
                  </span>
                  {Number(tr.amount) > 0 ? (
                    <span className="font-medium tabular-nums">{formatMoney(tr.amount)}</span>
                  ) : null}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => openEdit(ft)}
            className="inline-flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50"
          >
            <Pencil size={14} />
            {t('common.edit')}
          </button>
          {ft.is_active !== false ? (
            <button
              type="button"
              onClick={() => handleDeactivate(ft)}
              className="inline-flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-lg border border-red-100 text-red-700 hover:bg-red-50"
            >
              <Trash2 size={14} />
              {t('finances.deactivateFeeType')}
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-5">
      <div className="border-b border-slate-100 pb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-gray-900">{t('finances.feeTypesTitle')}</h2>
          <p className="text-sm text-slate-500 mt-0.5">{t('finances.feeTypesDesc')}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => openCreate('pension')}
            className="inline-flex items-center gap-2 bg-white border border-indigo-200 text-indigo-800 px-4 py-2 rounded-lg text-sm hover:bg-indigo-50"
          >
            <Plus size={16} />
            {t('finances.addPension')}
          </button>
          <button
            type="button"
            onClick={() => openCreate('standard')}
            className="inline-flex items-center gap-2 bg-primary text-white px-4 py-2 rounded-lg text-sm"
          >
            <Plus size={16} />
            {t('finances.addFeeType')}
          </button>
        </div>
      </div>

      {error ? (
        <p className="text-sm text-red-700 bg-red-50 rounded-xl px-3 py-2">{error}</p>
      ) : null}

      {showForm ? (
        <form onSubmit={handleSubmit} className="border border-gray-200 rounded-xl p-4 space-y-3 bg-gray-50">
          <h3 className="font-semibold text-gray-900">
            {editingId
              ? (form.category === 'pension' ? t('finances.editPension') : t('finances.editFeeType'))
              : (form.category === 'pension' ? t('finances.addPension') : t('finances.addFeeType'))}
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('finances.feeCategory')}</span>
              <Select
                className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 bg-white"
                value={form.category}
                disabled={Boolean(editingId)}
                onChange={(e) => {
                  const category = e.target.value;
                  setForm((f) => ({ ...f, category, is_recurring: category === 'pension' ? false : f.is_recurring }));
                  if (category === 'pension' && tranches.length === 0) {
                    setTranches([EMPTY_TRANCHE(), EMPTY_TRANCHE(), EMPTY_TRANCHE()]);
                  }
                  if (category !== 'pension') setTranches([]);
                }}
              >
                <option value="pension">{t('finances.categoryPension')}</option>
                <option value="inscription">{t('finances.categoryInscription')}</option>
                <option value="standard">{t('finances.categoryStandard')}</option>
              </Select>
            </label>
            <label className="block text-sm">
              <span className="text-gray-600 font-medium">{t('finances.feeName')}</span>
              <input
                required
                className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                value={form.name}
                placeholder={form.category === 'pension' ? t('finances.pensionNamePlaceholder') : ''}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              />
            </label>
          </div>

          {form.category !== 'pension' ? (
            <label className="block text-sm max-w-sm">
              <span className="text-gray-600 font-medium">{t('finances.amountFcfa')}</span>
              <input
                required
                type="number"
                min={0}
                step="1"
                className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                value={form.amount}
                onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
              />
            </label>
          ) : (
            <div className="border border-indigo-100 bg-indigo-50/60 rounded-xl px-3 py-2.5 max-w-2xl">
              <p className="text-sm font-semibold text-indigo-800">{t('finances.pensionNoDefaultTitle')}</p>
              <p className="text-xs text-indigo-700/90 mt-0.5">{t('finances.pensionNoDefaultHint')}</p>
            </div>
          )}

          <label className="block text-sm">
            <span className="text-gray-600 font-medium">{t('finances.feeDescription')}</span>
            <textarea
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 min-h-[72px]"
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
            />
          </label>

          {form.category === 'pension' ? (
            <div className="space-y-4">
              <div className="space-y-3 border border-slate-200 bg-white rounded-xl p-3">
                <div>
                  <h4 className="text-sm font-semibold text-gray-900">{t('finances.niveauAmountsTitle')}</h4>
                  <p className="text-xs text-slate-500 mt-0.5">{t('finances.niveauAmountsHint')}</p>
                </div>
                {niveauRows.length === 0 ? (
                  <p className="text-xs text-slate-500">{t('finances.niveauAmountsNoLevels')}</p>
                ) : (
                  <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                    {niveauRows.map((nv) => {
                      const nid = String(nv.id);
                      return (
                        <div
                          key={nv.id}
                          className="grid grid-cols-[1fr_140px] gap-2 items-center"
                        >
                          <div className="text-sm text-slate-800 min-w-0">
                            <span className="font-medium">{nv.nom}</span>
                          </div>
                          <input
                            type="number"
                            min={0}
                            step="1"
                            placeholder="—"
                            className="w-full border border-gray-200 rounded-lg px-3 py-1.5 text-sm tabular-nums"
                            value={niveauAmounts[nid] ?? ''}
                            onChange={(e) => {
                              const amount = e.target.value;
                              setNiveauAmounts((prev) => ({ ...prev, [nid]: amount }));
                            }}
                          />
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {serieRows.length > 0 ? (
                <div className="space-y-3 border border-slate-200 bg-white rounded-xl p-3">
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900">{t('finances.serieAmountsTitle')}</h4>
                    <p className="text-xs text-slate-500 mt-0.5">{t('finances.serieAmountsHint')}</p>
                  </div>
                  <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                    {serieRows.map((sr) => {
                      const sid = String(sr.id);
                      return (
                        <div
                          key={sr.id}
                          className="grid grid-cols-[1fr_140px] gap-2 items-center"
                        >
                          <div className="text-sm text-slate-800 min-w-0">
                            <span className="font-medium">{sr.nom}</span>
                            {sr.niveau_nom ? (
                              <span className="text-xs text-slate-500 ml-1.5">{sr.niveau_nom}</span>
                            ) : null}
                          </div>
                          <input
                            type="number"
                            min={0}
                            step="1"
                            placeholder="—"
                            className="w-full border border-gray-200 rounded-lg px-3 py-1.5 text-sm tabular-nums"
                            value={serieAmounts[sid] ?? ''}
                            onChange={(e) => {
                              const amount = e.target.value;
                              setSerieAmounts((prev) => ({ ...prev, [sid]: amount }));
                            }}
                          />
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : null}

              {orphanStreamClasses.length > 0 ? (
                <div className="space-y-3 border border-slate-200 bg-white rounded-xl p-3">
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900">{t('finances.classAmountsTitle')}</h4>
                    <p className="text-xs text-slate-500 mt-0.5">{t('finances.classAmountsHint')}</p>
                  </div>
                  <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                    {orphanStreamClasses.map((cl) => {
                      const cid = String(cl.id);
                      return (
                        <div
                          key={cl.id}
                          className="grid grid-cols-[1fr_140px] gap-2 items-center"
                        >
                          <div className="text-sm text-slate-800 min-w-0">
                            <span className="font-medium">{cl.nom}</span>
                            {cl.niveau_nom ? (
                              <span className="text-xs text-slate-500 ml-1.5">{cl.niveau_nom}</span>
                            ) : null}
                          </div>
                          <input
                            type="number"
                            min={0}
                            step="1"
                            placeholder="—"
                            className="w-full border border-gray-200 rounded-lg px-3 py-1.5 text-sm tabular-nums"
                            value={classAmounts[cid] ?? ''}
                            onChange={(e) => {
                              const amount = e.target.value;
                              setClassAmounts((prev) => ({ ...prev, [cid]: amount }));
                            }}
                          />
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : null}
            </div>
          ) : null}

          {form.category === 'pension' ? (
            <div className="space-y-3 border border-indigo-100 bg-white rounded-xl p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h4 className="text-sm font-semibold text-gray-900">{t('finances.tranchesTitle')}</h4>
                  <p className="text-xs text-slate-500 mt-0.5">{t('finances.tranchesHint')}</p>
                </div>
                <button
                  type="button"
                  onClick={() => setTranches((list) => [...list, EMPTY_TRANCHE()])}
                  className="text-sm inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50"
                >
                  <Plus size={14} />
                  {t('finances.addTranche')}
                </button>
              </div>

              {tranches.map((tr, idx) => (
                <div key={tr.key} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-[1fr_120px_110px_100px_auto] gap-2 items-end">
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.trancheName', { n: idx + 1 })}</span>
                    <input
                      className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                      value={tr.name}
                      placeholder={t('finances.trancheNamePlaceholder', { n: idx + 1 })}
                      onChange={(e) => {
                        const name = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, name } : row)));
                      }}
                    />
                  </label>
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.trancheRefAmount')}</span>
                    <input
                      type="number"
                      min={0}
                      step="1"
                      className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                      value={tr.amount}
                      placeholder={t('finances.trancheRefPlaceholder')}
                      onChange={(e) => {
                        const amount = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, amount } : row)));
                      }}
                    />
                  </label>
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.dueMonth')}</span>
                    <Select
                      className="mt-1 w-full border border-gray-200 rounded-lg px-2 py-2 bg-white"
                      value={tr.due_month}
                      onChange={(e) => {
                        const due_month = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, due_month } : row)));
                      }}
                    >
                      <option value="">{t('finances.dueOptional')}</option>
                      {MONTH_OPTIONS.map((m) => (
                        <option key={m.value} value={m.value}>
                          {t(`finances.monthShort.${m.key}`)}
                        </option>
                      ))}
                    </Select>
                  </label>
                  <label className="block text-sm">
                    <span className="text-gray-600">{t('finances.dueYear')}</span>
                    <input
                      type="number"
                      min={2000}
                      max={2100}
                      placeholder={String(now.getFullYear())}
                      className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2"
                      value={tr.due_year}
                      onChange={(e) => {
                        const due_year = e.target.value;
                        setTranches((list) => list.map((row) => (row.key === tr.key ? { ...row, due_year } : row)));
                      }}
                    />
                  </label>
                  <button
                    type="button"
                    onClick={() => setTranches((list) => list.filter((row) => row.key !== tr.key))}
                    className="mb-0.5 p-2 rounded-lg text-red-600 hover:bg-red-50"
                    aria-label={t('common.delete')}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              ))}

              <p className="text-xs text-slate-500">
                {trancheSum > 0
                  ? t('finances.tranchesSum', { sum: formatMoney(trancheSum) })
                  : t('finances.tranchesEqualSplitHint')}
              </p>
              <p className="text-xs text-slate-500">{t('finances.tranchesOptionalHint')}</p>
              <p className="text-xs text-slate-500">{t('finances.dueHint')}</p>
            </div>
          ) : (
            <div className="flex flex-wrap gap-4 text-sm">
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={form.is_active}
                  onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
                />
                {t('common.active')}
              </label>
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={form.is_recurring}
                  onChange={(e) => setForm((f) => ({ ...f, is_recurring: e.target.checked }))}
                />
                {t('finances.feeRecurring')}
              </label>
            </div>
          )}

          {form.category === 'pension' && gridPreview.rows.length > 0 ? (
            <div className="space-y-3 border border-slate-200 bg-white rounded-xl p-3">
              <div>
                <h4 className="text-sm font-semibold text-gray-900">{t('finances.tranchesPreviewTitle')}</h4>
                <p className="text-xs text-slate-500 mt-0.5">{t('finances.tranchesPreviewHint')}</p>
              </div>
              {!gridPreview.exact ? (
                <p className="text-xs text-amber-700 bg-amber-50 rounded-lg px-3 py-2">
                  {gridPreview.rows.length > 0
                    ? t('finances.tranchesNoTrancheDefined')
                    : t('finances.tranchesPreviewIncomplete')}
                </p>
              ) : (
                <div className="overflow-x-auto rounded-lg border border-slate-100">
                  <table className="min-w-full text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                      <tr>
                        <th className="text-left px-3 py-2">{t('finances.tranchesPreviewRow')}</th>
                        <th className="text-right px-3 py-2">{t('finances.tranchesPreviewTotal')}</th>
                        {gridPreview.tranches.map((tr) => (
                          <th key={tr.key} className="text-right px-3 py-2">
                            {tr.name}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {gridPreview.rows.map((row) => (
                        <tr key={row.key} className="border-b border-gray-50">
                          <td className="py-2 px-3 text-slate-800">{row.label}</td>
                          <td className="py-2 px-3 text-right font-medium tabular-nums">
                            {formatMoney(row.amount)}
                          </td>
                          {gridPreview.tranches.map((tr) => {
                            const cell = trancheCell(tr, row);
                            return (
                              <td
                                key={`${row.key}-${tr.key}`}
                                className="py-1.5 px-2 text-right tabular-nums"
                              >
                                <input
                                  type="number"
                                  min="0"
                                  step="50"
                                  inputMode="numeric"
                                  className={
                                    cell.isOverride
                                      ? 'w-28 text-right rounded-md border border-primary/60 bg-primary/5 px-2 py-1 text-sm font-semibold text-primary'
                                      : 'w-28 text-right rounded-md border border-transparent bg-slate-50 px-2 py-1 text-sm text-slate-500 hover:border-slate-200 focus:border-primary focus:bg-white'
                                  }
                                  placeholder={
                                    cell.isOverride
                                      ? ''
                                      : String(Math.round(cell.value))
                                  }
                                  value={tr[row.kind]?.[row.targetId] ?? ''}
                                  onChange={(e) => setTrancheCell(tr.key, row, e.target.value)}
                                  title={t('finances.trancheCellHint')}
                                />
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <p className="text-xs text-slate-500 mt-1.5">
                {t('finances.tranchesEditableHint')}
              </p>
            </div>
          ) : null}

          {form.category === 'pension' ? (
            <label className="inline-flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={form.is_active}
                onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
              />
              {t('common.active')}
            </label>
          ) : (
            <p className="text-xs text-slate-500">{t('finances.recurringFeeHint')}</p>
          )}

          <div className="flex gap-2">
            <button
              type="submit"
              disabled={busy}
              className="bg-primary text-white px-4 py-2 rounded-lg text-sm disabled:opacity-50"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin inline" /> : t('common.save')}
            </button>
            <button
              type="button"
              onClick={() => { setShowForm(false); setEditingId(null); }}
              className="px-4 py-2 rounded-lg text-sm border border-gray-200"
            >
              {t('common.cancel')}
            </button>
          </div>
        </form>
      ) : null}

      <div className="border border-amber-100 bg-amber-50/60 rounded-xl p-4 space-y-3">
        <div>
          <h3 className="font-semibold text-gray-900">{t('finances.recurringChecklistTitle')}</h3>
          <p className="text-xs text-slate-600 mt-0.5">{t('finances.recurringChecklistHint')}</p>
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-sm">
            <span className="text-gray-600 block mb-1">{t('finances.month')}</span>
            <Select
              value={checkMonth}
              onChange={(e) => setCheckMonth(Number(e.target.value))}
              className="border border-gray-200 rounded-lg px-3 py-2 bg-white"
            >
              {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </Select>
          </label>
          <label className="text-sm">
            <span className="text-gray-600 block mb-1">{t('finances.year')}</span>
            <input
              type="number"
              value={checkYear}
              onChange={(e) => setCheckYear(Number(e.target.value))}
              className="border border-gray-200 rounded-lg px-3 py-2 w-28"
            />
          </label>
          <button
            type="button"
            onClick={handleLoadChecklist}
            disabled={checkBusy}
            className="bg-white border border-amber-200 text-amber-900 px-4 py-2 rounded-lg text-sm disabled:opacity-50"
          >
            {checkBusy ? <Loader2 className="w-4 h-4 animate-spin inline" /> : t('finances.loadChecklist')}
          </button>
        </div>
        {checklist ? (
          <div className="text-sm space-y-2">
            <p className="text-slate-700">
              {t('finances.checklistSummary', {
                paid: checklist.paid_count,
                unpaid: checklist.unpaid_count,
                expected: checklist.expected_count,
              })}
            </p>
            {checklist.unpaid_count === 0 ? (
              <p className="text-emerald-700">{t('finances.checklistAllPaid')}</p>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-amber-100 bg-white">
                <table className="min-w-full text-sm">
                  <thead className="bg-amber-50/80 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="text-left px-3 py-2">{t('common.student')}</th>
                      <th className="text-left px-3 py-2">{t('common.class')}</th>
                      <th className="text-left px-3 py-2">{t('common.feeType')}</th>
                      <th className="text-right px-3 py-2">{t('finances.amountFcfa')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(checklist.unpaid || []).map((row) => (
                      <tr key={`${row.student_id}-${row.fee_type_id}`} className="border-b border-gray-50">
                        <td className="py-2 px-3">{row.student_name}</td>
                        <td className="py-2 px-3">{row.classe || '—'}</td>
                        <td className="py-2 px-3">{row.fee_type_name}</td>
                        <td className="py-2 px-3 text-right tabular-nums">{formatMoney(row.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ) : null}
      </div>

      {loading ? (
        <p className="text-sm text-gray-500 inline-flex items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin" /> {t('common.loading')}
        </p>
      ) : feeTypes.length === 0 ? (
        <p className="text-sm text-gray-500">{t('finances.noFeeTypes')}</p>
      ) : (
        <div className="space-y-6">
          <section className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-800 uppercase tracking-wide">
              {t('finances.pensionSection')}
            </h3>
            {pensions.length === 0 ? (
              <p className="text-sm text-slate-500">{t('finances.noPensionYet')}</p>
            ) : (
              <div className="space-y-3">{pensions.map(renderFeeRow)}</div>
            )}
          </section>
          <section className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-800 uppercase tracking-wide">
              {t('finances.otherFeesSection')}
            </h3>
            {otherFees.length === 0 ? (
              <p className="text-sm text-slate-500">{t('finances.noOtherFees')}</p>
            ) : (
              <div className="space-y-3">{otherFees.map(renderFeeRow)}</div>
            )}
          </section>
        </div>
      )}
    </div>
  );
};

export default FeeTypesSettings;
