"""
EduCore – garde-fous sécurité (SECRET_KEY production, etc.)
"""
from django.core.exceptions import ImproperlyConfigured

INSECURE_SECRET_KEYS = {
    '',
    'changeme-in-production',
    'django-insecure-changeme',
}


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
