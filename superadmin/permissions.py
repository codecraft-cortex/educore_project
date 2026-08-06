"""
EduCore – Permission Super Admin uniquement
"""
from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):
    """Réservé au super administrateur EduCore (role=super_admin)."""
    message = "Accès refusé : droits super administrateur EduCore requis."

    def has_permission(self, request, view):
        user = request.user
        return (
            user.is_authenticated
            and getattr(user, 'role', None) == 'super_admin'
        )
