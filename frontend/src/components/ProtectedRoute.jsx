import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const ProtectedRoute = ({ allowedRoles, requireSchool = true }) => {
  const { user, loading, activeSchool, effectiveRole } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const isPlatformAdmin =
    Boolean(user?.is_platform_admin) ||
    Boolean(user?.is_superuser) ||
    user?.role === 'super_admin';

  if (
    requireSchool &&
    !isPlatformAdmin &&
    !activeSchool &&
    location.pathname !== '/select-school'
  ) {
    return <Navigate to="/select-school" replace />;
  }

  if (allowedRoles) {
    // Créateur / ops plateforme : accès total (école + console)
    if (isPlatformAdmin) {
      return <Outlet />;
    }
    const roleOk = effectiveRole && allowedRoles.includes(effectiveRole);
    if (!roleOk) {
      return <Navigate to="/unauthorized" replace />;
    }
  }

  return <Outlet />;
};

export default ProtectedRoute;
