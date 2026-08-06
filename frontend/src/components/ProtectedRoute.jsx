import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { isPortalRole } from '../utils/portal';

function roleAllowed(effectiveRole, allowedRoles) {
  if (!effectiveRole || !allowedRoles) return false;
  return allowedRoles.includes(effectiveRole);
}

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
    if (location.pathname.startsWith('/superadmin')) {
      return <Navigate to="/login/platform" replace state={{ from: location }} />;
    }
    return <Navigate to="/login" replace />;
  }

  const isSuperAdmin = user?.role === 'super_admin';

  if (
    requireSchool &&
    !activeSchool &&
    location.pathname !== '/select-school'
  ) {
    // Superadmin sans école → console SA, pas select-school école
    if (isSuperAdmin && allowedRoles?.length === 1 && allowedRoles[0] === 'super_admin') {
      // ok
    } else if (isSuperAdmin && !allowedRoles) {
      return <Navigate to="/superadmin" replace />;
    } else {
      return <Navigate to="/select-school" replace />;
    }
  }

  if (allowedRoles) {
    if (allowedRoles.length === 1 && allowedRoles[0] === 'super_admin') {
      if (!isSuperAdmin) {
        return <Navigate to="/unauthorized" replace />;
      }
      return <Outlet />;
    }
    if (!roleAllowed(effectiveRole, allowedRoles)) {
      if (isPortalRole(effectiveRole)) {
        return <Navigate to="/portal" replace />;
      }
      return <Navigate to="/unauthorized" replace />;
    }
  }

  return <Outlet />;
};

export default ProtectedRoute;
