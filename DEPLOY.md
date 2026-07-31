# Deploy EduCore

## Prerequisites

- PostgreSQL 14+ (or Docker Compose stack)
- Python 3.12+
- Node 20+ (frontend)
- `postgresql-client` on the API host (`pg_dump` required for backups)
- RSA key pair for finance chain signatures

## Architecture notes

- **Single apex URL** (e.g. `https://myeducoreapp.com`) — school isolation is via JWT `school_id` / `role`, not DNS subdomains.
- `School.subdomain` remains a unique slug for search/admin, not for routing.

## Quick start (Docker)

```bash
cp .env.example .env
# Set SECRET_KEY, DB_PASSWORD, DEBUG=False for production
docker compose up -d --build db api
docker compose exec api python manage.py migrate --noinput
docker compose exec api python manage.py createsuperuser
docker compose exec api python manage.py generate_rsa_keys
```

Optional Vite dev server:

```bash
docker compose --profile frontend up frontend
```

## Manual deploy

1. Create a virtualenv and install `requirements.txt`.
2. Copy `.env.example` → `.env`. **Never** leave `SECRET_KEY=changeme-in-production` when `DEBUG=False`.
3. Point `DB_*` at PostgreSQL; run `python manage.py migrate`.
4. Generate RSA keys and set `EDUCORE_*_KEY_PATH`.
5. Set `BACKUP_DIR` to a writable path.
6. `python manage.py collectstatic --noinput`.
7. Run Gunicorn behind Nginx/Caddy with TLS.
8. Build the SPA (`cd frontend && npm ci && npm run build`) with `VITE_API_URL` pointing at the API.

## Production checklist

| Item | Notes |
|------|--------|
| `DEBUG=False` | Required |
| Strong `SECRET_KEY` | Fail-fast if default |
| `ALLOWED_HOSTS` | Apex (+ www) |
| `CSRF_TRUSTED_ORIGINS` | HTTPS origins |
| TLS | Terminate at reverse proxy |
| `pg_dump` on PATH | Backups fail loudly if missing |
| RSA keys | Outside web root; mode `600` |

## Backups

`POST /api/superadmin/backups/` with `{"type": "full"|"schools"|"finances"}` runs `pg_dump` into `BACKUP_DIR`.

## Auth flow (ops)

Users with several schools pick a workspace after login; switching schools re-issues JWT claims without a new password.
