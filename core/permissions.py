"""
EduCore – Permissions personnalisées
Rôles école lus depuis request.active_role (JWT), pas CustomUser.role.

Lancement :
  admin       — gestion complète
  accountant  — finances / stocks / RH lecture
  teacher     — académique, notes, présences
  surveillant — présences (et lecture classes / élèves)
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS, IsAuthenticated

from accounts.models import UserSchool


def _is_platform_admin(user):
    """Super administrateur EduCore (role=super_admin uniquement)."""
    return bool(getattr(user, 'role', None) == 'super_admin')


def active_role(request):
    """Rôle école actif (claim JWT), éventuellement None."""
    return getattr(request, 'active_role', None)


def user_belongs_to_request_school(user, request):
    """
    True si l'utilisateur peut opérer sur le tenant attaché à la requête.
    Superadmin plateforme : uniquement si JWT porte déjà un school_id (entrée support).
    Vérifie en temps réel que l'utilisateur est actif (non suspendu/supprimé) et que
    son rôle JWT (active_role) est toujours actif dans UserSchool (anti-escalade après rétrogradation).
    """
    school = getattr(request, 'school', None)
    if school is None or user is None or not getattr(user, 'is_authenticated', False):
        return False
    if not getattr(user, 'is_active', True) or getattr(user, 'deleted_at', None) is not None:
        return False
    role = active_role(request)
    if _is_platform_admin(user) and role is not None:
        return True
    qs = UserSchool.objects.filter(
        user=user, school=school, is_active=True,
    )
    if role is not None:
        qs = qs.filter(role=role)
    return qs.exists()


def _role_allowed(request, user, allowed_roles):
    """Le rôle école JWT (active_role) s'applique — least privilege."""
    role = active_role(request)
    if role is None:
        return False
    return role in allowed_roles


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
        if not _role_allowed(
            request, user, ('admin', 'accountant'),
        ):
            return False
        return user_belongs_to_request_school(user, request)


class IsStaffReader(BasePermission):
    """Lecture : tout membre actif de l'école (y compris readonly)."""
    message = "Accès refusé : droits insuffisants."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(
            request, user,
            ('admin', 'accountant', 'teacher', 'surveillant', 'readonly'),
        ):
            return False
        return user_belongs_to_request_school(user, request)


class IsTeacherOrAbove(BasePermission):
    message = "Accès refusé : droits enseignant ou supérieur requis."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(
            request, user, ('admin', 'accountant', 'teacher'),
        ):
            return False
        return user_belongs_to_request_school(user, request)


class IsAdminOrTeacher(BasePermission):
    """Admin ou enseignant — saisie académique (notes, etc.)."""
    message = "Accès refusé : droits enseignant ou administrateur requis."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(request, user, ('admin', 'teacher')):
            return False
        return user_belongs_to_request_school(user, request)


class IsAttendanceStaff(BasePermission):
    """Admin, enseignant ou surveillant — pointage des présences."""
    message = "Accès refusé : droits de pointage requis."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(
            request, user, ('admin', 'teacher', 'surveillant'),
        ):
            return False
        return user_belongs_to_request_school(user, request)


class IsStudentOrParent(BasePermission):
    """Portail élève / parent — rôle JWT student ou parent."""
    message = "Accès refusé : portail élève ou parent requis."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if not _role_allowed(request, user, ('student', 'parent')):
            return False
        return user_belongs_to_request_school(user, request)


class AdminWriteTeacherReadMixin:
    """
    Lecture : enseignant+.
    Écriture (POST/PUT/PATCH/DELETE) : admin école.
    """

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated(), IsStaffReader()]
        return [IsAuthenticated(), IsSchoolAdmin()]


class AdminWriteAttendanceReadMixin:
    """
    Lecture : admin / enseignant / surveillant / readonly.
    Écriture : admin école.
    """

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated(), IsStaffReader()]
        return [IsAuthenticated(), IsSchoolAdmin()]


class AdminWriteAccountantReadMixin:
    """
    Lecture : comptable+ (admin / comptable).
    Écriture : admin uniquement.
    """

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated(), IsAccountant()]
        return [IsAuthenticated(), IsSchoolAdmin()]
