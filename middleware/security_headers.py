"""
EduCore – Content-Security-Policy et headers de durcissement.
"""
from django.conf import settings


class ContentSecurityPolicyMiddleware:
    """Ajoute Content-Security-Policy si configuré (et non déjà posé)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        csp = getattr(settings, 'CONTENT_SECURITY_POLICY', '') or ''
        if csp and 'Content-Security-Policy' not in response:
            response['Content-Security-Policy'] = csp
        if 'X-Content-Type-Options' not in response:
            response['X-Content-Type-Options'] = 'nosniff'
        if 'Referrer-Policy' not in response:
            response['Referrer-Policy'] = getattr(
                settings, 'SECURE_REFERRER_POLICY', 'same-origin',
            ) or 'same-origin'
        return response
