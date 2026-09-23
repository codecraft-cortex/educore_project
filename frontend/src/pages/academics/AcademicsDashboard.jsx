import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { BookOpen, UserCheck, FileSignature, ClipboardList, Award, Trophy } from 'lucide-react';
import { fetchAttendanceStats } from '../../services/dashboardService';
import { fetchAcademicsStats } from '../../services/academicService';

const AcademicsDashboard = () => {
  const { t } = useTranslation();
  const [stats, setStats] = useState({
    absenceRate: null,
    notesPct: null,
    bulletins: null,
    classesTotal: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const [att, acad] = await Promise.all([
          fetchAttendanceStats().catch(() => null),
          // KPI globaux (toutes périodes) — ne pas filtrer sur une période inactive
          fetchAcademicsStats({}).catch(() => null),
        ]);
        if (cancelled) return;

        const g = att?.global ?? att ?? {};
        const present = g.present ?? g.presents ?? 0;
        const absent = g.absent ?? g.absents ?? 0;
        const late = g.late ?? 0;
        const total = g.total ?? (present + absent + late);
        const absenceRate = total > 0
          ? (((absent + late) / total) * 100).toFixed(1)
          : (g.taux_presence != null ? (100 - Number(g.taux_presence)).toFixed(1) : null);

        const classesTotal = acad?.classes_total ?? 0;
        const withNotes = acad?.classes_with_notes ?? 0;
        const withBulletins = acad?.classes_with_bulletins ?? 0;
        const notesPct = classesTotal > 0
          ? Math.min(100, Math.round((withNotes / classesTotal) * 100))
          : 0;

        setStats({
          absenceRate,
          notesPct: acad ? notesPct : null,
          bulletins: acad ? `${withBulletins} / ${classesTotal}` : null,
          classesTotal,
        });
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('academics.dashboardTitle')}</h1>
        <p className="text-gray-500 text-sm mt-1">{t('academics.dashboardLede')}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="glass-light rounded-2xl p-6 flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-500">{t('academics.absenceRate')}</p>
            <h3 className="text-2xl font-bold text-gray-900 mt-1">
              {loading ? '…' : stats.absenceRate != null ? `${stats.absenceRate}%` : '—'}
            </h3>
            <p className="text-xs text-gray-400 mt-2">{t('academics.attendanceData')}</p>
          </div>
          <div className="w-12 h-12 bg-red-50 rounded-full flex items-center justify-center text-red-500">
            <UserCheck className="w-6 h-6" />
          </div>
        </div>

        <div className="glass-light rounded-2xl p-6 flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-500">{t('academics.gradesEntered')}</p>
            <h3 className="text-2xl font-bold text-gray-900 mt-1">
              {loading ? '…' : stats.notesPct != null ? `${stats.notesPct}%` : '—'}
            </h3>
            <p className="text-xs text-gray-400 mt-2">{t('academics.activePeriodProgress')}</p>
          </div>
          <div className="w-12 h-12 bg-blue-50 rounded-full flex items-center justify-center text-blue-500">
            <ClipboardList className="w-6 h-6" />
          </div>
        </div>

        <div className="glass-light rounded-2xl p-6 flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-500">{t('academics.reportCardsGenerated')}</p>
            <h3 className="text-2xl font-bold text-gray-900 mt-1">
              {loading ? '…' : stats.bulletins || '0 / 0'}
            </h3>
            <p className="text-xs text-gray-400 mt-2">
              {t('common.classesCount', { count: stats.classesTotal })}
            </p>
          </div>
          <div className="w-12 h-12 bg-secondary/10 rounded-full flex items-center justify-center text-secondary">
            <FileSignature className="w-6 h-6" />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 mt-8">
        <Link to="/academics/attendance" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-primary/10 text-primary rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <UserCheck className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">{t('academics.attendanceTitle')}</h3>
          <p className="text-sm text-gray-500">{t('academics.attendanceCardDesc')}</p>
        </Link>

        <Link to="/academics/grades" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-blue-100 text-blue-600 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <BookOpen className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">{t('academics.gradesTitle')}</h3>
          <p className="text-sm text-gray-500">{t('academics.gradesCardDesc')}</p>
        </Link>

        <Link to="/academics/reports" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-secondary/10 text-secondary rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <FileSignature className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">{t('academics.reportsTitle')}</h3>
          <p className="text-sm text-gray-500">{t('academics.reportsCardDesc')}</p>
        </Link>

        <Link to="/academics/honor-roll" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-amber-50 text-amber-600 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <Award className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">{t('academics.honorRollTitle')}</h3>
          <p className="text-sm text-gray-500">{t('academics.honorRollCardDesc')}</p>
        </Link>

        <Link to="/academics/teacher-performance" className="bg-white border border-gray-200 rounded-2xl p-6 hover:shadow-md hover:border-primary/30 transition-all group">
          <div className="w-12 h-12 bg-indigo-50 text-indigo-600 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            <Trophy className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-gray-900 mb-2">{t('academics.teacherKpiTitle')}</h3>
          <p className="text-sm text-gray-500">{t('academics.teacherKpiCardDesc')}</p>
        </Link>
      </div>
    </div>
  );
};

export default AcademicsDashboard;
