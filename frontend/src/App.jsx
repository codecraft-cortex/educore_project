import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { UiScaleProvider } from './context/UiScaleContext';
import ProtectedRoute from './components/ProtectedRoute';
import MainLayout from './layouts/MainLayout';
import SuperAdminLayout from './layouts/SuperAdminLayout';
import Login from './pages/Login';
import PlatformLogin from './pages/PlatformLogin';
import ForgotPassword from './pages/ForgotPassword';
import SelectSchool from './pages/SelectSchool';
import Landing from './pages/Landing';
import Register from './pages/Register';
import PaymentCallback from './pages/PaymentCallback';
import PaymentCheckout from './pages/PaymentCheckout';
import NotFound from './pages/NotFound';
import Unauthorized from './pages/Unauthorized';
import NetworkBanner from './components/NetworkBanner';
import OfflinePwaRedirect from './components/OfflinePwaRedirect';
import PortalLayout from './layouts/PortalLayout';
import { PageLoader } from './components/Loading';

const Demo = lazy(() => import('./pages/marketing/Demo'));
const References = lazy(() => import('./pages/marketing/References'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const StudentsList = lazy(() => import('./pages/students/StudentsList'));
const StudentForm = lazy(() => import('./pages/students/StudentForm'));
const StudentDetail = lazy(() => import('./pages/students/StudentDetail'));
const FinanceDashboard = lazy(() => import('./pages/finances/FinanceDashboard'));
const PaymentForm = lazy(() => import('./pages/finances/PaymentForm'));
const ReceiptVerification = lazy(() => import('./pages/finances/ReceiptVerification'));
const ClassesList = lazy(() => import('./pages/academics/ClassesList'));
const AcademicsDashboard = lazy(() => import('./pages/academics/AcademicsDashboard'));
const AttendanceTracking = lazy(() => import('./pages/academics/AttendanceTracking'));
const GradesEntry = lazy(() => import('./pages/academics/GradesEntry'));
const ReportCards = lazy(() => import('./pages/academics/ReportCards'));
const HonorRoll = lazy(() => import('./pages/academics/HonorRoll'));
const TeacherPerformance = lazy(() => import('./pages/academics/TeacherPerformance'));
const ExamsDashboard = lazy(() => import('./pages/exams/ExamsDashboard'));
const ExamCalendar = lazy(() => import('./pages/exams/ExamCalendar'));
const ExamTimetable = lazy(() => import('./pages/exams/ExamTimetable'));
const HRDashboard = lazy(() => import('./pages/hr/HRDashboard'));
const SubjectsHub = lazy(() => import('./pages/subjects/SubjectsHub'));
const StockDashboard = lazy(() => import('./pages/stock/StockDashboard'));
const Settings = lazy(() => import('./pages/settings/Settings'));
const SettingsAdvanced = lazy(() => import('./pages/settings/SettingsAdvanced'));
const SuperAdminHome = lazy(() => import('./pages/superadmin/SuperAdminHome'));
const SuperAdminSchools = lazy(() => import('./pages/superadmin/SuperAdminSchools'));
const SuperAdminSubscriptions = lazy(() => import('./pages/superadmin/SuperAdminSubscriptions'));
const SuperAdminUsers = lazy(() => import('./pages/superadmin/SuperAdminUsers'));
const SuperAdminTransactions = lazy(() => import('./pages/superadmin/SuperAdminTransactions'));
const SuperAdminRevenues = lazy(() => import('./pages/superadmin/SuperAdminRevenues'));
const SuperAdminReports = lazy(() => import('./pages/superadmin/SuperAdminReports'));
const SuperAdminBackups = lazy(() => import('./pages/superadmin/SuperAdminBackups'));
const SuperAdminTickets = lazy(() => import('./pages/superadmin/SuperAdminTickets'));
const SuperAdminPasswordResets = lazy(() => import('./pages/superadmin/SuperAdminPasswordResets'));
const SuperAdminSettings = lazy(() => import('./pages/superadmin/SuperAdminSettings'));
const PortalDashboard = lazy(() => import('./pages/portal/PortalDashboard'));
const PortalGrades = lazy(() => import('./pages/portal/PortalGrades'));
const PortalAttendance = lazy(() => import('./pages/portal/PortalAttendance'));
const PortalPayments = lazy(() => import('./pages/portal/PortalPayments'));
const PortalBulletins = lazy(() => import('./pages/portal/PortalBulletins'));
const PortalArchives = lazy(() => import('./pages/portal/PortalArchives'));
const Archives = lazy(() => import('./pages/students/Archives'));
const AccountingDashboard = lazy(() => import('./pages/accounting/AccountingDashboard'));
const SuperAdminAccounting = lazy(() => import('./pages/superadmin/SuperAdminAccounting'));
const AuditLogs = lazy(() => import('./pages/settings/AuditLogs'));
const Terms = lazy(() => import('./pages/legal/Terms'));
const Privacy = lazy(() => import('./pages/legal/Privacy'));

/** Aligné sur les permissions backend (rôle école JWT) */
const MANAGER = ['admin'];
const PORTAL = ['student', 'parent'];
const STAFF = ['admin', 'accountant', 'teacher', 'surveillant', 'readonly'];
const ROLES = {
  students: [...MANAGER, 'teacher', 'surveillant', 'readonly'],
  studentsManage: [...MANAGER],
  academic: [...MANAGER, 'teacher'],
  academicRead: [...MANAGER, 'teacher', 'readonly'],
  attendance: [...MANAGER, 'teacher', 'surveillant'],
  accountantPlus: [...MANAGER, 'accountant'],
  financeWrite: [...MANAGER],
  hr: [...MANAGER, 'accountant'],
  adminPlus: [...MANAGER],
  superAdmin: ['super_admin'],
};

const PageFallback = <PageLoader />;

function App() {
  return (
    <UiScaleProvider>
      <AuthProvider>
        <Router>
        <NetworkBanner />
        <OfflinePwaRedirect />
        <Suspense fallback={PageFallback}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/demo" element={<Demo />} />
          <Route path="/references" element={<References />} />
          <Route path="/terms" element={<Terms />} />
          <Route path="/privacy" element={<Privacy />} />
          <Route path="/login" element={<Login />} />
          <Route path="/login/platform" element={<PlatformLogin />} />
          <Route path="/superadmin/login" element={<PlatformLogin />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/register" element={<Register />} />
          <Route path="/payment/checkout" element={<PaymentCheckout />} />
          <Route path="/payment/callback" element={<PaymentCallback />} />
          <Route path="/verify" element={<ReceiptVerification />} />
          <Route path="/verify/:id" element={<ReceiptVerification />} />
          <Route path="/unauthorized" element={<Unauthorized />} />

          <Route element={<ProtectedRoute allowedRoles={PORTAL} />}>
            <Route element={<PortalLayout />}>
              <Route path="/portal" element={<PortalDashboard />} />
              <Route path="/portal/grades" element={<PortalGrades />} />
              <Route path="/portal/attendance" element={<PortalAttendance />} />
              <Route path="/portal/payments" element={<PortalPayments />} />
              <Route path="/portal/bulletins" element={<PortalBulletins />} />
              <Route path="/portal/archives" element={<PortalArchives />} />
            </Route>
          </Route>

          <Route element={<ProtectedRoute requireSchool={false} />}>
            <Route path="/select-school" element={<SelectSchool />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={STAFF} />}>
            <Route element={<MainLayout />}>
              <Route path="/dashboard" element={<Dashboard />} />

              <Route element={<ProtectedRoute allowedRoles={ROLES.students} />}>
                <Route path="/students" element={<StudentsList />} />
                <Route path="/students/:id" element={<StudentDetail />} />
              </Route>
              <Route element={<ProtectedRoute allowedRoles={ROLES.students} />}>
                <Route path="/archives" element={<Archives />} />
              </Route>
              <Route element={<ProtectedRoute allowedRoles={ROLES.studentsManage} />}>
                <Route path="/students/new" element={<StudentForm />} />
                <Route path="/students/:id/edit" element={<StudentForm />} />
              </Route>

              <Route element={<ProtectedRoute allowedRoles={ROLES.academicRead} />}>
                <Route path="/academics" element={<AcademicsDashboard />} />
              </Route>
              <Route element={<ProtectedRoute allowedRoles={ROLES.academic} />}>
                <Route path="/academics/grades" element={<GradesEntry />} />
                <Route path="/academics/reports" element={<ReportCards />} />
                <Route path="/academics/honor-roll" element={<HonorRoll />} />
                <Route path="/academics/teacher-performance" element={<TeacherPerformance />} />
                <Route path="/subjects" element={<SubjectsHub />} />
                <Route path="/timetable" element={<ExamCalendar />} />
                <Route path="/exams" element={<ExamsDashboard />} />
                <Route path="/exams/timetable" element={<ExamTimetable />} />
              </Route>

              <Route element={<ProtectedRoute allowedRoles={ROLES.attendance} />}>
                <Route path="/classes" element={<ClassesList />} />
                <Route path="/academics/attendance" element={<AttendanceTracking />} />
              </Route>

              <Route element={<ProtectedRoute allowedRoles={ROLES.accountantPlus} />}>
                <Route path="/finances" element={<FinanceDashboard />} />
                <Route path="/finances/verify" element={<ReceiptVerification />} />
                <Route path="/stock" element={<StockDashboard />} />
                <Route path="/accounting" element={<AccountingDashboard />} />
              </Route>

              <Route element={<ProtectedRoute allowedRoles={ROLES.financeWrite} />}>
                <Route path="/finances/new" element={<PaymentForm />} />
              </Route>

              <Route element={<ProtectedRoute allowedRoles={ROLES.hr} />}>
                <Route path="/hr" element={<HRDashboard />} />
              </Route>

              <Route element={<ProtectedRoute allowedRoles={ROLES.adminPlus} />}>
                <Route path="/settings" element={<Settings />} />
                <Route path="/settings/advanced" element={<SettingsAdvanced />} />
                <Route path="/settings/audit" element={<AuditLogs />} />
              </Route>
            </Route>
          </Route>

          <Route
            element={
              <ProtectedRoute allowedRoles={ROLES.superAdmin} requireSchool={false} />
            }
          >
            <Route element={<SuperAdminLayout />}>
              <Route path="/superadmin" element={<SuperAdminHome />} />
              <Route path="/superadmin/schools" element={<SuperAdminSchools />} />
              <Route path="/superadmin/subscriptions" element={<SuperAdminSubscriptions />} />
              <Route path="/superadmin/users" element={<SuperAdminUsers />} />
              <Route path="/superadmin/transactions" element={<SuperAdminTransactions />} />
              <Route path="/superadmin/revenues" element={<SuperAdminRevenues />} />
              <Route path="/superadmin/accounting" element={<SuperAdminAccounting />} />
              <Route path="/superadmin/reports" element={<SuperAdminReports />} />
              <Route path="/superadmin/backups" element={<SuperAdminBackups />} />
              <Route path="/superadmin/tickets" element={<SuperAdminTickets />} />
              <Route path="/superadmin/password-resets" element={<SuperAdminPasswordResets />} />
              <Route path="/superadmin/settings" element={<SuperAdminSettings />} />
            </Route>
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
        </Suspense>
      </Router>
      </AuthProvider>
    </UiScaleProvider>
  );
}

export default App;
