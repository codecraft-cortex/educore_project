import React from 'react';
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
import Demo from './pages/marketing/Demo';
import References from './pages/marketing/References';
import Register from './pages/Register';
import PaymentCallback from './pages/PaymentCallback';
import Dashboard from './pages/Dashboard';
import NotFound from './pages/NotFound';
import Unauthorized from './pages/Unauthorized';
import StudentsList from './pages/students/StudentsList';
import StudentForm from './pages/students/StudentForm';
import StudentDetail from './pages/students/StudentDetail';
import FinanceDashboard from './pages/finances/FinanceDashboard';
import PaymentForm from './pages/finances/PaymentForm';
import ReceiptVerification from './pages/finances/ReceiptVerification';
import ClassesList from './pages/academics/ClassesList';
import AcademicsDashboard from './pages/academics/AcademicsDashboard';
import AttendanceTracking from './pages/academics/AttendanceTracking';
import GradesEntry from './pages/academics/GradesEntry';
import ReportCards from './pages/academics/ReportCards';
import HonorRoll from './pages/academics/HonorRoll';
import ExamsDashboard from './pages/exams/ExamsDashboard';
import ExamCalendar from './pages/exams/ExamCalendar';
import HRDashboard from './pages/hr/HRDashboard';
import SubjectsHub from './pages/subjects/SubjectsHub';
import StockDashboard from './pages/stock/StockDashboard';
import Settings from './pages/settings/Settings';
import SettingsAdvanced from './pages/settings/SettingsAdvanced';
import NetworkBanner from './components/NetworkBanner';
import OfflinePwaRedirect from './components/OfflinePwaRedirect';
import SuperAdminHome from './pages/superadmin/SuperAdminHome';
import SuperAdminSchools from './pages/superadmin/SuperAdminSchools';
import SuperAdminSubscriptions from './pages/superadmin/SuperAdminSubscriptions';
import SuperAdminUsers from './pages/superadmin/SuperAdminUsers';
import SuperAdminTransactions from './pages/superadmin/SuperAdminTransactions';
import SuperAdminRevenues from './pages/superadmin/SuperAdminRevenues';
import SuperAdminReports from './pages/superadmin/SuperAdminReports';
import SuperAdminBackups from './pages/superadmin/SuperAdminBackups';
import SuperAdminTickets from './pages/superadmin/SuperAdminTickets';
import SuperAdminPasswordResets from './pages/superadmin/SuperAdminPasswordResets';
import SuperAdminSettings from './pages/superadmin/SuperAdminSettings';

import PortalLayout from './layouts/PortalLayout';
import PortalDashboard from './pages/portal/PortalDashboard';
import PortalGrades from './pages/portal/PortalGrades';
import PortalAttendance from './pages/portal/PortalAttendance';
import PortalPayments from './pages/portal/PortalPayments';
import PortalBulletins from './pages/portal/PortalBulletins';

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

function App() {
  return (
    <UiScaleProvider>
      <AuthProvider>
        <Router>
        <NetworkBanner />
        <OfflinePwaRedirect />
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/demo" element={<Demo />} />
          <Route path="/references" element={<References />} />
          <Route path="/login" element={<Login />} />
          <Route path="/login/platform" element={<PlatformLogin />} />
          <Route path="/superadmin/login" element={<PlatformLogin />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/register" element={<Register />} />
          <Route path="/payment/callback" element={<PaymentCallback />} />
          <Route path="/verify" element={<ReceiptVerification />} />
          <Route path="/verify/:id" element={<ReceiptVerification />} />
          <Route path="/unauthorized" element={<Unauthorized />} />

          {/* Portail élève / parent */}
          <Route element={<ProtectedRoute allowedRoles={PORTAL} />}>
            <Route element={<PortalLayout />}>
              <Route path="/portal" element={<PortalDashboard />} />
              <Route path="/portal/grades" element={<PortalGrades />} />
              <Route path="/portal/attendance" element={<PortalAttendance />} />
              <Route path="/portal/payments" element={<PortalPayments />} />
              <Route path="/portal/bulletins" element={<PortalBulletins />} />
            </Route>
          </Route>

          <Route element={<ProtectedRoute requireSchool={false} />}>
            <Route path="/select-school" element={<SelectSchool />} />
          </Route>

          {/* École — personnel */}
          <Route element={<ProtectedRoute allowedRoles={STAFF} />}>
            <Route element={<MainLayout />}>
              <Route path="/dashboard" element={<Dashboard />} />

              {/* Élèves — lecture + export pour enseignant ; écriture admin/comptable */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.students} />}>
                <Route path="/students" element={<StudentsList />} />
                <Route path="/students/:id" element={<StudentDetail />} />
              </Route>
              <Route element={<ProtectedRoute allowedRoles={ROLES.studentsManage} />}>
                <Route path="/students/new" element={<StudentForm />} />
                <Route path="/students/:id/edit" element={<StudentForm />} />
              </Route>

              {/* Académique — lecture (readonly) ou enseignant+ */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.academicRead} />}>
                <Route path="/academics" element={<AcademicsDashboard />} />
              </Route>
              <Route element={<ProtectedRoute allowedRoles={ROLES.academic} />}>
                <Route path="/academics/grades" element={<GradesEntry />} />
                <Route path="/academics/reports" element={<ReportCards />} />
                <Route path="/academics/honor-roll" element={<HonorRoll />} />
                <Route path="/subjects" element={<SubjectsHub />} />
                <Route path="/exams" element={<ExamsDashboard />} />
                <Route path="/exams/timetable" element={<ExamCalendar />} />
              </Route>

              {/* Classes + présences — enseignant, surveillant, admin */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.attendance} />}>
                <Route path="/classes" element={<ClassesList />} />
                <Route path="/academics/attendance" element={<AttendanceTracking />} />
              </Route>

              {/* Finances (lecture) & stocks — comptable et admin */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.accountantPlus} />}>
                <Route path="/finances" element={<FinanceDashboard />} />
                <Route path="/finances/verify" element={<ReceiptVerification />} />
                <Route path="/stock" element={<StockDashboard />} />
              </Route>

              {/* Enregistrement paiement — admin FULL ACCESS uniquement */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.financeWrite} />}>
                <Route path="/finances/new" element={<PaymentForm />} />
              </Route>

              {/* RH — lecture comptable + admin ; écriture admin côté API */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.hr} />}>
                <Route path="/hr" element={<HRDashboard />} />
              </Route>

              {/* Paramètres — admin école */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.adminPlus} />}>
                <Route path="/settings" element={<Settings />} />
                <Route path="/settings/advanced" element={<SettingsAdvanced />} />
              </Route>
            </Route>
          </Route>

          {/* Super admin plateforme — pas d'école requise */}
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
              <Route path="/superadmin/reports" element={<SuperAdminReports />} />
              <Route path="/superadmin/backups" element={<SuperAdminBackups />} />
              <Route path="/superadmin/tickets" element={<SuperAdminTickets />} />
              <Route path="/superadmin/password-resets" element={<SuperAdminPasswordResets />} />
              <Route path="/superadmin/settings" element={<SuperAdminSettings />} />
            </Route>
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
      </Router>
      </AuthProvider>
    </UiScaleProvider>
  );
}

export default App;
