# Smoke checklist — staging / pre-prod

Run against the VPS staging URL (same-origin SPA + API). Tick each item before go-live.

## Infra

- [ ] `docker compose up -d --build` (or manual gunicorn + nginx) succeeds
- [ ] `https://YOUR_DOMAIN/` loads the SPA (not plain “EduCore API”)
- [ ] `https://YOUR_DOMAIN/api/health/` → 200 with `"checks":{"database":"ok"}`
- [ ] `https://YOUR_DOMAIN/api/` responds (auth endpoints)
- [ ] `https://YOUR_DOMAIN/admin/` serves CSS (collectstatic / WhiteNoise / nginx `/static/`)
- [ ] Upload a school logo → file visible under `/media/…`
- [ ] TLS certificate valid (Certbot or equivalent)
- [ ] `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL` match the apex
- [ ] CORS: browser console has no CORS errors on login
- [ ] Sentry: `SENTRY_DSN` set in prod; optional `VITE_SENTRY_DSN` at SPA build
- [ ] Uptime monitor points at `/api/health/`

## Secrets & payments

- [ ] `DEBUG=False`, strong `SECRET_KEY`
- [ ] RSA keys exist (`EDUCORE_*_KEY_PATH`); create a school payment → receipt signed
- [ ] NotchPay keys set; webhook registered:
  `https://YOUR_DOMAIN/api/payments/notchpay/webhook/`
- [ ] SMTP configured; test `send_renewal_reminders` or password-reset mail (console in DEBUG)

## Auth & roles

- [ ] School admin login → dashboard
- [ ] Multi-school user → select-school works
- [ ] Forgot password → e-mail link → `/reset-password?uid=…&token=…` → login
- [ ] Teacher / accountant / surveillant / readonly nav match permissions

## Métier

- [ ] Create student + import Excel élèves
- [ ] Record payment + print receipt; cancel payment → student balance back to 0
- [ ] Offline: queue payment or attendance, reconnect, sync
- [ ] Honor roll issue + PDF
- [ ] Create HR payslip from UI → mark paid
- [ ] Portal: link parent on student detail → login as parent → grades / payments visible
- [ ] Superadmin: trigger backup (`pg_dump` available)

## Cron

- [ ] Crontab installed from `deploy/cron.example` (3 jobs; no recurring-fees)
- [ ] `expire_pending_payments --dry-run` runs cleanly

## Script helper

```bash
# From project root with API up (optional curl smoke)
BASE="${BASE_URL:-http://127.0.0.1}"
curl -sf "$BASE/" -o /dev/null && echo "SPA OK"
curl -sf "$BASE/api/auth/login/" -o /dev/null || echo "login endpoint reachable (expect 405/400)"
```

Or: `bash deploy/smoke_check.sh https://YOUR_DOMAIN`
