import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Loader2 } from 'lucide-react';
import { fetchClassesList } from '../../services/classesService';
import { fetchEpreuves, fetchExamSessions } from '../../services/examsService';

const DAY_KEYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat'];

const ExamCalendar = () => {
  const { t } = useTranslation();
  const [classes, setClasses] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [classeId, setClasseId] = useState('all');
  const [sessionId, setSessionId] = useState('');
  const [epreuves, setEpreuves] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([fetchClassesList({ active: true }), fetchExamSessions()])
      .then(([cls, sess]) => {
        const classList = Array.isArray(cls) ? cls : cls.results || [];
        const sessionList = Array.isArray(sess) ? sess : sess.results || [];
        setClasses(classList);
        setSessions(sessionList);
        if (sessionList[0]) setSessionId(String(sessionList[0].id));
      })
      .catch(() => setError(t('errors.loadCalendar')))
      .finally(() => setLoading(false));
  }, [t]);

  useEffect(() => {
    if (!sessionId) return;
    const params = { session: sessionId };
    if (classeId !== 'all') params.classe = classeId;
    fetchEpreuves(params)
      .then((data) => setEpreuves(Array.isArray(data) ? data : data.results || []))
      .catch(() => setEpreuves([]));
  }, [sessionId, classeId]);

  const byDay = useMemo(() => {
    const map = { 0: [], 1: [], 2: [], 3: [], 4: [], 5: [] };
    epreuves.forEach((e) => {
      const d = new Date(e.date);
      if (Number.isNaN(d.getTime())) return;
      const day = (d.getDay() + 6) % 7; // Mon=0
      if (day <= 5) map[day].push(e);
    });
    return map;
  }, [epreuves]);

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-gray-500">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('common.loading')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/exams" className="p-2 bg-white rounded-full shadow-sm text-gray-500">
          <ArrowLeft className="w-5 h-5" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('exams.calendarTitle')}</h1>
          <p className="text-sm text-gray-500">{t('exams.calendarLede')}</p>
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="glass-light p-4 rounded-xl flex flex-wrap gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">{t('common.session')}</label>
          <select value={sessionId} onChange={(e) => setSessionId(e.target.value)} className="px-3 py-2 border rounded-lg text-sm">
            {sessions.map((s) => <option key={s.id} value={s.id}>{s.nom}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">{t('common.class')}</label>
          <select value={classeId} onChange={(e) => setClasseId(e.target.value)} className="px-3 py-2 border rounded-lg text-sm">
            <option value="all">{t('exams.allClasses')}</option>
            {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {DAY_KEYS.map((key, idx) => (
          <div key={key} className="glass-light rounded-xl p-3 min-h-[180px]">
            <p className="text-xs font-bold uppercase text-gray-500 mb-3">{t(`exams.days.${key}`)}</p>
            <div className="space-y-2">
              {(byDay[idx] || []).map((e) => (
                <div key={e.id} className="rounded-lg border border-primary/20 bg-primary/5 p-2 text-xs">
                  <p className="font-semibold text-gray-900">{e.matiere_nom}</p>
                  <p className="text-gray-500">{e.classe_nom}</p>
                  <p className="text-gray-500">
                    {String(e.heure_debut).slice(0, 5)}–{String(e.heure_fin).slice(0, 5)}
                    {e.salle_nom ? ` · ${e.salle_nom}` : ''}
                  </p>
                </div>
              ))}
              {(byDay[idx] || []).length === 0 && (
                <p className="text-xs text-gray-400">{t('exams.noExamsDay')}</p>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ExamCalendar;
