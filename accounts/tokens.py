"""
EduCore – JWT avec claims school_id + role
"""
from collections import OrderedDict
from datetime import timedelta

from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken

# Session courte si « Se souvenir de moi » décoché (le navigateur utilise aussi sessionStorage).
SESSION_REFRESH_LIFETIME = timedelta(hours=12)


def get_tokens_for_user(user, school=None, role=None, remember_me=True):
    """
    Génère access + refresh.
    school/role omis pour super_admin plateforme (pas de tenant actif).
    remember_me=True → refresh ~30j ; False → refresh 12h.
    """
    refresh = RefreshToken.for_user(user)
    remember = bool(remember_me)
    refresh['remember_me'] = remember
    if not remember:
        refresh.set_exp(lifetime=SESSION_REFRESH_LIFETIME)
    else:
        lifetime = getattr(settings, 'SIMPLE_JWT', {}).get(
            'REFRESH_TOKEN_LIFETIME', timedelta(days=30),
        )
        refresh.set_exp(lifetime=lifetime)

    if school is not None and role is not None:
        refresh['school_id'] = school.id
        refresh['role'] = role
        refresh.access_token['school_id'] = school.id
        refresh.access_token['role'] = role

    refresh.access_token['remember_me'] = remember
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
    logo_url = None
    logo = getattr(school, 'logo', None)
    if logo:
        try:
            logo_url = logo.url
        except Exception:
            logo_url = None
    return {
        'id': school.id,
        'name': school.name,
        'subdomain': school.subdomain,
        'plan': plan,
        'current_year': getattr(school, 'current_year', None),
        # Requis pour forcer FR/EN UI selon le système éducatif
        'education_system': getattr(school, 'education_system', '') or '',
        'city': getattr(school, 'city', '') or '',
        'country': getattr(school, 'country', '') or '',
        'phone': getattr(school, 'phone', '') or '',
        'email': getattr(school, 'email', '') or '',
        'logo_url': logo_url,
    }



def serialize_affiliations(user):
    """
    Affiliations regroupées par école avec liste de rôles.
    [
      {
        school_id, name, subdomain,
        roles: [{role, role_display}, ...],
        # compat legacy (premier rôle)
        role, role_display, id
      },
      ...
    ]
    """
    by_school = OrderedDict()
    for m in (
        user.active_memberships()
        .filter(school__is_active=True, school__deleted_at__isnull=True)
        .order_by('school__name', 'role')
    ):
        key = m.school_id
        if key not in by_school:
            by_school[key] = {
                'id': m.id,
                'school_id': m.school_id,
                'name': m.school.name,
                'subdomain': m.school.subdomain,
                'roles': [],
                'role': m.role,
                'role_display': m.get_role_display(),
            }
        by_school[key]['roles'].append({
            'role': m.role,
            'role_display': m.get_role_display(),
            'membership_id': m.id,
        })
    return list(by_school.values())


def affiliation_pair_count(affiliations):
    """Nombre de paires (école, rôle) — pour décider du select."""
    return sum(len(a.get('roles') or []) for a in affiliations)
