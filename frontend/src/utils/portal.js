/** Rôles portail élève / parent */
export const PORTAL_ROLES = ['student', 'parent'];

export function isPortalRole(role) {
  return PORTAL_ROLES.includes(role);
}

export function homePathForRole(role) {
  return isPortalRole(role) ? '/portal' : '/dashboard';
}
