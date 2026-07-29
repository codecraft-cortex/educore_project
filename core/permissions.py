"""
Gescole – Permissions personnalisées
"""
from rest_framework.permissions import BasePermission


class IsSameSchool(BasePermission):
    message = "Accès refusé : vous n'appartenez pas à cette école."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            hasattr(request, 'school') and
            request.school is not None and
            request.user.school_id == request.school.id
        )


class IsSchoolAdmin(BasePermission):
    message = "Accès refusé : droits administrateur requis."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role in ('admin', 'super_admin')
        )


class IsAccountant(BasePermission):
    message = "Accès refusé : droits comptable requis."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role in ('admin', 'super_admin', 'accountant')
        )


class IsTeacherOrAbove(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role in ('admin', 'super_admin', 'accountant', 'teacher')
        )
