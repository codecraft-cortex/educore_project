# EduCore

Multi-tenant school management SaaS for Cameroon (Django REST + React/Vite SPA).

**Single public URL** (e.g. `myeducoreapp.com`). Tenancy is carried in the JWT (`school_id` + `role`) after login — not via school subdomains.

## Stack

| Layer | Tech |
|-------|------|
| API | Django 6, DRF, SimpleJWT |
| DB | PostgreSQL (SQLite for unit tests) |
| Frontend | React 19, Vite, Tailwind 4, PWA / Dexie offline |
| Integrity | Finance hash chain + RSA signatures |

## Apps

| App | Role |
|-----|------|
| `core` | Tenant model/manager, permissions |
| `schools` | Schools, subscriptions, referrals |
| `accounts` | CustomUser, **UserSchool** affiliations, JWT auth |
| `students` | Niveaux, classes, élèves, notes, bulletins |
| `finances` | Fee types, append-only transactions, receipts |
| `attendance` | Présences (bulk + offline sync) |
| `exams` | Sessions, épreuves, emploi du temps, conflits |
| `hr` | Personnel, contrats, absences, paie |
| `stock` | Articles & mouvements |
| `dashboard` | School KPIs |
| `superadmin` | Platform ops, backups (`pg_dump`) |
| `middleware` | JWT tenant + subscription middleware |

## Auth & multi-school

1. `POST /api/auth/login/` → credentials only; returns `affiliations`.
2. One affiliation → JWT includes `school_id` + `role` immediately.
3. Several affiliations → pick on `/select-school` via `POST /api/auth/select-school/`.
4. Header school switcher calls `POST /api/auth/switch-school/` (new tokens, no logout).
5. Platform `super_admin` may omit `school_id`.

## Quick start

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set SECRET_KEY, DB_*, DEBUG=True for local
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Frontend:

```bash
cd frontend
cp .env.example .env   # optional VITE_API_URL
npm install
npm run dev
```

Docker: see [DEPLOY.md](DEPLOY.md).

## Roles

Platform: `super_admin`. Per school (UserSchool): `admin` · `accountant` · `teacher` · `readonly`.

## Tests & CI

```bash
python manage.py test
cd frontend && npm run lint && npm run build
```

## Production

`DEBUG=False` refuses a default `SECRET_KEY`. Backups need PostgreSQL + `pg_dump`. See [DEPLOY.md](DEPLOY.md).
