"""
EduCore – Content-Security-Policy, WAF anti-intrusion et headers de durcissement.
"""
from django.conf import settings
from django.http import JsonResponse

from core.security import (
    client_ip,
    detect_malicious_payload,
    is_ip_waf_banned,
    record_waf_strike,
    security_logger,
)

# Chemins API autorisés en navigation directe navigateur (<img src>, PDF public, health)
_DIRECT_NAV_ALLOWED_PREFIXES = (
    '/api/health/',
    '/api/verify/',
    '/api/payments/notchpay/',
)


def _is_direct_browser_nav_allowed(path: str) -> bool:
    if any(path.startswith(p) for p in _DIRECT_NAV_ALLOWED_PREFIXES):
        return True
    # URL signée pour photo élève (<img src="/api/students/<id>/photo/?sig=...">)
    if path.startswith('/api/students/') and path.endswith('/photo/'):
        return True
    return False


class ContentSecurityPolicyMiddleware:
    """
    Pare-feu applicatif (WAF) + durcissement des en-têtes HTTP :
    - Bloque les IPs bannies suite à des tentatives d'injection répétées.
    - Inspecte l'URL et les paramètres de requête contre SQLi, XSS, Path Traversal, Null-Byte.
    - Empêche la navigation directe depuis la barre d'adresse navigateur sur les endpoints API privés.
    - Pose les en-têtes de sécurité (CSP, HSTS, Nosniff, COOP, CORP, Permissions-Policy, No-Store).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        ip = client_ip(request)
        path = request.path or ''

        # 1. Vérifier si l'IP est temporairement bannie par le WAF
        if is_ip_waf_banned(ip):
            return JsonResponse(
                {
                    'error': 'Accès temporairement bloqué par le système de protection anti-intrusion.',
                    'code': 'waf_ip_banned',
                },
                status=403,
            )

        # 2. Inspection WAF sur le chemin et la query string (SQLi, XSS, Traversal, Null-byte)
        raw_targets = [path, request.META.get('QUERY_STRING', '')]
        for key, values in request.GET.lists():
            raw_targets.append(key)
            raw_targets.extend(values)

        for target in raw_targets:
            rule = detect_malicious_payload(target)
            if rule:
                record_waf_strike(ip, rule, path)
                return JsonResponse(
                    {
                        'error': 'Requête rejetée par le pare-feu de sécurité.',
                        'code': 'waf_payload_blocked',
                        'rule': rule,
                    },
                    status=403,
                )

        # 3. Bloquer l'accès direct aux endpoints /api/* depuis la barre d'URL du navigateur
        # (Sec-Fetch-Mode: navigate sans header X-Requested-With ni Authorization)
        if path.startswith('/api/') and not _is_direct_browser_nav_allowed(path):
            sec_fetch_mode = (request.META.get('HTTP_SEC_FETCH_MODE') or '').lower()
            sec_fetch_dest = (request.META.get('HTTP_SEC_FETCH_DEST') or '').lower()
            has_auth = bool(request.META.get('HTTP_AUTHORIZATION'))
            has_xhr = bool(
                request.META.get('HTTP_X_REQUESTED_WITH')
                or request.META.get('HTTP_X_EDUCORE_CLIENT')
            )
            if (sec_fetch_mode == 'navigate' or sec_fetch_dest == 'document') and not has_auth and not has_xhr:
                security_logger.warning(
                    'direct_api_navigation_blocked ip=%s path=%s',
                    ip, path[:120],
                )
                return JsonResponse(
                    {
                        'error': 'Accès direct aux endpoints API non autorisé.',
                        'code': 'direct_api_access_denied',
                    },
                    status=403,
                )

        response = self.get_response(request)

        # 4. En-têtes de sécurité systématiques
        csp = getattr(settings, 'CONTENT_SECURITY_POLICY', '') or ''
        if csp and 'Content-Security-Policy' not in response:
            response['Content-Security-Policy'] = csp
        if 'X-Content-Type-Options' not in response:
            response['X-Content-Type-Options'] = 'nosniff'
        if 'X-Frame-Options' not in response:
            response['X-Frame-Options'] = 'DENY'
        if 'Referrer-Policy' not in response:
            response['Referrer-Policy'] = getattr(
                settings, 'SECURE_REFERRER_POLICY', 'same-origin',
            ) or 'same-origin'
        if 'Permissions-Policy' not in response:
            response['Permissions-Policy'] = (
                'camera=(), microphone=(), geolocation=(), payment=(), usb=()'
            )
        if 'Cross-Origin-Opener-Policy' not in response:
            response['Cross-Origin-Opener-Policy'] = 'same-origin'
        if 'Cross-Origin-Resource-Policy' not in response:
            response['Cross-Origin-Resource-Policy'] = 'same-origin'
        if 'X-Permitted-Cross-Domain-Policies' not in response:
            response['X-Permitted-Cross-Domain-Policies'] = 'none'

        # 5. Interdire la mise en cache disque/proxy des réponses API sensibles
        if path.startswith('/api/') and 'Cache-Control' not in response:
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, private'
            response['Pragma'] = 'no-cache'

        return response
