"""
EduCore – TenantMiddleware
Attache request.school + request.active_role depuis les claims JWT.
"""
import logging

from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import AccessToken

logger = logging.getLogger('educore')


class TenantMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.school = None
        request.active_role = None
        request.school_inactive = False

        school_id, role = self._claims_from_bearer(request)
        if school_id:
            try:
                from schools.models import School
                school = (
                    School.objects
                    .select_related('subscription')
                    .get(pk=school_id)
                )
                if not school.is_active:
                    request.school_inactive = True
                    logger.warning(
                        f"[Tenant] École désactivée (JWT) : id={school_id}"
                    )
                else:
                    request.school = school
                    request.active_role = role
                    logger.debug(
                        f"[Tenant] École JWT : {request.school.name} "
                        f"(id={school_id}, role={role})"
                    )
            except Exception:
                logger.warning(f"[Tenant] school_id JWT invalide : {school_id}")
                request.school = None
                request.active_role = None

        return self.get_response(request)

    def _claims_from_bearer(self, request):
        auth = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth.startswith('Bearer '):
            return None, None
        raw = auth[7:].strip()
        if not raw:
            return None, None
        try:
            token = AccessToken(raw)
            school_id = token.get('school_id')
            role = token.get('role')
            return school_id, role
        except (InvalidToken, TokenError, Exception):
            return None, None
