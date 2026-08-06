import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import {
  Users, Building2, BookOpen, ClipboardCheck,
  AlertTriangle, RefreshCw, ChevronRight, GraduationCap,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { fetchDashboard, fetchSchoolProfile } from '../services/dashboardService';
import { displayFirstName } from '../utils/userDisplay';
import { getDaypartGreeting } from '../utils/greeting';
import TeacherHoursPanel from '../components/TeacherHoursPanel';
import './Dashboard.css';

function WavingHandIcon({ size = 34, className = '' }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M10.2 14.2V8.6a1.85 1.85 0 0 1 3.7 0v4.4"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M13.9 12.8V6.4a1.85 1.85 0 0 1 3.7 0v7.2"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M17.6 13.6V7.5a1.85 1.85 0 1 1 3.7 0v8.1"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M21.3 15.4v-3.2a1.85 1.85 0 1 1 3.7 0v7.6c0 3.8-2.7 6.8-6.4 6.8h-2.1c-2.1 0-4.1-.9-5.5-2.5l-5.2-5.9a2.15 2.15 0 0 1 3.2-2.9l2.4 2.6V14.2"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

const KpiCard = ({ icon, iconBg, label, value, sub, loading, delay = 0 }) => (
  <motion.div
    className="kpi-card"
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.45, ease: [0.23, 1, 0.32, 1], delay }}
  >
    <div className="kpi-icon" style={{ background: iconBg }}>{icon}</div>
    <div className="kpi-body">
      <span className="kpi-label">{label}</span>
      {loading ? (
        <div className="skeleton" style={{ width: '60%', height: 28, borderRadius: 8 }} />
      ) : (
        <span className="kpi-value">{value}</span>
      )}
      {sub ? <span className="kpi-sub">{sub}</span> : null}
    </div>
  </motion.div>
);

export default function TeacherDashboard() {
  const { t } = useTranslation();
  const { user, effectiveRole } = useAuth();
  const isSurveillant = effectiveRole === 'surveillant';
  const [dash, setDash] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modePaie, setModePaie] = useState('fixe');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [data, school] = await Promise.all([
        fetchDashboard(),
        fetchSchoolProfile().catch(() => null),
      ]);
      setDash(data);
      if (school?.mode_paie) setModePaie(school.mode_paie);
    } catch {
      setError(t('errors.loadFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    load();
  }, [load]);

  const greetingText = getDaypartGreeting(t);
  const firstName = displayFirstName(user, t('nav.userFallback'));

  const classes = dash?.mes_classes || [];
  const matieres = dash?.mes_matieres || [];
  const presences = dash?.presences_aujourd_hui || [];
  const notes = dash?.notes_recentes || [];
  const totalStudents = classes.reduce((sum, c) => sum + (c.nb_eleves || 0), 0);
  const callsDone = presences.filter((p) => p.appel_fait).length;

  return (
    <div className="db-root">
      <div className="db-topbar">
        <div className="db-greeting">
          <h1>
            <WavingHandIcon className="db-greeting-icon" size={34} />
            <span>
              {greetingText}, <strong>{firstName}</strong>
            </span>
          </h1>
          <p>{t('teacherDashboard.subtitle')}</p>
        </div>
        <div className="db-topbar-actions">
          <Link to="/academics/attendance" className="db-btn-primary">
            <ClipboardCheck size={16} />
            {t('teacherDashboard.ctaAttendance')}
          </Link>
          {!isSurveillant ? (
            <Link to="/academics/grades" className="db-btn-primary" style={{ background: '#0f766e' }}>
              <GraduationCap size={16} />
              {t('teacherDashboard.ctaGrades')}
            </Link>
          ) : null}
        </div>
      </div>

      {error ? (
        <div className="db-error-banner">
          <AlertTriangle size={16} />
          <span>{error}</span>
          <button type="button" onClick={load} className="db-retry-btn">
            <RefreshCw size={14} /> {t('common.retry')}
          </button>
        </div>
      ) : null}

      <div className="db-kpi-grid">
        <KpiCard
          icon={<Building2 size={22} color="#fff" />}
          iconBg="#4F46E5"
          label={t('teacherDashboard.kpiClasses')}
          value={classes.length}
          sub={t('teacherDashboard.kpiClassesSub')}
          loading={loading}
          delay={0}
        />
        <KpiCard
          icon={<Users size={22} color="#fff" />}
          iconBg="#2563EB"
          label={t('teacherDashboard.kpiStudents')}
          value={totalStudents}
          sub={t('teacherDashboard.kpiStudentsSub')}
          loading={loading}
          delay={0.05}
        />
        <KpiCard
          icon={<BookOpen size={22} color="#fff" />}
          iconBg="#0D9488"
          label={t('teacherDashboard.kpiSubjects')}
          value={matieres.length}
          sub={t('teacherDashboard.kpiSubjectsSub')}
          loading={loading}
          delay={0.1}
        />
        <KpiCard
          icon={<ClipboardCheck size={22} color="#fff" />}
          iconBg="#EA580C"
          label={t('teacherDashboard.kpiAttendance')}
          value={`${callsDone}/${presences.length || 0}`}
          sub={t('teacherDashboard.kpiAttendanceSub')}
          loading={loading}
          delay={0.15}
        />
      </div>

      <div className="db-panels" style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 20 }}>
        <motion.section
          className="db-panel"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <div className="db-panel-head">
            <h2>{t('teacherDashboard.myClasses')}</h2>
            <Link to="/classes" className="db-panel-link">
              {t('common.viewAll')} <ChevronRight size={14} />
            </Link>
          </div>
          {!loading && classes.length === 0 ? (
            <p className="db-empty">{t('teacherDashboard.noClasses')}</p>
          ) : (
            <ul className="db-list">
              {(loading ? Array.from({ length: 3 }) : classes).map((c, i) => (
                <li key={c?.id || i} className="db-list-item">
                  {loading ? (
                    <div className="skeleton" style={{ height: 40, borderRadius: 8 }} />
                  ) : (
                    <>
                      <div>
                        <strong>{c.nom}</strong>
                        <p>{t('teacherDashboard.studentsInClass', { count: c.nb_eleves || 0 })}</p>
                      </div>
                      <Link to="/students" className="db-chip">
                        {t('nav.students')}
                      </Link>
                    </>
                  )}
                </li>
              ))}
            </ul>
          )}
        </motion.section>

        <motion.section
          className="db-panel"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.05 }}
        >
          <div className="db-panel-head">
            <h2>{t('teacherDashboard.attendanceToday')}</h2>
            <Link to="/academics/attendance" className="db-panel-link">
              {t('common.viewAll')} <ChevronRight size={14} />
            </Link>
          </div>
          {!loading && presences.length === 0 ? (
            <p className="db-empty">{t('teacherDashboard.noAttendance')}</p>
          ) : (
            <ul className="db-list">
              {(loading ? Array.from({ length: 3 }) : presences).map((p, i) => (
                <li key={p?.classe_id || i} className="db-list-item">
                  {loading ? (
                    <div className="skeleton" style={{ height: 40, borderRadius: 8 }} />
                  ) : (
                    <>
                      <div>
                        <strong>{p.classe}</strong>
                        <p>
                          {p.appel_fait
                            ? t('teacherDashboard.callDone', {
                              rate: p.taux_presence != null ? `${Math.round(p.taux_presence)}%` : '—',
                            })
                            : t('teacherDashboard.callPending')}
                        </p>
                      </div>
                      <span className={`db-chip${p.appel_fait ? ' is-ok' : ''}`}>
                        {p.appel_fait ? t('teacherDashboard.done') : t('teacherDashboard.todo')}
                      </span>
                    </>
                  )}
                </li>
              ))}
            </ul>
          )}
        </motion.section>
      </div>

      {!isSurveillant && modePaie === 'horaire' ? (
        <motion.section
          className="db-panel"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.08 }}
        >
          <TeacherHoursPanel mode="teacher" canWrite={false} />
        </motion.section>
      ) : null}

      {!isSurveillant ? (
        <motion.section
          className="db-panel"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.1 }}
        >
          <div className="db-panel-head">
            <h2>{t('teacherDashboard.recentGrades')}</h2>
            <Link to="/academics/grades" className="db-panel-link">
              {t('common.viewAll')} <ChevronRight size={14} />
            </Link>
          </div>
          {!loading && notes.length === 0 ? (
            <p className="db-empty">{t('teacherDashboard.noGrades')}</p>
          ) : (
            <ul className="db-list">
              {(loading ? Array.from({ length: 4 }) : notes).map((n, i) => (
                <li key={i} className="db-list-item">
                  {loading ? (
                    <div className="skeleton" style={{ height: 36, borderRadius: 8 }} />
                  ) : (
                    <>
                      <div>
                        <strong>
                          {n.student__prenom} {n.student__nom}
                        </strong>
                        <p>
                          {n.matiere__nom} · {n.periode__nom}
                        </p>
                      </div>
                      <span className="db-chip">
                        {n.note}/{n.note_max}
                      </span>
                    </>
                  )}
                </li>
              ))}
            </ul>
          )}
        </motion.section>
      ) : null}
    </div>
  );
}
