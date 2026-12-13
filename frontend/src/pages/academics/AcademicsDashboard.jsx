import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { BookOpen, UserCheck, FileSignature, ClipboardList, Award, Trophy, ArrowUpRight } from 'lucide-react';
import { fetchAttendanceStats } from '../../services/dashboardService';
import { fetchAcademicsStats } from '../../services/academicService';
import { KpiTile, Panel } from '../../components/dashboard/DashKit';

/* Raccourci de module — même grammaire que les panneaux (filet tonal,
   aurora au coin, lift au survol) pour ne pas vivre à côté du reste. */
const ModuleTile = ({ to, tone, icon: Icon, title, desc }) => (
  <Link to={to} className="mod-tile" style={{ '--mod-tone': tone }}>
    <span className="mod-tile-icon" aria-hidden="true">
      <Icon size={20} strokeWidth={2} />
    </span>
    <span className="mod-tile-body">
      <span className="mod-tile-title">{title}</span>
      <span className="mod-tile-desc">{desc}</span>
    </span>
    <ArrowUpRight className="mod-tile-arrow" size={16} aria-hidden="true" />
  </Link>
);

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

  const modules = [
    { to: '/academics/attendance', tone: '#2563EB', icon: UserCheck, title: t('academics.attendanceTitle'), desc: t('academics.attendanceCardDesc') },
    { to: '/academics/grades', tone: '#6366F1', icon: BookOpen, title: t('academics.gradesTitle'), desc: t('academics.gradesCardDesc') },
    { to: '/academics/reports', tone: '#10B981', icon: FileSignature, title: t('academics.reportsTitle'), desc: t('academics.reportsCardDesc') },
    { to: '/academics/honor-roll', tone: '#F59E0B', icon: Award, title: t('academics.honorRollTitle'), desc: t('academics.honorRollCardDesc') },
    { to: '/academics/teacher-performance', tone: '#8B5CF6', icon: Trophy, title: t('academics.teacherKpiTitle'), desc: t('academics.teacherKpiCardDesc') },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('academics.dashboardTitle')}</h1>
        <p className="text-gray-500 text-sm mt-1">{t('academics.dashboardLede')}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <KpiTile
          tone="#EF4444"
          icon={<UserCheck size={22} />}
          loading={loading}
          delay={0}
          label={t('academics.absenceRate')}
          value={stats.absenceRate != null ? `${stats.absenceRate}%` : '—'}
          sub={t('academics.attendanceData')}
          subTone="#94A3B8"
        />

        <KpiTile
          tone="#2563EB"
          icon={<ClipboardList size={22} />}
          loading={loading}
          delay={0.07}
          label={t('academics.gradesEntered')}
          value={stats.notesPct != null ? `${stats.notesPct}%` : '—'}
          sub={t('academics.activePeriodProgress')}
          subTone="#94A3B8"
        />

        <KpiTile
          tone="#10B981"
          icon={<FileSignature size={22} />}
          loading={loading}
          delay={0.14}
          label={t('academics.reportCardsGenerated')}
          value={stats.bulletins || '0 / 0'}
          sub={t('common.classesCount', { count: stats.classesTotal })}
          subTone="#94A3B8"
        />
      </div>

      <Panel
        tone="#2563EB"
        eyebrow={t('academics.modulesEyebrow')}
        title={t('academics.modulesTitle')}
        subtitle={t('academics.modulesLede')}
        bodyClassName="dp-body--flush"
        delay={0.2}
      >
        <div className="mod-grid">
          {modules.map((m) => <ModuleTile key={m.to} {...m} />)}
        </div>
      </Panel>
    </div>
  );
};

export default AcademicsDashboard;
