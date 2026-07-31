"""
EduCore – JWT avec claims school_id + role
"""
from rest_framework_simplejwt.tokens import RefreshToken


def get_tokens_for_user(user, school=None, role=None):
    """
    Génère access + refresh.
    school/role omis pour super_admin plateforme (pas de tenant actif).
    """
    refresh = RefreshToken.for_user(user)
    if school is not None and role is not None:
        refresh['school_id'] = school.id
        refresh['role'] = role
        refresh.access_token['school_id'] = school.id
        refresh.access_token['role'] = role
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def school_payload(school):
    if school is None:
        return None
    plan = None
    sub = getattr(school, 'subscription', None)
    if sub is not None:
        plan = sub.plan
    return {
        'id': school.id,
        'name': school.name,
        'subdomain': school.subdomain,
        'plan': plan,
    }


def serialize_affiliations(user):
    rows = []
    for m in user.active_memberships():
        rows.append({
            'id': m.id,
            'school_id': m.school_id,
            'name': m.school.name,
            'subdomain': m.school.subdomain,
            'role': m.role,
            'role_display': m.get_role_display(),
        })
    return rows
