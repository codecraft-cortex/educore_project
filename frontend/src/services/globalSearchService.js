import { fetchStudents } from './studentService';
import { fetchClassesList } from './classesService';
import { fetchTransactions, fetchFeeTypes } from './financeService';
import { fetchPersonnel } from './hrService';
import { fetchArticles } from './stockService';
import { fetchExamSessions } from './examsService';
import { fetchSchoolUsers } from './authService';
import { fetchMatieres } from './academicService';

/** Aligné sur MainLayout.navItems / settingsItems */
const STUDENTS = new Set(['admin', 'teacher', 'surveillant', 'readonly']);
const CLASSES = new Set(['admin', 'teacher', 'surveillant']);
const PEDAGOGY = new Set(['admin', 'teacher', 'readonly']);
const FINANCE = new Set(['admin', 'accountant']);
const HR_STOCK = new Set(['admin', 'accountant']);
const MANAGER = new Set(['admin']);

function includesQ(value, q) {
  return String(value || '').toLowerCase().includes(q);
}

function matchAny(q, ...parts) {
  return parts.some((p) => includesQ(p, q));
}

function canAccess(role, allowed) {
  if (!allowed) return true;
  return allowed.has(role);
}

/** Pages / modules — suggestions navigation. */
function searchPages(q, role, t) {
  const pages = [
    { id: 'page-dashboard', label: t('nav.dashboard'), path: '/dashboard', roles: null },
    { id: 'page-students', label: t('nav.students'), path: '/students', roles: STUDENTS },
    { id: 'page-classes', label: t('nav.classes'), path: '/classes', roles: CLASSES },
    { id: 'page-attendance', label: t('nav.attendance'), path: '/academics/attendance', roles: CLASSES },
    { id: 'page-academics', label: t('nav.academics'), path: '/academics', roles: PEDAGOGY },
    { id: 'page-exams', label: t('nav.exams'), path: '/exams', roles: PEDAGOGY },
    { id: 'page-timetable', label: t('nav.timetable'), path: '/timetable', roles: PEDAGOGY },
    { id: 'page-finances', label: t('nav.finances'), path: '/finances', roles: FINANCE },
    { id: 'page-hr', label: t('nav.hr'), path: '/hr', roles: HR_STOCK },
    { id: 'page-stock', label: t('nav.stock'), path: '/stock', roles: HR_STOCK },
    { id: 'page-settings', label: t('nav.settingsGeneral'), path: '/settings', roles: MANAGER },
    { id: 'page-settings-adv', label: t('nav.settingsAdvanced'), path: '/settings/advanced', roles: MANAGER },
  ];

  return pages
    .filter((p) => canAccess(role, p.roles))
    .filter((p) => includesQ(p.label, q) || includesQ(p.path, q))
    .slice(0, 4)
    .map((p) => ({
      key: p.id,
      type: 'page',
      title: p.label,
      subtitle: t('common.searchTypePage'),
      path: p.path,
    }));
}

async function safe(promise) {
  try {
    return await promise;
  } catch {
    return null;
  }
}

/**
 * Recherche globale multi-modules selon le rôle école.
 * @returns {Promise<Array>}
 */
export async function runGlobalSearch(query, { role, t }) {
  const q = (query || '').trim();
  if (q.length < 2) return [];

  const qLower = q.toLowerCase();
  const can = (set) => canAccess(role, set);

  const tasks = [];

  if (can(STUDENTS)) {
    tasks.push(
      safe(fetchStudents({ search: q, pageSize: 6 })).then((data) => {
        const list = data?.results || (Array.isArray(data) ? data : []);
        return list.slice(0, 6).map((s) => ({
          key: `student-${s.id}`,
          type: 'student',
          title: s.nom_complet || `${s.prenom || ''} ${s.nom || ''}`.trim(),
          subtitle: [s.matricule, s.classe_nom || s.classe?.nom].filter(Boolean).join(' · '),
          path: `/students/${s.id}`,
        }));
      }),
    );
  }

  if (can(CLASSES)) {
    tasks.push(
      safe(fetchClassesList({ active: true })).then((data) => {
        const list = Array.isArray(data) ? data : data?.results || [];
        return list
          .filter((c) => matchAny(qLower, c.nom, c.name, c.niveau_nom, c.niveau?.nom))
          .slice(0, 5)
          .map((c) => ({
            key: `class-${c.id}`,
            type: 'class',
            title: c.nom || c.name,
            subtitle: c.niveau_nom || c.niveau?.nom || t('nav.classes'),
            path: '/classes',
          }));
      }),
    );
  }

  if (can(PEDAGOGY)) {
    tasks.push(
      safe(fetchMatieres()).then((data) => {
        const list = Array.isArray(data) ? data : data?.results || [];
        return list
          .filter((m) => matchAny(qLower, m.nom, m.name, m.classe_nom))
          .slice(0, 5)
          .map((m) => ({
            key: `subject-${m.id}`,
            type: 'subject',
            title: m.nom || m.name,
            subtitle: m.classe_nom || t('settings.tabSubjects'),
            path: '/academics/grades',
          }));
      }),
    );
    tasks.push(
      safe(fetchExamSessions()).then((data) => {
        const list = Array.isArray(data) ? data : data?.results || [];
        return list
          .filter((s) => matchAny(qLower, s.nom, s.type_display, s.annee_scolaire))
          .slice(0, 4)
          .map((s) => ({
            key: `exam-${s.id}`,
            type: 'exam',
            title: s.nom,
            subtitle: [s.type_display, s.annee_scolaire].filter(Boolean).join(' · '),
            path: '/exams',
          }));
      }),
    );
  }

  if (can(FINANCE)) {
    tasks.push(
      safe(fetchTransactions({ page: 1, page_size: 40 })).then((data) => {
        const list = data?.results || [];
        return list
          .filter((tx) => matchAny(
            qLower,
            tx.receipt_number,
            tx.student_nom,
            tx.student_matricule,
            tx.fee_type_name,
            tx.motif,
          ))
          .slice(0, 5)
          .map((tx) => ({
            key: `tx-${tx.id}`,
            type: 'finance',
            title: tx.receipt_number || t('nav.finances'),
            subtitle: [tx.student_nom, tx.fee_type_name || tx.motif].filter(Boolean).join(' · '),
            path: '/finances',
          }));
      }),
    );
    tasks.push(
      safe(fetchFeeTypes({ active: true })).then((data) => {
        const list = Array.isArray(data) ? data : data?.results || [];
        return list
          .filter((f) => matchAny(qLower, f.name, f.description))
          .slice(0, 3)
          .map((f) => ({
            key: `fee-${f.id}`,
            type: 'finance',
            title: f.name,
            subtitle: t('finances.feeType'),
            path: '/finances',
          }));
      }),
    );
  }

  if (can(HR_STOCK)) {
    tasks.push(
      safe(fetchPersonnel({ search: q, page_size: 6 })).then((data) => {
        const list = data?.results || (Array.isArray(data) ? data : []);
        return list.slice(0, 5).map((p) => ({
          key: `hr-${p.id}`,
          type: 'hr',
          title: p.nom_complet || `${p.prenom || ''} ${p.nom || ''}`.trim(),
          subtitle: [p.matricule, p.poste || p.type_personnel_display].filter(Boolean).join(' · '),
          path: '/hr',
        }));
      }),
    );
    tasks.push(
      safe(fetchArticles({ search: q, page_size: 6, is_active: true })).then((data) => {
        const list = data?.results || (Array.isArray(data) ? data : []);
        return list.slice(0, 5).map((a) => ({
          key: `stock-${a.id}`,
          type: 'stock',
          title: a.nom,
          subtitle: [a.reference, a.categorie_display].filter(Boolean).join(' · '),
          path: '/stock',
        }));
      }),
    );
  }

  if (can(MANAGER)) {
    tasks.push(
      safe(fetchSchoolUsers()).then((data) => {
        const list = Array.isArray(data) ? data : data?.results || [];
        return list
          .filter((u) => matchAny(
            qLower,
            u.username,
            u.email,
            u.first_name,
            u.last_name,
            u.school_role,
          ))
          .slice(0, 4)
          .map((u) => ({
            key: `user-${u.id}`,
            type: 'user',
            title: [u.first_name, u.last_name].filter(Boolean).join(' ') || u.username,
            subtitle: [u.username, u.school_role || u.role].filter(Boolean).join(' · '),
            path: '/settings?tab=users',
          }));
      }),
    );
  }

  const settled = await Promise.all(tasks);
  const fromApis = settled.flat().filter(Boolean);
  const pages = searchPages(qLower, role, t);

  const merged = [...pages, ...fromApis];
  const seen = new Set();
  return merged.filter((item) => {
    if (!item?.key || seen.has(item.key)) return false;
    seen.add(item.key);
    return true;
  }).slice(0, 18);
}
