import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import MainLayout from './layouts/MainLayout';
import SuperAdminLayout from './layouts/SuperAdminLayout';
import Login from './pages/Login';
import SelectSchool from './pages/SelectSchool';
import Landing from './pages/Landing';
import Register from './pages/Register';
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
import ExamsDashboard from './pages/exams/ExamsDashboard';
import ExamCalendar from './pages/exams/ExamCalendar';
import HRDashboard from './pages/hr/HRDashboard';
import StockDashboard from './pages/stock/StockDashboard';
import Settings from './pages/settings/Settings';
import SettingsAdvanced from './pages/settings/SettingsAdvanced';
import NetworkBanner from './components/NetworkBanner';
import SuperAdminHome from './pages/superadmin/SuperAdminHome';
import SuperAdminSchools from './pages/superadmin/SuperAdminSchools';
import SuperAdminSubscriptions from './pages/superadmin/SuperAdminSubscriptions';
import SuperAdminUsers from './pages/superadmin/SuperAdminUsers';
import SuperAdminTransactions from './pages/superadmin/SuperAdminTransactions';
import SuperAdminRevenues from './pages/superadmin/SuperAdminRevenues';
import SuperAdminReports from './pages/superadmin/SuperAdminReports';
import SuperAdminBackups from './pages/superadmin/SuperAdminBackups';
import SuperAdminTickets from './pages/superadmin/SuperAdminTickets';
import SuperAdminSettings from './pages/superadmin/SuperAdminSettings';

/** Aligné sur les permissions backend (rôle école JWT) */
const ROLES = {
  /** Élèves — enseignant, comptable (paiements), admin */
  students: ['admin', 'accountant', 'teacher', 'super_admin'],
  /** Classes / pédagogie / examens — enseignant + admin */
  academic: ['admin', 'teacher', 'super_admin'],
  accountantPlus: ['admin', 'accountant', 'super_admin'],
  adminPlus: ['admin', 'super_admin'],
  superAdmin: ['super_admin'],
};

function App() {
  return (
    <AuthProvider>
      <NetworkBanner />
      <Router>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/verify/:id" element={<ReceiptVerification />} />
          <Route path="/unauthorized" element={<Unauthorized />} />

          <Route element={<ProtectedRoute requireSchool={false} />}>
            <Route path="/select-school" element={<SelectSchool />} />
          </Route>

          {/* École — tout utilisateur authentifié */}
          <Route element={<ProtectedRoute />}>
            <Route element={<MainLayout />}>
              <Route path="/dashboard" element={<Dashboard />} />

              {/* Élèves — enseignant, comptable, admin */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.students} />}>
                <Route path="/students" element={<StudentsList />} />
                <Route path="/students/new" element={<StudentForm />} />
                <Route path="/students/:id" element={<StudentDetail />} />
                <Route path="/students/:id/edit" element={<StudentForm />} />
              </Route>

              {/* Académique — enseignant et admin */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.academic} />}>
                <Route path="/classes" element={<ClassesList />} />
                <Route path="/academics" element={<AcademicsDashboard />} />
                <Route path="/academics/attendance" element={<AttendanceTracking />} />
                <Route path="/academics/grades" element={<GradesEntry />} />
                <Route path="/academics/reports" element={<ReportCards />} />
                <Route path="/exams" element={<ExamsDashboard />} />
                <Route path="/exams/timetable" element={<ExamCalendar />} />
              </Route>

              {/* Finances & stocks — comptable et au-dessus */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.accountantPlus} />}>
                <Route path="/finances" element={<FinanceDashboard />} />
                <Route path="/finances/new" element={<PaymentForm />} />
                <Route path="/stock" element={<StockDashboard />} />
              </Route>

              {/* RH & paramètres — admin école */}
              <Route element={<ProtectedRoute allowedRoles={ROLES.adminPlus} />}>
                <Route path="/hr" element={<HRDashboard />} />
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
              <Route path="/superadmin/settings" element={<SuperAdminSettings />} />
            </Route>
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;
