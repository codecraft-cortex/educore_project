"""
Gescole – Permissions personnalisées
"""
from rest_framework.permissions import BasePermission


def is_platform_staff(user):
    """Super admin Gescole : accès transversal à toutes les écoles."""
    return bool(user.is_superuser or user.role == 'super_admin')


class IsSameSchool(BasePermission):
    """
    Vérifie que l'utilisateur authentifié appartient bien à l'école du tenant
    résolu par TenantMiddleware (sous-domaine). Sans ce contrôle, un jeton émis
    pour l'école A resterait valable sur le sous-domaine de l'école B.
    """
    message = "Accès refusé : vous n'appartenez pas à cette école."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if is_platform_staff(user):
            return True
        school = getattr(request, 'school', None)
        return school is not None and user.school_id == school.id


class TenantRolePermission(IsSameSchool):
    """Base des permissions de rôle : même école + rôle autorisé."""
    allowed_roles = ()

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return (
            is_platform_staff(request.user) or
            request.user.role in self.allowed_roles
        )


class IsSchoolAdmin(TenantRolePermission):
    message = "Accès refusé : droits administrateur requis."
    allowed_roles = ('admin', 'super_admin')


class IsAccountant(TenantRolePermission):
    message = "Accès refusé : droits comptable requis."
    allowed_roles = ('admin', 'super_admin', 'accountant')


class IsTeacherOrAbove(TenantRolePermission):
    message = "Accès refusé : droits enseignant requis."
    allowed_roles = ('admin', 'super_admin', 'accountant', 'teacher')
