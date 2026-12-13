import Select from '../../components/Select';
import React, { useEffect, useState } from 'react';
import { ArrowLeft, Loader2, Medal, RefreshCw, Trophy, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { fetchClassesList } from '../../services/classesService';
import { fetchPeriodes } from '../../services/academicService';
import { fetchTeacherPerformance } from '../../services/dashboardService';

const rateTone = (rate) => {
  if (rate >= 80) return 'text-emerald-700 bg-emerald-50 border-emerald-100';
  if (rate >= 60) return 'text-sky-700 bg-sky-50 border-sky-100';
  if (rate >= 40) return 'text-amber-700 bg-amber-50 border-amber-100';
  return 'text-rose-700 bg-rose-50 border-rose-100';
};

const TeacherPerformance = () => {
  const { t } = useTranslation();
  const [classes, setClasses] = useState([]);
  const [periodes, setPeriodes] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [periodeId, setPeriodeId] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([fetchClassesList({ active: true }), fetchPeriodes()])
      .then(([cls, per]) => {
        const classList = Array.isArray(cls) ? cls : cls.results || [];
        const periodeList = Array.isArray(per) ? per : per.results || [];
        setClasses(classList);
        setPeriodes(periodeList);
        const active = periodeList.find((p) => p.is_active) || periodeList[0];
        if (active) setPeriodeId(String(active.id));
      })
      .catch(() => setError(t('academics.loadClassesPeriodsFailed')));
  }, [t]);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const payload = await fetchTeacherPerformance({
        periodeId: periodeId || undefined,
        classeId: classeId || undefined,
      });
      setData(payload);
    } catch (err) {
      setError(err.response?.data?.error || t('academics.teacherKpiLoadFailed'));
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId, periodeId]);

  const best = data?.meilleur_enseignant;
  const matieres = data?.classement_matieres || [];
  const enseignants = data?.classement_enseignants || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <Link
            to="/academics"
            className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 text-gray-500 mt-0.5"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{t('academics.teacherKpiTitle')}</h1>
            <p className="text-gray-500 text-sm mt-1 max-w-2xl">{t('academics.teacherKpiLede')}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-2 px-3 py-2 rounded-xl border bg-white text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-60"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          {t('common.refresh')}
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <label className="block text-sm">
          <span className="text-xs font-medium text-gray-600">{t('common.period')}</span>
          <Select
            value={periodeId}
            onChange={(e) => setPeriodeId(e.target.value)}
            className="mt-1 w-full rounded-xl border border-gray-200 px-3 py-2 bg-white text-sm"
          >
            <option value="">{t('academics.teacherKpiAllYear')}</option>
            {periodes.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nom_display || p.nom}
                {p.annee_scolaire ? ` (${p.annee_scolaire})` : ''}
              </option>
            ))}
          </Select>
        </label>
        <label className="block text-sm">
          <span className="text-xs font-medium text-gray-600">{t('common.class')}</span>
          <Select
            value={classeId}
            onChange={(e) => setClasseId(e.target.value)}
            className="mt-1 w-full rounded-xl border border-gray-200 px-3 py-2 bg-white text-sm"
          >
            <option value="">{t('academics.teacherKpiAllClasses')}</option>
            {classes.map((c) => (
              <option key={c.id} value={c.id}>{c.nom}</option>
            ))}
          </Select>
        </label>
        <div className="rounded-xl border border-gray-100 bg-white px-4 py-3">
          <p className="text-xs text-gray-500">{t('academics.teacherKpiThreshold')}</p>
          <p className="text-lg font-semibold text-gray-900 mt-0.5">
            {data?.seuil_admission != null ? `≥ ${data.seuil_admission}/20` : '—'}
          </p>
        </div>
        <div className="rounded-xl border border-gray-100 bg-white px-4 py-3">
          <p className="text-xs text-gray-500">{t('academics.teacherKpiYear')}</p>
          <p className="text-lg font-semibold text-gray-900 mt-0.5">
            {data?.annee_scolaire || '—'}
          </p>
        </div>
      </div>

      {error ? (
        <div className="rounded-xl border border-red-100 bg-red-50 text-red-700 px-4 py-3 text-sm">
          {error}
        </div>
      ) : null}

      {data && (matieres.length > 0 || enseignants.length > 0) ? (
        <p className="text-xs text-slate-500">
          {t('academics.teacherKpiHint', { seuil: data.seuil_admission })}
        </p>
      ) : null}

      {best ? (
        <div className="rounded-2xl border border-amber-100 bg-gradient-to-br from-amber-50 to-white p-6 flex flex-wrap items-center gap-4 justify-between">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-amber-100 text-amber-700 flex items-center justify-center">
              <Trophy className="w-7 h-7" />
            </div>
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-amber-700">
                {t('academics.teacherKpiBest')}
              </p>
              <h2 className="text-xl font-bold text-gray-900 mt-0.5">{best.nom_complet}</h2>
              <p className="text-sm text-gray-500 mt-1">
                {t('academics.teacherKpiBestMeta', {
                  rate: best.taux_reussite,
                  avg: best.moyenne,
                  subjects: best.n_matieres,
                })}
              </p>
            </div>
          </div>
          <div className={`px-4 py-2 rounded-xl border text-lg font-bold ${rateTone(best.taux_reussite)}`}>
            {best.taux_reussite}%
          </div>
        </div>
      ) : null}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <section className="bg-white border border-gray-100 rounded-2xl overflow-hidden">
          <div className="px-5 py-4 border-b border-gray-100 flex items-center gap-2">
            <Medal className="w-5 h-5 text-primary" />
            <div>
              <h3 className="font-semibold text-gray-900">{t('academics.teacherKpiBySubject')}</h3>
              <p className="text-xs text-gray-500">{t('academics.teacherKpiBySubjectHelp')}</p>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-4 py-3">#</th>
                  <th className="px-4 py-3">{t('academics.teacherKpiColSubject')}</th>
                  <th className="px-4 py-3">{t('academics.teacherKpiColTeachers')}</th>
                  <th className="px-4 py-3">{t('academics.teacherKpiColRate')}</th>
                  <th className="px-4 py-3">{t('academics.teacherKpiColAvg')}</th>
                </tr>
              </thead>
              <tbody>
                {loading && !matieres.length ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-gray-400">
                      <Loader2 className="w-5 h-5 animate-spin inline" />
                    </td>
                  </tr>
                ) : null}
                {!loading && matieres.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-gray-400">
                      {t('academics.teacherKpiEmpty')}
                    </td>
                  </tr>
                ) : null}
                {matieres.map((row) => (
                  <tr key={row.matiere_id} className="border-t border-gray-50 align-top">
                    <td className="px-4 py-3 font-medium text-gray-400">{row.rang}</td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-gray-900">{row.matiere_nom}</div>
                      <div className="text-xs text-gray-500">
                        {row.classe_nom}
                        {row.matiere_code ? ` · ${row.matiere_code}` : ''}
                        {' · '}
                        {t('academics.teacherKpiNotesCount', { count: row.n_notes })}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1.5">
                        {(row.enseignants || []).length === 0 ? (
                          <span className="text-xs text-gray-400">{t('academics.teacherKpiUnassigned')}</span>
                        ) : (
                          row.enseignants.map((e) => (
                            <span
                              key={e.id}
                              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-lg bg-slate-100 text-slate-700 text-xs"
                            >
                              {row.multi_enseignants ? <Users className="w-3 h-3" /> : null}
                              {e.nom_complet}
                            </span>
                          ))
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex px-2.5 py-1 rounded-lg border text-xs font-semibold ${rateTone(row.taux_reussite)}`}>
                        {row.taux_reussite}%
                      </span>
                      <div className="text-[11px] text-gray-400 mt-1">
                        {t('academics.teacherKpiPassedOf', {
                          passed: row.n_reussis,
                          total: row.n_notes,
                        })}
                      </div>
                    </td>
                    <td className="px-4 py-3 font-medium text-gray-800">{row.moyenne}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="bg-white border border-gray-100 rounded-2xl overflow-hidden">
          <div className="px-5 py-4 border-b border-gray-100 flex items-center gap-2">
            <Trophy className="w-5 h-5 text-amber-600" />
            <div>
              <h3 className="font-semibold text-gray-900">{t('academics.teacherKpiByTeacher')}</h3>
              <p className="text-xs text-gray-500">{t('academics.teacherKpiByTeacherHelp')}</p>
            </div>
          </div>
          <div className="divide-y divide-gray-50">
            {loading && !enseignants.length ? (
              <div className="px-4 py-8 text-center text-gray-400">
                <Loader2 className="w-5 h-5 animate-spin inline" />
              </div>
            ) : null}
            {!loading && enseignants.length === 0 ? (
              <div className="px-4 py-8 text-center text-gray-400">
                {t('academics.teacherKpiEmpty')}
              </div>
            ) : null}
            {enseignants.map((ens) => (
              <div key={ens.enseignant_id} className="px-5 py-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-gray-400">#{ens.rang}</span>
                      <h4 className="font-semibold text-gray-900">{ens.nom_complet}</h4>
                    </div>
                    <p className="text-xs text-gray-500 mt-1">
                      {t('academics.teacherKpiTeacherMeta', {
                        rate: ens.taux_reussite,
                        avg: ens.moyenne,
                        subjects: ens.n_matieres,
                        notes: ens.n_notes,
                      })}
                    </p>
                  </div>
                  <span className={`shrink-0 px-2.5 py-1 rounded-lg border text-xs font-semibold ${rateTone(ens.taux_reussite)}`}>
                    {ens.taux_reussite}%
                  </span>
                </div>
                <ul className="mt-3 space-y-1.5">
                  {(ens.matieres || []).map((m) => (
                    <li
                      key={`${ens.enseignant_id}-${m.matiere_id}`}
                      className="text-xs text-gray-600 flex flex-wrap items-center gap-x-2 gap-y-1"
                    >
                      <span className="font-medium text-gray-800">
                        {m.matiere_nom}
                        <span className="font-normal text-gray-400"> · {m.classe_nom}</span>
                      </span>
                      <span className={`px-1.5 py-0.5 rounded border ${rateTone(m.taux_reussite)}`}>
                        {m.taux_reussite}%
                      </span>
                      <span className="text-gray-400">
                        {t('academics.teacherKpiAvgShort', { avg: m.moyenne })}
                      </span>
                      {(m.co_enseignants || []).length > 0 ? (
                        <span className="text-slate-500">
                          {t('academics.teacherKpiWithCoTeachers', {
                            names: (m.co_enseignants || []).map((c) => c.nom_complet).join(', '),
                          })}
                        </span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};

export default TeacherPerformance;
