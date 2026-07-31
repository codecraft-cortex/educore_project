"""
EduCore – Permissions personnalisées
Rôles école lus depuis request.active_role (JWT), pas CustomUser.role.
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS, IsAuthenticated


def _is_platform_admin(user):
    """Super utilisateur plateforme (cross-tenant support)."""
    return bool(
        getattr(user, 'is_superuser', False)
        or getattr(user, 'role', None) == 'super_admin'
        or getattr(user, 'is_platform_admin', False)
    )


def active_role(request):
    """Rôle école actif (claim JWT), éventuellement None."""
    return getattr(request, 'active_role', None)


def user_belongs_to_request_school(user, request):
    """
    True si l'utilisateur peut opérer sur le tenant attaché à la requête.
    Les super_admin plateforme peuvent accéder à n'importe quelle école
    lorsqu'un school_id est présent dans le JWT.
    """
    school = getattr(request, 'school', None)
    if school is None:
        return False
    if _is_platform_admin(user):
        return True
    from accounts.models import UserSchool
    return UserSchool.objects.filter(
        user=user, school=school, is_active=True,
    ).exists()


def _role_allowed(request, user, allowed_roles):
    """
    Les super_admin / is_superuser plateforme ont accès cross-tenant complet.
    Sinon le rôle école JWT (active_role) s'applique.
    """
    if _is_platform_admin(user):
        return True
    role = active_role(request)
    if role is not None:
        return role in allowed_roles
    return False


class IsSameSchool(BasePermission):
    message = "Accès refusé : vous n'appartenez pas à cette école."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and user_belongs_to_request_school(request.user, request)
        )


class IsSchoolAdmin(BasePermission):
    message = "Accès refusé : droits administrateur requis."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(request, user, ('admin',)):
            return False
        return user_belongs_to_request_school(user, request)


class IsAccountant(BasePermission):
    message = "Accès refusé : droits comptable requis."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(request, user, ('admin', 'accountant')):
            return False
        return user_belongs_to_request_school(user, request)


class IsTeacherOrAbove(BasePermission):
    message = "Accès refusé : droits enseignant ou supérieur requis."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(request, user, ('admin', 'accountant', 'teacher')):
            return False
        return user_belongs_to_request_school(user, request)


class AdminWriteTeacherReadMixin:
    """
    Lecture : enseignant+.
    Écriture (POST/PUT/PATCH/DELETE) : admin école uniquement.
    """

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated(), IsTeacherOrAbove()]
        return [IsAuthenticated(), IsSchoolAdmin()]
