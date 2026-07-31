"""
EduCore – Settings
Django 5.x / 6.x | Multi-tenant SaaS | Cameroun
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from core.security import INSECURE_SECRET_KEYS, ensure_secure_secret_key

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

if DEBUG:
    ALLOWED_HOSTS = ['*']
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

# Backups PostgreSQL (pg_dump)
BACKUP_DIR = env('BACKUP_DIR', str(BASE_DIR / 'backups'))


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
    'schools',
    'accounts',
    'students',
    'finances',
    'attendance',
    'dashboard',
    'superadmin',
    'exams',
    'hr',
    'stock',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS


# ─────────────────────────────────────────────
# Middleware — ORDRE CRITIQUE
# ─────────────────────────────────────────────
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',          # CORS avant tout
    'middleware.tenant.TenantMiddleware',             # Détection école
    'middleware.subscription.SubscriptionMiddleware', # Vérif abonnement
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',      # FR/EN (après Session)
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'edupro.urls'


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
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
}


# ─────────────────────────────────────────────
# CORS — autoriser les sous-domaines educore.cm
# ─────────────────────────────────────────────
CORS_ALLOWED_ORIGIN_REGEXES = [
    r'^https://\w[\w\-]*\.educore\.cm$',
    r'^http://localhost(:\d+)?$',      # développement local
    r'^http://127\.0\.0\.1(:\d+)?$',
]
CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'authorization',
    'content-type', 'dnt', 'origin',
    'user-agent', 'x-csrftoken', 'x-requested-with',
]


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
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL  = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ─────────────────────────────────────────────
# Email
# ─────────────────────────────────────────────
EMAIL_BACKEND       = 'django.core.mail.backends.console.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST          = env('EMAIL_HOST', 'smtp.brevo.com')
EMAIL_PORT          = int(env('EMAIL_PORT', '587'))
EMAIL_USE_TLS       = True
EMAIL_HOST_USER     = env('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL  = env('DEFAULT_FROM_EMAIL', 'noreply@educore.cm')


# ─────────────────────────────────────────────
# CinetPay
# ─────────────────────────────────────────────
CINETPAY_API_KEY = env('CINETPAY_API_KEY', '')
CINETPAY_SITE_ID = env('CINETPAY_SITE_ID', '')
FRONTEND_URL     = env('FRONTEND_URL', 'http://localhost:3000')


# ─────────────────────────────────────────────
# Logging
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
        'educore': {'handlers': ['console'], 'level': 'DEBUG' if DEBUG else 'INFO', 'propagate': False},
    },
}
