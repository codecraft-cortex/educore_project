"""
EduCore – garde-fous sécurité (SECRET_KEY, recherche, Excel, SQL brut, lockout, WAF, anti-DoS).
"""
import hashlib
import logging
import re
from decimal import Decimal
from urllib.parse import unquote

from django.conf import settings
from django.core.cache import cache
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

# Signatures WAF (SQLi, XSS, Path Traversal, SSTI, Null-byte)
_WAF_PATTERNS = (
    ('sqli_union', re.compile(r'\bunion\s+(?:all\s+)?select\b', re.IGNORECASE)),
    ('sqli_boolean', re.compile(r"(?:'|\")\s*(?:or|and)\s+(?:'?\d+'?\s*=\s*'?\d+'?|true\b)", re.IGNORECASE)),
    ('sqli_time', re.compile(r'\b(?:pg_sleep|sleep|benchmark|waitfor\s+delay)\s*\(', re.IGNORECASE)),
    ('sqli_schema', re.compile(r'\binformation_schema\b|\bpg_catalog\b', re.IGNORECASE)),
    ('sqli_stacked', re.compile(r';\s*(?:drop|delete|truncate|alter|update|insert)\s+(?:table|from|into)\b', re.IGNORECASE)),
    ('xss_script', re.compile(r'<\s*/?\s*script\b|javascript\s*:|vbscript\s*:', re.IGNORECASE)),
    ('xss_handler', re.compile(r'\bon(?:error|load|mouseover|focus|click|animationstart|toggle)\s*=', re.IGNORECASE)),
    ('path_traversal', re.compile(r'(?:^|[/\\])\.\.(?:[/\\]|$)|%2e%2e(?:%2f|%5c)', re.IGNORECASE)),
    ('null_byte', re.compile(r'\x00|%00')),
)

security_logger = logging.getLogger('educore.security')


def safe_int(value, default=1, *, min_val=1, max_val=200):
    """
    Convertit une entrée utilisateur en entier borné [min_val, max_val].
    Empêche les crashs 500 (ValueError) et les attaques DoS par pagination géante.
    """
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    if min_val is not None and parsed < min_val:
        return min_val
    if max_val is not None and parsed > max_val:
        return max_val
    return parsed


def detect_malicious_payload(raw_value: str) -> str | None:
    """
    Inspecte une chaîne (après décodage URL) pour détecter les vecteurs
    SQLi, XSS, Path Traversal ou Null-Byte. Retourne le code de la règle ou None.
    """
    if not raw_value or not isinstance(raw_value, str):
        return None
    # Décoder jusqu'à 2 passes pour contrer le double-encodage URL
    decoded = unquote(unquote(raw_value))
    for rule_name, pattern in _WAF_PATTERNS:
        if pattern.search(raw_value) or pattern.search(decoded):
            return rule_name
    return None


def _waf_ip_key(ip: str) -> str:
    digest = hashlib.sha256((ip or 'unknown').encode('utf-8')).hexdigest()[:32]
    return f'waf_strikes:{digest}'


def is_ip_waf_banned(ip: str) -> bool:
    if not ip or getattr(settings, 'RUNNING_TESTS', False):
        return False
    max_strikes = int(getattr(settings, 'WAF_MAX_STRIKES', 10) or 10)
    strikes = int(cache.get(_waf_ip_key(ip)) or 0)
    return strikes >= max_strikes


def record_waf_strike(ip: str, rule: str, path: str) -> int:
    if not ip:
        return 0
    window = int(getattr(settings, 'WAF_BAN_WINDOW_SECONDS', 900) or 900)
    key = _waf_ip_key(ip)
    strikes = int(cache.get(key) or 0) + 1
    cache.set(key, strikes, timeout=window)
    security_logger.warning(
        'waf_strike ip=%s rule=%s path=%s strikes=%s',
        ip, rule, (path or '')[:120], strikes,
    )
    return strikes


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


def ensure_prod_cache(*, debug, running_tests=False, cache_url=''):
    """
    Fail-fast when DEBUG=False without Redis: LocMem does not share throttles
    or login lockout across Gunicorn workers.
    """
    if debug or running_tests:
        return
    if not (cache_url or '').strip():
        raise ImproperlyConfigured(
            "REDIS_URL or CACHES_URL is required when DEBUG=False "
            "(shared DRF throttles and login lockout across workers). "
            "Docker Compose sets CACHES_URL automatically."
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


def _login_lockout_key(username, ip):
    raw = f'{(username or "").strip().lower()}|{(ip or "").strip()}'
    digest = hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]
    return f'login_fail:{digest}'


def _login_ip_lockout_key(ip):
    raw = (ip or '').strip()
    digest = hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]
    return f'login_fail_ip:{digest}'


def login_lockout_config():
    max_attempts = int(getattr(settings, 'LOGIN_LOCKOUT_MAX_ATTEMPTS', 5) or 5)
    window = int(getattr(settings, 'LOGIN_LOCKOUT_WINDOW_SECONDS', 900) or 900)
    return max(1, max_attempts), max(60, window)


def is_login_locked(username, ip):
    """
    Return (locked: bool, retry_after_seconds: int).
    Checks both (username + IP) lockout and global IP password-spraying lockout.
    """
    max_attempts, window = login_lockout_config()
    ip_max_attempts = int(getattr(settings, 'LOGIN_IP_LOCKOUT_MAX_ATTEMPTS', max_attempts * 4) or (max_attempts * 4))

    if (ip or '').strip():
        ip_data = cache.get(_login_ip_lockout_key(ip)) or {}
        if int(ip_data.get('count', 0) or 0) >= ip_max_attempts:
            return True, window

    if not (username or '').strip():
        return False, 0
    key = _login_lockout_key(username, ip)
    data = cache.get(key) or {}
    failures = int(data.get('count', 0) or 0)
    if failures < max_attempts:
        return False, 0
    return True, window


def record_login_failure(username, ip):
    """Increment failed-login counter for username+IP and global IP. Returns new count."""
    max_attempts, window = login_lockout_config()
    if (ip or '').strip():
        ip_key = _login_ip_lockout_key(ip)
        ip_data = cache.get(ip_key) or {'count': 0}
        ip_count = int(ip_data.get('count', 0) or 0) + 1
        cache.set(ip_key, {'count': ip_count}, timeout=window)

    if not (username or '').strip():
        return 0
    key = _login_lockout_key(username, ip)
    data = cache.get(key) or {'count': 0}
    count = int(data.get('count', 0) or 0) + 1
    cache.set(key, {'count': count}, timeout=window)
    if count >= max_attempts:
        security_logger.warning(
            'login_lockout username=%s ip=%s failures=%s window=%ss',
            (username or '').strip()[:64], ip, count, window,
        )
    return count


def clear_login_failures(username, ip):
    """Clear lockout counter after a successful login."""
    if not (username or '').strip():
        return
    cache.delete(_login_lockout_key(username, ip))


def blacklist_user_refresh_tokens(user):
    """Invalidate all outstanding refresh tokens for a user (password change)."""
    if user is None:
        return 0
    try:
        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
            OutstandingToken,
        )
    except Exception:
        return 0
    count = 0
    for token in OutstandingToken.objects.filter(user_id=user.pk):
        _, created = BlacklistedToken.objects.get_or_create(token=token)
        if created:
            count += 1
    return count
