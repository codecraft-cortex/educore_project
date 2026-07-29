"""
Gescole – TenantMiddleware
Détecte l'école depuis le sous-domaine et l'attache à request.school
"""
import logging
from django.http import JsonResponse

logger = logging.getLogger('gescole')

SYSTEM_SUBDOMAINS = frozenset([
    'www', 'api', 'admin', 'static', 'media',
    'mail', 'smtp', 'ftp', 'staging', 'dev',
])


class TenantMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.school = None

        host = request.get_host().split(':')[0].lower()
        parts = host.split('.')

        if len(parts) <= 2:
            return self.get_response(request)

        subdomain = parts[0]

        if subdomain in SYSTEM_SUBDOMAINS:
            return self.get_response(request)

        if subdomain in ('localhost', '127'):
            subdomain = request.headers.get('X-School-Subdomain', '')
            if not subdomain:
                return self.get_response(request)

        try:
            from schools.models import School
            request.school = (
                School.objects
                .select_related('subscription')
                .get(subdomain=subdomain, is_active=True)
            )
            logger.debug(f"[Tenant] École détectée : {request.school.name} ({subdomain})")
        except School.DoesNotExist:
            logger.warning(f"[Tenant] Sous-domaine inconnu : {subdomain}")
            return JsonResponse(
                {"error": f"École '{subdomain}' introuvable ou inactive.", "code": "SCHOOL_NOT_FOUND"},
                status=404
            )

        return self.get_response(request)
