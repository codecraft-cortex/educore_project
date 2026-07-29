import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import MainLayout from './layouts/MainLayout';
import SuperAdminLayout from './layouts/SuperAdminLayout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import NotFound from './pages/NotFound';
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

// Super Admin pages
import SuperAdminHome from './pages/superadmin/SuperAdminHome';

function App() {
  return (
    <AuthProvider>
      <NetworkBanner />
      <Router>
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/verify/:id" element={<ReceiptVerification />} />
          
          {/* ── School Admin Routes (MainLayout blanc) ── */}
          <Route element={<ProtectedRoute />}>
            <Route element={<MainLayout />}>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<Dashboard />} />
              
              {/* Classes */}
              <Route path="/classes" element={<ClassesList />} />
              
              {/* Élèves */}
              <Route path="/students" element={<StudentsList />} />
              <Route path="/students/new" element={<StudentForm />} />
              <Route path="/students/:id" element={<StudentDetail />} />
              <Route path="/students/:id/edit" element={<StudentForm />} />
              
              {/* Finances */}
              <Route path="/finances" element={<FinanceDashboard />} />
              <Route path="/finances/new" element={<PaymentForm />} />
              
              {/* Pédagogie */}
              <Route path="/academics" element={<AcademicsDashboard />} />
              <Route path="/academics/attendance" element={<AttendanceTracking />} />
              <Route path="/academics/grades" element={<GradesEntry />} />
              <Route path="/academics/reports" element={<ReportCards />} />
              
              {/* Examens */}
              <Route path="/exams" element={<ExamsDashboard />} />
              <Route path="/exams/timetable" element={<ExamCalendar />} />
              
              {/* RH & Stocks */}
              <Route path="/hr" element={<HRDashboard />} />
              <Route path="/stock" element={<StockDashboard />} />
              
              {/* Paramètres */}
              <Route path="/settings" element={<Settings />} />
              <Route path="/settings/advanced" element={<SettingsAdvanced />} />
            </Route>

            {/* ── Super Admin Routes (SuperAdminLayout sombre) ── */}
            <Route element={<SuperAdminLayout />}>
              <Route path="/superadmin" element={<SuperAdminHome />} />
              <Route path="/superadmin/schools" element={<SuperAdminHome />} />
              <Route path="/superadmin/subscriptions" element={<SuperAdminHome />} />
              <Route path="/superadmin/users" element={<SuperAdminHome />} />
              <Route path="/superadmin/transactions" element={<SuperAdminHome />} />
              <Route path="/superadmin/revenues" element={<SuperAdminHome />} />
              <Route path="/superadmin/reports" element={<SuperAdminHome />} />
              <Route path="/superadmin/backups" element={<SuperAdminHome />} />
              <Route path="/superadmin/tickets" element={<SuperAdminHome />} />
              <Route path="/superadmin/settings" element={<SuperAdminHome />} />
            </Route>
          </Route>
          
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;
