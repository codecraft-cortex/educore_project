import Select from '../../components/Select';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Archive,
  BookOpen,
  Calendar,
  CheckCircle2,
  ChevronRight,
  Download,
  FileSpreadsheet,
  FileText,
  Filter,
  GraduationCap,
  Loader2,
  Printer,
  Search,
  Sparkles,
  Trophy,
  User,
  Users,
  Wallet,
  X,
} from 'lucide-react';
import api from '../../services/api';
import { downloadBlob, formatMoney } from '../../utils/format';
import {
  archiveBulletinDownloadUrl,
  archiveHonorRollDownloadUrl,
  archiveReceiptDownloadUrl,
  fetchArchiveDossier,
  fetchArchiveYears,
  fetchArchiveYear,
} from '../../services/archivesService';
import { InlineLoader } from '../../components/Loading';

const Archives = () => {
  const { t } = useTranslation();

  const [years, setYears] = useState([]);
  const [year, setYear] = useState('');
  const [tree, setTree] = useState(null);
  const [classeId, setClasseId] = useState('');
  const [search, setSearch] = useState('');
  const [studentId, setStudentId] = useState('');
  const [dossier, setDossier] = useState(null);
  const [loading, setLoading] = useState(true);
  const [dossierLoading, setDossierLoading] = useState(false);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await fetchArchiveYears();
        if (cancelled) return;
        setYears(data.years || []);
        if (data.years?.length) setYear(data.years[0].label);
        else setError(t('archives.empty'));
      } catch {
        if (!cancelled) setError(t('errors.loadFailed'));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [t]);

  useEffect(() => {
    if (!year) return;
    let cancelled = false;
    setTree(null);
    setClasseId('');
    setDossier(null);
    (async () => {
      try {
        const data = await fetchArchiveYear(year);
        if (!cancelled) setTree(data);
      } catch {
        if (!cancelled) setError(t('errors.loadFailed'));
      }
    })();
    return () => { cancelled = true; };
  }, [year, t]);

  const students = useMemo(() => {
    if (!tree?.classes) return [];
    const rows = tree.classes.flatMap((c) => (
      c.students.map((st) => ({ ...st, classe_nom: c.nom, classe_id: c.id }))
    ));
    let filtered = rows;
    if (classeId) {
      filtered = filtered.filter((st) => String(st.classe_id) === String(classeId));
    }
    if (search.trim()) {
      const q = search.trim().toLowerCase();
      filtered = filtered.filter((st) => (
        `${st.nom} ${st.prenom} ${st.matricule}`.toLowerCase().includes(q)
      ));
    }
    return filtered;
  }, [tree, classeId, search]);

  useEffect(() => {
    if (!year || !studentId) { setDossier(null); return; }
    let cancelled = false;
    setDossierLoading(true);
    (async () => {
      try {
        const data = await fetchArchiveDossier(year, studentId);
        if (!cancelled) setDossier(data);
      } catch {
        if (!cancelled) setDossier(null);
      } finally {
        if (!cancelled) setDossierLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [year, studentId]);

  const downloadPdf = useCallback(async (url, filename) => {
    setBusyId(url);
    try {
      const { data } = await api.get(url, { responseType: 'blob' });
      downloadBlob(data, `${filename}.pdf`);
    } finally {
      setBusyId(null);
    }
  }, []);

  const selectedStudent = students.find((st) => String(st.id) === String(studentId));

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[50vh] text-slate-500 text-sm">
        <InlineLoader label={t('common.loading')} />
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* ── En-tête Archives Pro SaaS ─────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-blue-50 border border-blue-200/60 text-xs font-semibold text-blue-700 tracking-wide mb-2 uppercase">
            <Archive className="w-3.5 h-3.5" />
            {t('archives.badge', 'Mémoire & Registres Scolaires')}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {t('archives.title')}
          </h1>
          <p className="text-sm text-slate-500 mt-1 max-w-2xl">
            {t('archives.lede')}
          </p>
        </div>

        {/* Sélecteur d'année archivée */}
        <div className="flex items-center gap-3 bg-white border border-slate-200/90 rounded-2xl px-4 py-2.5 shadow-sm">
          <Calendar className="w-4 h-4 text-primary" />
          <div className="text-xs">
            <span className="block text-slate-400 font-medium">{t('archives.archiveYear', "Année d'archive")}</span>
            <Select
              id="year-select"
              className="bg-transparent font-bold text-slate-800 text-sm focus:outline-none cursor-pointer pr-4"
              value={year}
              onChange={(e) => setYear(e.target.value)}
            >
              {years.map((y) => (
                <option key={y.label} value={y.label}>{y.label}</option>
              ))}
            </Select>
          </div>
          <span className="ml-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 uppercase tracking-wider">
            {t('archives.closed', 'Clôturée')}
          </span>
        </div>
      </div>

      {error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-700 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
          {error}
        </div>
      ) : null}

      {/* ── 4 Cartes Statistiques Annuelles SaaS ────────────────────── */}
      {tree ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="relative overflow-hidden rounded-2xl bg-white border border-blue-100 p-5 shadow-sm shadow-blue-500/5 transition-all hover:shadow-md">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                {t('archives.stat.students')}
              </span>
              <div className="w-9 h-9 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
                <Users className="w-5 h-5" />
              </div>
            </div>
            <div className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              {tree.totals?.students ?? 0}
            </div>
            <p className="text-xs text-slate-400 mt-1">{t('archives.studentsRegistered', 'Élèves enregistrés sur la session')}</p>
          </div>

          <div className="relative overflow-hidden rounded-2xl bg-white border border-emerald-100 p-5 shadow-sm shadow-emerald-500/5 transition-all hover:shadow-md">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                {t('archives.stat.bulletins')}
              </span>
              <div className="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
                <BookOpen className="w-5 h-5" />
              </div>
            </div>
            <div className="text-2xl sm:text-3xl font-extrabold text-emerald-700 tracking-tight">
              {tree.totals?.bulletins ?? 0}
            </div>
            <p className="text-xs text-slate-400 mt-1">{t('archives.bulletinsGenerated', 'Bulletins trimestriels générés')}</p>
          </div>

          <div className="relative overflow-hidden rounded-2xl bg-white border border-amber-100 p-5 shadow-sm shadow-amber-500/5 transition-all hover:shadow-md">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                {t('archives.stat.honor')}
              </span>
              <div className="w-9 h-9 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
                <Trophy className="w-5 h-5" />
              </div>
            </div>
            <div className="text-2xl sm:text-3xl font-extrabold text-amber-600 tracking-tight">
              {tree.totals?.honor_awards ?? 0}
            </div>
            <p className="text-xs text-slate-400 mt-1">{t('archives.certificatesIssued', "Certificats d'excellence émis")}</p>
          </div>

          <div className="relative overflow-hidden rounded-2xl bg-white border border-indigo-100 p-5 shadow-sm shadow-indigo-500/5 transition-all hover:shadow-md">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                {t('archives.stat.payments')}
              </span>
              <div className="w-9 h-9 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
                <Wallet className="w-5 h-5" />
              </div>
            </div>
            <div className="text-2xl sm:text-3xl font-extrabold text-indigo-700 tracking-tight">
              {formatMoney(tree.totals?.transactions_total ?? '0')}
            </div>
            <p className="text-xs text-slate-400 mt-1">{t('archives.totalRevenuesSealed', 'Total des recettes scellées')}</p>
          </div>
        </div>
      ) : null}

      {/* ── Grille principale : Liste de navigation + Dossier complet ─ */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Colonne latérale : Classes & Élèves */}
        <div className="lg:col-span-4 bg-white border border-slate-200/90 rounded-2xl p-4 shadow-sm space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
              <Filter className="w-3.5 h-3.5 text-primary" />
              {t('archives.studentSelection', "Sélection d'élève")}
            </span>
            <span className="text-xs font-medium text-slate-400">
              {t('archives.studentCount', { count: students.length, defaultValue: `${students.length} élève(s)` })}
            </span>
          </div>

          <div className="space-y-2">
            <Select
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-primary/20"
              value={classeId}
              onChange={(e) => setClasseId(e.target.value)}
            >
              <option value="">{t('archives.allClasses')}</option>
              {(tree?.classes || []).map((c) => (
                <option key={c.id ?? 'orphans'} value={c.id}>{c.nom} ({c.students?.length || 0})</option>
              ))}
            </Select>

            <div className="relative">
              <Search className="absolute left-3 top-2.5 text-slate-400" size={15} />
              <input
                className="w-full pl-9 pr-8 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-primary/20"
                placeholder={t('archives.searchPlaceholder')}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              {search && (
                <button
                  type="button"
                  onClick={() => setSearch('')}
                  className="absolute right-2.5 top-2.5 text-slate-400 hover:text-slate-600"
                >
                  <X size={14} />
                </button>
              )}
            </div>
          </div>

          <div className="max-h-[500px] overflow-y-auto space-y-1 pr-1 custom-scrollbar">
            {students.map((st) => {
              const isSelected = String(st.id) === String(studentId);
              return (
                <button
                  key={`${st.classe_id}-${st.id}`}
                  type="button"
                  onClick={() => setStudentId(st.id)}
                  className={`w-full text-left p-2.5 rounded-xl text-xs transition-all flex items-center justify-between gap-2.5 ${
                    isSelected
                      ? 'bg-primary text-white font-semibold shadow-sm'
                      : 'hover:bg-slate-50 text-slate-700'
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
                      isSelected ? 'bg-white/20 text-white' : 'bg-primary/10 text-primary'
                    }`}>
                      {(st.prenom?.[0] || st.nom?.[0] || 'E').toUpperCase()}
                    </div>
                    <div className="truncate">
                      <p className="truncate leading-tight">{st.prenom} {st.nom}</p>
                      <span className={`text-[10px] block leading-tight mt-0.5 ${
                        isSelected ? 'text-white/80' : 'text-slate-400'
                      }`}>
                        {st.matricule} • {st.classe_nom}
                      </span>
                    </div>
                  </div>
                  <ChevronRight size={14} className={isSelected ? 'text-white' : 'text-slate-300'} />
                </button>
              );
            })}
            {students.length === 0 ? (
              <div className="py-12 text-center text-slate-400 text-xs">
                {t('archives.noStudents')}
              </div>
            ) : null}
          </div>
        </div>

        {/* Colonne droite : Dossier complet de l'élève */}
        <div className="lg:col-span-8">
          {!selectedStudent ? (
            <div className="bg-white border border-slate-200/90 rounded-2xl p-12 text-center shadow-sm flex flex-col items-center justify-center min-h-[420px]">
              <div className="w-16 h-16 rounded-2xl bg-blue-50 text-blue-600 flex items-center justify-center mb-4">
                <FileText size={32} />
              </div>
              <h3 className="text-base font-bold text-slate-800 mb-1">
                {t('archives.noStudentSelected', 'Aucun élève sélectionné')}
              </h3>
              <p className="text-xs text-slate-400 max-w-sm">
                {t('archives.selectStudentHint')}
              </p>
            </div>
          ) : dossierLoading ? (
            <div className="bg-white border border-slate-200/90 rounded-2xl p-12 text-center shadow-sm flex flex-col items-center justify-center min-h-[420px]">
              <InlineLoader label={t('common.loading')} />
            </div>
          ) : dossier ? (
            <div className="space-y-5">
              {/* Carte profil de l'élève */}
              <div className="bg-gradient-to-r from-slate-900 via-primary to-blue-900 rounded-2xl p-5 text-white shadow-md">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div className="flex items-center gap-3.5">
                    <div className="w-12 h-12 rounded-2xl bg-white/10 backdrop-blur-md border border-white/20 text-white flex items-center justify-center font-bold text-lg">
                      {(dossier.student.prenom?.[0] || dossier.student.nom?.[0] || 'E').toUpperCase()}
                    </div>
                    <div>
                      <h2 className="text-lg font-bold tracking-tight">{dossier.student.nom_complet}</h2>
                      <p className="text-xs text-blue-100 flex items-center gap-2 mt-0.5">
                        <span className="font-mono bg-white/10 px-2 py-0.5 rounded text-[11px]">{dossier.student.matricule}</span>
                        <span>•</span>
                        <span>{dossier.classe_nom}</span>
                        <span>•</span>
                        <span>{t('archives.session', 'Session')} {dossier.year}</span>
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="px-3 py-1 rounded-full text-xs font-bold bg-white/20 text-white border border-white/30 backdrop-blur-sm">
                      {t('archives.archivedRecord', 'Dossier Archivé')}
                    </span>
                  </div>
                </div>
              </div>

              {/* Bulletins archivés */}
              <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm">
                <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-100">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-slate-800">
                    <BookOpen size={16} className="text-primary" />
                    {t('archives.section.bulletins')}
                  </h3>
                  <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">
                    {dossier.bulletins.length} bulletin{dossier.bulletins.length > 1 ? 's' : ''}
                  </span>
                </div>
                {dossier.bulletins.length === 0 ? (
                  <p className="text-xs text-slate-400 py-3 text-center">{t('archives.none')}</p>
                ) : (
                  <div className="grid sm:grid-cols-2 gap-3">
                    {dossier.bulletins.map((b) => (
                      <div
                        key={b.id}
                        className="rounded-xl border border-slate-200/80 p-3.5 bg-slate-50/50 hover:bg-slate-50 flex items-center justify-between gap-3 transition-colors"
                      >
                        <div>
                          <p className="text-xs font-bold text-slate-800">{b.periode_nom}</p>
                          <p className="text-xs text-slate-500 mt-0.5">
                            {b.moyenne != null && <span className="font-semibold text-emerald-700">{b.moyenne}/20</span>}
                            {b.rang && <span className="ml-2 text-slate-400">· {t('archives.rank', { rank: b.rang })}</span>}
                          </p>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          <button
                            type="button"
                            disabled={busyId === `${archiveBulletinDownloadUrl(b.id)}?lang=fr`}
                            onClick={() => downloadPdf(
                              `${archiveBulletinDownloadUrl(b.id)}?lang=fr`,
                              `bulletin_${dossier.student.matricule}_${b.periode_nom}_FR`,
                            )}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-primary/20 bg-primary/5 hover:bg-primary/10 text-primary text-xs font-semibold shadow-2xs transition-all disabled:opacity-50"
                            title="Imprimer le bulletin en Français"
                          >
                            {busyId === `${archiveBulletinDownloadUrl(b.id)}?lang=fr` ? (
                              <Loader2 size={12} className="animate-spin" />
                            ) : (
                              <Printer size={12} />
                            )}
                            FR
                          </button>
                          <button
                            type="button"
                            disabled={busyId === `${archiveBulletinDownloadUrl(b.id)}?lang=en`}
                            onClick={() => downloadPdf(
                              `${archiveBulletinDownloadUrl(b.id)}?lang=en`,
                              `bulletin_${dossier.student.matricule}_${b.periode_nom}_EN`,
                            )}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-indigo-200 bg-indigo-50/60 hover:bg-indigo-100/70 text-indigo-700 text-xs font-semibold shadow-2xs transition-all disabled:opacity-50"
                            title="Print report card in English"
                          >
                            {busyId === `${archiveBulletinDownloadUrl(b.id)}?lang=en` ? (
                              <Loader2 size={12} className="animate-spin" />
                            ) : (
                              <Printer size={12} />
                            )}
                            EN
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Tableaux d'honneur archivés */}
              <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm">
                <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-100">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-slate-800">
                    <Trophy size={16} className="text-amber-500" />
                    {t('archives.section.honor')}
                  </h3>
                  <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200/60">
                    {dossier.honor_awards.length} distinction{dossier.honor_awards.length > 1 ? 's' : ''}
                  </span>
                </div>
                {dossier.honor_awards.length === 0 ? (
                  <p className="text-xs text-slate-400 py-3 text-center">{t('archives.none')}</p>
                ) : (
                  <div className="space-y-2.5">
                    {dossier.honor_awards.map((a) => (
                      <div
                        key={a.id}
                        className="rounded-xl border border-amber-200/70 bg-gradient-to-r from-amber-50/50 to-white p-3.5 flex items-center justify-between gap-3 shadow-2xs"
                      >
                        <div className="flex items-center gap-2.5">
                          <div className="w-8 h-8 rounded-full bg-amber-100 text-amber-700 flex items-center justify-center shrink-0">
                            <Sparkles size={16} />
                          </div>
                          <div>
                            <p className="text-xs font-bold text-slate-900">{a.periode_nom}</p>
                            <p className="text-[11px] text-slate-500 line-clamp-1">{a.reason || 'Tableau d’Honneur d’Excellence'}</p>
                          </div>
                        </div>
                        <button
                          type="button"
                          disabled={busyId === archiveHonorRollDownloadUrl(a.id)}
                          onClick={() => downloadPdf(
                            archiveHonorRollDownloadUrl(a.id),
                            `tableau_honneur_${dossier.student.matricule}_${a.periode_nom}`,
                          )}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-amber-300 bg-amber-50 hover:bg-amber-100 text-amber-800 text-xs font-semibold transition-all disabled:opacity-50"
                        >
                          {busyId === archiveHonorRollDownloadUrl(a.id) ? (
                            <Loader2 size={13} className="animate-spin" />
                          ) : (
                            <Printer size={13} />
                          )}
                          Certificat PDF
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Notes par période */}
              <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm">
                <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-100">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-slate-800">
                    <FileText size={16} className="text-blue-600" />
                    {t('archives.section.notes')}
                  </h3>
                </div>
                {dossier.notes.length === 0 ? (
                  <p className="text-xs text-slate-400 py-3 text-center">{t('archives.none')}</p>
                ) : (
                  <div className="grid sm:grid-cols-2 gap-4">
                    {dossier.notes.map((p) => (
                      <div key={p.periode_id} className="rounded-xl border border-slate-200/80 p-3.5 bg-slate-50/40">
                        <div className="flex items-center justify-between mb-2">
                          <p className="text-xs font-bold uppercase tracking-wide text-slate-700">{p.periode_nom}</p>
                          <span className="text-[10px] text-slate-400">{p.matieres?.length || 0} matière(s)</span>
                        </div>
                        <div className="divide-y divide-slate-100 text-xs">
                          {p.matieres.map((m) => (
                            <div key={m.matiere} className="py-1.5 flex items-center justify-between gap-2">
                              <span className="text-slate-600 truncate">{m.matiere}</span>
                              <span className="font-semibold text-slate-900 shrink-0">
                                {m.note}/{m.note_max}
                                {m.note_20 != null && <span className="text-[10px] text-slate-400 ml-1">({m.note_20}/20)</span>}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Paiements archivés */}
              <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-sm">
                <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-100">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-slate-800">
                    <Wallet size={16} className="text-emerald-600" />
                    {t('archives.section.payments')}
                  </h3>
                  <span className="text-xs font-bold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full border border-emerald-200/60">
                    Total : {formatMoney(dossier.payments_total || 0)}
                  </span>
                </div>
                {dossier.payments.length === 0 ? (
                  <p className="text-xs text-slate-400 py-3 text-center">{t('archives.none')}</p>
                ) : (
                  <div className="space-y-2">
                    {dossier.payments.map((p) => (
                      <div
                        key={p.id}
                        className="rounded-xl border border-slate-200/80 p-3 flex items-center justify-between gap-3 hover:bg-slate-50 transition-colors"
                      >
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center font-mono text-[10px] font-bold shrink-0">
                            REC
                          </div>
                          <div>
                            <p className="text-xs font-bold text-slate-800">{p.receipt_number || 'Reçu de paiement'}</p>
                            <p className="text-[11px] text-slate-400">{p.fee_type}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="text-xs font-bold text-slate-900">{formatMoney(p.amount)}</span>
                          <button
                            type="button"
                            disabled={busyId === archiveReceiptDownloadUrl(p.id)}
                            onClick={() => downloadPdf(
                              archiveReceiptDownloadUrl(p.id),
                              `recu_${p.receipt_number || p.id}`,
                            )}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 text-xs font-medium text-slate-700 hover:bg-white shadow-2xs transition-all disabled:opacity-50"
                          >
                            {busyId === archiveReceiptDownloadUrl(p.id) ? (
                              <Loader2 size={12} className="animate-spin" />
                            ) : (
                              <Download size={12} />
                            )}
                            Reçu
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="bg-white border border-slate-200/90 rounded-2xl p-8 text-center text-xs text-slate-400">
              {t('archives.dossierUnavailable')}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Archives;
