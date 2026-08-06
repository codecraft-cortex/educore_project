#!/bin/sh
# EduCore API entrypoint — migrate, collectstatic, optional RSA bootstrap, gunicorn
set -e

mkdir -p /app/media /app/staticfiles "${BACKUP_DIR:-/var/backups/educore}"

if [ -n "${EDUCORE_PRIVATE_KEY_PATH}" ] && [ -n "${EDUCORE_PUBLIC_KEY_PATH}" ]; then
  KEY_DIR=$(dirname "${EDUCORE_PRIVATE_KEY_PATH}")
  mkdir -p "${KEY_DIR}"
  if [ ! -f "${EDUCORE_PRIVATE_KEY_PATH}" ] || [ ! -f "${EDUCORE_PUBLIC_KEY_PATH}" ]; then
    echo "[entrypoint] Generating RSA keys for finance chain…"
    python manage.py generate_rsa_keys
  fi
fi

echo "[entrypoint] Running migrations…"
python manage.py migrate --noinput

echo "[entrypoint] Collecting static files…"
python manage.py collectstatic --noinput

echo "[entrypoint] Starting gunicorn…"
exec gunicorn edupro.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${GUNICORN_WORKERS:-3}" \
  --timeout "${GUNICORN_TIMEOUT:-120}"
