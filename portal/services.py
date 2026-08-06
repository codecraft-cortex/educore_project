"""
Portail élève / parent — résolution des élèves accessibles.
"""
from core.permissions import active_role
from students.models import ParentAccess, Student


def get_portal_students(request):
    """QuerySet des élèves visibles pour le rôle portail actif."""
    school = getattr(request, 'school', None)
    if school is None:
        return Student.objects.none()

    role = active_role(request)
    user = request.user

    if role == 'student':
        return Student.objects.for_school(school).filter(user=user, is_active=True)

    if role == 'parent':
        student_ids = ParentAccess.objects.filter(
            user=user,
            school=school,
        ).values_list('student_id', flat=True)
        return Student.objects.for_school(school).filter(pk__in=student_ids, is_active=True)

    return Student.objects.none()


def resolve_portal_student(request, student_id=None):
    """
    Retourne un élève accessible ou None.
    Pour un parent sans student_id, retourne None (liste requise).
    """
    qs = get_portal_students(request)
    if student_id is not None:
        return qs.filter(pk=student_id).first()
    role = active_role(request)
    if role == 'student':
        return qs.first()
    return None
