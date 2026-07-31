"""
EduCore – Permission Super Admin uniquement
"""
from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):
    """Réservé au super administrateur EduCore (pas aux admins des écoles)."""
    message = "Accès refusé : droits super administrateur EduCore requis."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            (request.user.is_superuser or request.user.role == 'super_admin')
        )
