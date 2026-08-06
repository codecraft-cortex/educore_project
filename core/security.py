"""
EduCore – garde-fous sécurité (SECRET_KEY, recherche, Excel, SQL brut).
"""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

INSECURE_SECRET_KEYS = {
    '',
    'changeme-in-production',
    'django-insecure-changeme',
}

# Préfixes dangereux pour Excel (formule / DDE)
EXCEL_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r', '\n')

# Interdit hors revue explicite — préférer l'ORM Django paramétré.
FORBIDDEN_RAW_SQL_APIS = ('raw', 'extra', 'cursor.execute', 'RawSQL')


def is_insecure_secret_key(secret_key):
    return (
        not secret_key
        or secret_key in INSECURE_SECRET_KEYS
        or str(secret_key).startswith('django-insecure')
    )


def ensure_secure_secret_key(secret_key, *, debug, running_tests=False):
    """Fail-fast when DEBUG=False and SECRET_KEY is missing or placeholder."""
    if debug or running_tests:
        return
    if is_insecure_secret_key(secret_key):
        raise ImproperlyConfigured(
            "SECRET_KEY must be set to a strong unique value when DEBUG=False. "
            "Copy .env.example to .env and generate a secret "
            "(e.g. python -c \"import secrets; print(secrets.token_urlsafe(50))\")."
        )


def capped_search(value, max_len=None):
    """Tronque un paramètre search pour limiter l'abus."""
    limit = max_len
    if limit is None:
        limit = int(getattr(settings, 'SEARCH_MAX_LENGTH', 100) or 100)
    return (value or '').strip()[:limit]


def sanitize_excel_value(value):
    """
    Neutralise les formules Excel (CSV/xlsx injection).
    Préfixe d'une apostrophe les chaînes dangereuses.
    """
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, (int, float, Decimal)):
        return value
    s = str(value)
    if not s:
        return s
    if s[0] in EXCEL_FORMULA_PREFIXES:
        return "'" + s
    return s


def client_ip(request):
    """IP client (X-Forwarded-For premier hop si présent)."""
    if request is None:
        return ''
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR') or ''
    if forwarded:
        return forwarded.split(',')[0].strip()
    return (request.META.get('REMOTE_ADDR') or '').strip()
