"""
Gescole – Settings
Django 5.x | Multi-tenant SaaS | Cameroun
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

# ─────────────────────────────────────────────
# Chemins et variables d'environnement
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

def env(key, default=None):
    return os.environ.get(key, default)


# ─────────────────────────────────────────────
# Sécurité
# ─────────────────────────────────────────────
DEBUG      = env('DEBUG', 'False') == 'True'
SECRET_KEY = env('SECRET_KEY', 'django-insecure-dev-only-key' if DEBUG else '')

if not DEBUG and (not SECRET_KEY or SECRET_KEY.startswith('django-insecure')):
    raise ImproperlyConfigured(
        "SECRET_KEY doit être défini dans l'environnement lorsque DEBUG=False."
    )

if DEBUG:
    ALLOWED_HOSTS = ['*']
else:
    ALLOWED_HOSTS = env('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

# Durcissement HTTPS en production (derrière le reverse proxy)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER   = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT       = env('SECURE_SSL_REDIRECT', 'True') == 'True'
    SECURE_HSTS_SECONDS       = int(env('SECURE_HSTS_SECONDS', '31536000'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD       = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY    = 'same-origin'

# Clés RSA pour la traçabilité financière
GESCOLE_PRIVATE_KEY_PATH = env('GESCOLE_PRIVATE_KEY_PATH', '/etc/gescole/private_key.pem')
GESCOLE_PUBLIC_KEY_PATH  = env('GESCOLE_PUBLIC_KEY_PATH',  '/etc/gescole/public_key.pem')

# Abonnement
SUBSCRIPTION_GRACE_PERIOD_DAYS = int(env('SUBSCRIPTION_GRACE_PERIOD_DAYS', '7'))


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
        'NAME':     env('DB_NAME', 'gescole_db'),
        'USER':     env('DB_USER', 'gescole_user'),
        'PASSWORD': env('DB_PASSWORD', ''),
        'HOST':     env('DB_HOST', 'localhost'),
        'PORT':     env('DB_PORT', '5432'),
        'OPTIONS': {
            'connect_timeout': 10,
        },
    }
}

# SQLite pour les tests unitaires (pas besoin de PostgreSQL)
import sys
if 'test' in sys.argv:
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
    'ACCESS_TOKEN_LIFETIME':  timedelta(hours=8),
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
    'DEFAULT_THROTTLE_CLASSES': (
        'rest_framework.throttling.ScopedRateThrottle',
    ),
    'DEFAULT_THROTTLE_RATES': {
        'login':    env('THROTTLE_LOGIN', '10/min'),
        'public':   env('THROTTLE_PUBLIC', '60/min'),
    },
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
}


# ─────────────────────────────────────────────
# CORS — autoriser les sous-domaines gescole.cm
# ─────────────────────────────────────────────
CORS_ALLOWED_ORIGIN_REGEXES = [
    r'^https://\w[\w\-]*\.gescole\.cm$',
    r'^http://localhost(:\d+)?$',      # développement local
    r'^http://127\.0\.0\.1(:\d+)?$',
]
CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'authorization',
    'content-type', 'dnt', 'origin',
    'user-agent', 'x-csrftoken', 'x-requested-with',
    'x-school-subdomain',   # header custom pour le dev local
]


# ─────────────────────────────────────────────
# Sessions et cookies multi-sous-domaines
# ─────────────────────────────────────────────
SESSION_COOKIE_DOMAIN  = '.gescole.cm' if not DEBUG else None
CSRF_COOKIE_DOMAIN     = '.gescole.cm' if not DEBUG else None
SESSION_COOKIE_SECURE  = not DEBUG
CSRF_COOKIE_SECURE     = not DEBUG
SESSION_COOKIE_HTTPONLY = True

CSRF_TRUSTED_ORIGINS = ['http://localhost:8000', 'http://127.0.0.1:8000']

# ─────────────────────────────────────────────
# Internationalisation
# ─────────────────────────────────────────────
LANGUAGE_CODE = 'fr-cm'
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
DEFAULT_FROM_EMAIL  = env('DEFAULT_FROM_EMAIL', 'noreply@gescole.cm')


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
        'gescole': {'handlers': ['console'], 'level': 'DEBUG' if DEBUG else 'INFO', 'propagate': False},
    },
}
