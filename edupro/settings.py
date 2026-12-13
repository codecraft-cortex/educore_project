"""
EduCore – Settings
Django 5.x / 6.x | Multi-tenant SaaS | Cameroun
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from core.security import ensure_prod_cache, ensure_secure_secret_key

# ─────────────────────────────────────────────
# Chemins et variables d'environnement
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

RUNNING_TESTS = 'test' in sys.argv


def env(key, default=None):
    return os.environ.get(key, default)


# ─────────────────────────────────────────────
# Sécurité
# ─────────────────────────────────────────────
SECRET_KEY = env('SECRET_KEY', 'changeme-in-production')
DEBUG = env('DEBUG', 'False') == 'True'

ensure_secure_secret_key(SECRET_KEY, debug=DEBUG, running_tests=RUNNING_TESTS)

# Cap recherche API (anti-abus / payloads injection-like)
SEARCH_MAX_LENGTH = int(env('SEARCH_MAX_LENGTH', '100'))

# Login lockout (échecs username+IP — cache Redis en prod)
LOGIN_LOCKOUT_MAX_ATTEMPTS = int(env('LOGIN_LOCKOUT_MAX_ATTEMPTS', '5'))
LOGIN_LOCKOUT_WINDOW_SECONDS = int(env('LOGIN_LOCKOUT_WINDOW_SECONDS', '900'))

if DEBUG:
    ALLOWED_HOSTS = ['*']
    if not RUNNING_TESTS:
        import logging as _logging
        _logging.getLogger('educore').warning(
            'DEBUG=True: ALLOWED_HOSTS forced to ["*"]. Set DEBUG=False in production.',
        )
else:
    ALLOWED_HOSTS = [
        h.strip() for h in env('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
        if h.strip()
    ]

# Clés RSA pour la traçabilité financière
EDUCORE_PRIVATE_KEY_PATH = env('EDUCORE_PRIVATE_KEY_PATH', '/etc/educore/private_key.pem')
EDUCORE_PUBLIC_KEY_PATH = env('EDUCORE_PUBLIC_KEY_PATH', '/etc/educore/public_key.pem')

# Abonnement
SUBSCRIPTION_GRACE_PERIOD_DAYS = int(env('SUBSCRIPTION_GRACE_PERIOD_DAYS', '7'))
# Plan test 100 FCFA (NotchPay) — défaut = DEBUG
_sandbox_flag = env('SANDBOX_PLAN_ENABLED', None)
SANDBOX_PLAN_ENABLED = (
    _sandbox_flag.lower() in ('1', 'true', 'yes')
    if _sandbox_flag is not None
    else DEBUG
)

# Backups PostgreSQL (pg_dump)
BACKUP_DIR = env('BACKUP_DIR', str(BASE_DIR / 'backups'))
if RUNNING_TESTS:
    BACKUP_DIR = str(BASE_DIR / 'test_backups')


# ─────────────────────────────────────────────
# Applications installées
# ─────────────────────────────────────────────
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
]

LOCAL_APPS = [
    'core',
    'schools.apps.SchoolsConfig',
    'accounts',
    'students',
    'finances',
    'attendance',
    'dashboard',
    'superadmin',
    'exams',
    'hr.apps.HrConfig',
    'stock',
    'portal',
    'accounting.apps.AccountingConfig',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS


# ─────────────────────────────────────────────
# Middleware — ORDRE CRITIQUE
# ─────────────────────────────────────────────
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',     # /static/ si pas servi par Nginx
    'corsheaders.middleware.CorsMiddleware',          # CORS avant tout
    'middleware.tenant.TenantMiddleware',             # Détection école
    'middleware.subscription.SubscriptionMiddleware', # Vérif abonnement
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',      # FR/EN (après Session)
    'middleware.school_locale.SchoolLocaleMiddleware',  # défaut EN/FR selon école
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'middleware.security_headers.ContentSecurityPolicyMiddleware',
]

# Derrière Nginx / reverse proxy TLS + headers prod
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'

if not DEBUG and not RUNNING_TESTS:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    USE_X_FORWARDED_HOST = True
    SECURE_SSL_REDIRECT = env('SECURE_SSL_REDIRECT', 'True') == 'True'
    SECURE_HSTS_SECONDS = int(env('SECURE_HSTS_SECONDS', '31536000'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = env('SECURE_HSTS_PRELOAD', 'False') == 'True'

ROOT_URLCONF = 'edupro.urls'

# CSP de base (complété aussi côté Nginx en prod).
# connect-src inclut les ingest Sentry pour le SPA (erreurs navigateur).
CONTENT_SECURITY_POLICY = env(
    'CONTENT_SECURITY_POLICY',
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; "
    "connect-src 'self' https://*.ingest.sentry.io "
    "https://*.ingest.us.sentry.io https://*.ingest.de.sentry.io",
)

# Cache (throttling DRF + lockout) — LocMem en dev/tests ; Redis obligatoire en prod
_redis_cache_url = env('CACHES_URL') or env('REDIS_URL')
ensure_prod_cache(
    debug=DEBUG,
    running_tests=RUNNING_TESTS,
    cache_url=_redis_cache_url or '',
)
if _redis_cache_url and not RUNNING_TESTS:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': _redis_cache_url,
        },
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'educore-default',
        },
    }

# Celery
CELERY_BROKER_URL = env('CELERY_BROKER_URL') or env('REDIS_URL') or 'memory://'
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND') or (
    env('REDIS_URL') if env('REDIS_URL') else 'cache+memory://'
)
CELERY_TASK_ALWAYS_EAGER = env('CELERY_TASK_ALWAYS_EAGER', 'False') == 'True' or RUNNING_TESTS
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = env('TIME_ZONE', 'Africa/Douala')


# ─────────────────────────────────────────────
# Templates
# ─────────────────────────────────────────────
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
                        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.template.context_processors.i18n',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'edupro.wsgi.application'


# ─────────────────────────────────────────────
# Base de données
# ─────────────────────────────────────────────
DATABASES = {
    'default': {
        'ENGINE':   'django.db.backends.postgresql',
        'NAME':     env('DB_NAME', 'educore_db'),
        'USER':     env('DB_USER', 'educore_user'),
        'PASSWORD': env('DB_PASSWORD', ''),
        'HOST':     env('DB_HOST', 'localhost'),
        'PORT':     env('DB_PORT', '5432'),
        'OPTIONS': {
            'connect_timeout': 10,
        },
    }
}

# SQLite pour les tests unitaires (pas besoin de PostgreSQL)
if RUNNING_TESTS:
    DATABASES['default'] = {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME':   BASE_DIR / 'test_db.sqlite3',
    }


# ─────────────────────────────────────────────
# Authentification — JWT
# ─────────────────────────────────────────────
AUTH_USER_MODEL = 'accounts.CustomUser'

from datetime import timedelta
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME':  timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=30),
    'ROTATE_REFRESH_TOKENS':  True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ─────────────────────────────────────────────
# Django REST Framework
# ─────────────────────────────────────────────
def _throttle_rate(env_key, default):
    """Taux élevés en tests pour ne pas casser la suite existante."""
    if RUNNING_TESTS:
        return env(env_key, '10000/min')
    return env(env_key, default)


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'core.filters.CappedSearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
    # Les exports fichier utilisent ?format=excel|pdf|word — ne pas laisser DRF
    # interpréter ce paramètre comme négociation de contenu (sinon 404).
    'URL_FORMAT_OVERRIDE': None,
    'DEFAULT_THROTTLE_CLASSES': (
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ),
    'DEFAULT_THROTTLE_RATES': {
        'anon': _throttle_rate('THROTTLE_ANON', '120/min'),
        'user': _throttle_rate('THROTTLE_USER', '600/min'),
        'auth': _throttle_rate('THROTTLE_AUTH', '10/min'),
        'auth_refresh': _throttle_rate('THROTTLE_AUTH_REFRESH', '30/min'),
        'password_reset': _throttle_rate('THROTTLE_PASSWORD_RESET', '5/min'),
        'register': _throttle_rate('THROTTLE_REGISTER', '5/min'),
        'public_verify': _throttle_rate('THROTTLE_PUBLIC_VERIFY', '20/min'),
        'referral': _throttle_rate('THROTTLE_REFERRAL', '30/min'),
        'webhook': _throttle_rate('THROTTLE_WEBHOOK', '120/min'),
    },
}


# ─────────────────────────────────────────────
# CORS — apex FRONTEND_URL + origines explicites
# (tenancy JWT, pas de sous-domaines école)
# ─────────────────────────────────────────────
FRONTEND_URL = env('FRONTEND_URL', 'http://localhost:5173').rstrip('/')

_cors_origins = [
    o.strip().rstrip('/')
    for o in env('CORS_ALLOWED_ORIGINS', '').split(',')
    if o.strip()
]
if FRONTEND_URL and FRONTEND_URL not in _cors_origins:
    _cors_origins.append(FRONTEND_URL)

CORS_ALLOWED_ORIGINS = _cors_origins
CORS_ALLOWED_ORIGIN_REGEXES = [
    r'^https://(www\.)?myeducoreapp\.com$',
    r'^http://localhost(:\d+)?$',
    r'^http://127\.0\.0\.1(:\d+)?$',
]
# Compat legacy : *.educore.cm uniquement si explicitement activé
if env('CORS_ALLOW_EDUCORE_SUBDOMAINS', 'False') == 'True':
    CORS_ALLOWED_ORIGIN_REGEXES.append(r'^https://\w[\w\-]*\.educore\.cm$')

CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'accept-language', 'authorization',
    'content-type', 'dnt', 'origin',
    'user-agent', 'x-csrftoken', 'x-requested-with',
    'x-educore-client', 'x-educore-timestamp',
]

# Limites de taille de payload (anti-DoS / saturation mémoire)
DATA_UPLOAD_MAX_MEMORY_SIZE = int(env('DATA_UPLOAD_MAX_MEMORY_SIZE', str(10 * 1024 * 1024)))
FILE_UPLOAD_MAX_MEMORY_SIZE = int(env('FILE_UPLOAD_MAX_MEMORY_SIZE', str(10 * 1024 * 1024)))
DATA_UPLOAD_MAX_NUMBER_FIELDS = int(env('DATA_UPLOAD_MAX_NUMBER_FIELDS', '1000'))


# ─────────────────────────────────────────────
# Sessions et cookies multi-sous-domaines
# ─────────────────────────────────────────────
SESSION_COOKIE_DOMAIN  = None
CSRF_COOKIE_DOMAIN     = None
SESSION_COOKIE_SECURE  = not DEBUG
CSRF_COOKIE_SECURE     = not DEBUG
SESSION_COOKIE_HTTPONLY = True

CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in env(
        'CSRF_TRUSTED_ORIGINS',
        'http://localhost:8000,http://127.0.0.1:8000',
    ).split(',')
    if o.strip()
]

# ─────────────────────────────────────────────
# Internationalisation
# Obligatoire à terme : Français + Anglais.
# Langues locales (wolof, haoussa, etc.) : PAUSE —
# à envisager plus tard via traduction participative.
# Ne pas ajouter de codes hors LANGUAGES ci-dessous.
# ─────────────────────────────────────────────
LANGUAGE_CODE = 'fr'
LANGUAGES = [
    ('fr', 'Français'),
    ('en', 'English'),
]
TIME_ZONE     = 'Africa/Douala'
USE_I18N      = True
USE_TZ        = True
LOCALE_PATHS  = [BASE_DIR / 'locale']


# ─────────────────────────────────────────────
# Fichiers statiques et médias
# ─────────────────────────────────────────────
STATIC_URL  = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
_static_dir = BASE_DIR / 'static'
STATICFILES_DIRS = [_static_dir] if _static_dir.is_dir() else []
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

MEDIA_URL  = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ─────────────────────────────────────────────
# Email (Brevo SMTP transactionnel)
# ─────────────────────────────────────────────
EMAIL_BACKEND       = 'django.core.mail.backends.console.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST          = env('EMAIL_HOST', 'smtp-relay.brevo.com')
EMAIL_PORT          = int(env('EMAIL_PORT', '587'))
EMAIL_USE_TLS       = True
EMAIL_HOST_USER     = env('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL  = env('DEFAULT_FROM_EMAIL', 'noreply@myeducoreapp.com')
BREVO_API_KEY       = env('BREVO_API_KEY', '')
OPS_NOTIFY_EMAIL    = env('OPS_NOTIFY_EMAIL', '')


# NotchPay (abonnements SaaS) — FRONTEND_URL défini plus haut (CORS)
NOTCHPAY_PUBLIC_KEY = env('NOTCHPAY_PUBLIC_KEY', '')
NOTCHPAY_HASH_KEY = env('NOTCHPAY_HASH_KEY', '')
NOTCHPAY_BASE_URL = env('NOTCHPAY_BASE_URL', 'https://api.notchpay.co')


# ─────────────────────────────────────────────
# Observability — Sentry (opt-in via SENTRY_DSN)
# ─────────────────────────────────────────────
SENTRY_DSN = env('SENTRY_DSN', '')
SENTRY_ENVIRONMENT = env(
    'SENTRY_ENVIRONMENT',
    'development' if DEBUG else 'production',
)
SENTRY_RELEASE = env('SENTRY_RELEASE', '') or None
SENTRY_TRACES_SAMPLE_RATE = float(
    env('SENTRY_TRACES_SAMPLE_RATE', '0.0' if DEBUG else '0.1')
)


def _sentry_traces_sampler(sampling_context):
    """Skip noisy health probes; otherwise use configured sample rate."""
    path = ''
    wsgi = sampling_context.get('wsgi_environ') or {}
    path = wsgi.get('PATH_INFO', '') or ''
    if not path:
        asgi = sampling_context.get('asgi_scope') or {}
        path = asgi.get('path', '') or ''
    if path.startswith('/api/health'):
        return 0.0
    return SENTRY_TRACES_SAMPLE_RATE


if SENTRY_DSN and not RUNNING_TESTS:
    import logging

    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=SENTRY_ENVIRONMENT,
        release=SENTRY_RELEASE,
        integrations=[
            DjangoIntegration(),
            LoggingIntegration(level=None, event_level=logging.ERROR),
        ],
        send_default_pii=False,
        traces_sampler=_sentry_traces_sampler,
    )


# ─────────────────────────────────────────────
# Logging (stdout → Docker / journald / uptime tools)
# ─────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {'handlers': ['console'], 'level': 'WARNING', 'propagate': False},
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.server': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'educore': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
        'educore.security': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
