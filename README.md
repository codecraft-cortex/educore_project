# EduCore — Plateforme SaaS de Gestion Scolaire (FR / EN)

**EduCore** est une plateforme SaaS multi-tenant bilingue (Francophone · Anglophone · Bilingue) conçue pour la gestion complète des établissements scolaires au Cameroun et en Afrique centrale : scolarité, notes & bulletins PDF, tableaux d'honneur, présences par matière, finances & reçus signés RSA/QR, comptabilité, RH/paie, stocks, examens, emplois du temps, portail parents et mode hors-ligne (PWA).

---

## Architecture globale

```mermaid
flowchart LR
    subgraph Client ["Frontend React 19 + Vite (PWA)"]
        SchoolUI["Espace École\n(18 modules)"]
        PortalUI["Portail Parents / Élèves"]
        SuperAdminUI["SuperAdmin Control Plane\n(SaaS HQ)"]
        OfflineDB["IndexedDB / Dexie\n(Mode Hors-Ligne)"]
    end

    subgraph Backend ["Backend Django 6 + DRF"]
        API["REST API + JWT Multi-Tenant"]
        PDF["Moteur PDF ReportLab\n(Bulletins, Reçus RSA/QR, Honneurs)"]
        Celery["Workers Celery\n(Tâches asynchrones)"]
    end

    subgraph Infra ["Données & Services"]
        PG[(PostgreSQL)]
        Redis[(Redis Cache / Broker)]
        NotchPay["NotchPay\n(MTN / Orange Money)"]
        Sentry["Sentry\n(Observabilité)"]
    end

    Client <-->|HTTPS / JSON| API
    SchoolUI <--> OfflineDB
    API --> PDF
    API <--> PG
    API <--> Redis
    Celery <--> Redis
    Celery <--> PG
    API <--> NotchPay
    API --> Sentry
```

---

## Structure du projet

| Dossier | Rôle |
|---|---|
| `edupro/` | Configuration Django, routage global, Celery (`celery.py`, `tasks.py`) |
| `core/` | Permissions multi-tenant, sécurité RSA, audit logs, emails, healthcheck (`/api/health/`) |
| `accounts/` | Authentification JWT, multi-écoles (`UserSchool`), réinitialisation mot de passe |
| `schools/` | Établissements, tarification (`pricing.py`), abonnements NotchPay, parrainages, backups |
| `students/` | Élèves, classes, notes, bulletins PDF, 4 modèles de tableaux d'honneur, passage d'année (`promotion.py`), archives |
| `attendance/` | Pointage des présences par matière et durée (`1h–4h`) synchronisé aux bulletins |
| `exams/` | Sessions d'examens, épreuves, salles et emplois du temps avec détection de conflits |
| `finances/` | Frais scolaires, tranches, encaissements idempotents, reçus PDF signés RSA + QR |
| `accounting/` | Grand livre comptable (école & plateforme), bilans et exports Excel/PDF/Word |
| `hr/` | Personnel, contrats, heures enseignées, absences et génération de paie |
| `stock/` | Inventaire, mouvements et alertes de rupture |
| `portal/` | API dédiée au portail parents / élèves |
| `dashboard/` | Agrégation KPIs temps réel, graphiques et alertes |
| `superadmin/` | Console globale SaaS (MRR/ARR, parc d'écoles, backups `pg_dump`, paramètres globaux) |
| `frontend/` | Application React + Vite + Tailwind CSS + PWA + Vitest |
| `deploy/` | Configurations Docker, Portainer, Nginx, TLS et scripts de smoke check |

---

## Démarrage rapide (Développement local)

### 1. Prérequis
- Python `3.12+`
- Node.js `22+`
- PostgreSQL `16+` (ou `embedded-postgres` installé dans `venv/`)

### 2. Configuration de l'environnement
```bash
cp .env.example .env
# Renseigner DB_PASSWORD, SECRET_KEY et (optionnel) NOTCHPAY_PUBLIC_KEY dans .env
```

### 3. Installation & lancement
```bash
# Backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate

# Frontend
cd frontend && npm ci && cd ..

# Lancement complet (PostgreSQL local + Django :8000 + Vite :5173)
./start_dev.sh
```

Pour peupler les écoles de démonstration (FR & EN) :
```bash
DEMO_USER_PASSWORD=<mot_de_passe> ./venv/bin/python manage.py seed_demo_data
```

---

## Tests & Qualité de code

```bash
# Tests Backend + couverture
coverage run manage.py test --verbosity=1
coverage report --skip-empty

# Lint Backend (Ruff)
ruff check .

# Lint, Tests unitaires (Vitest) & Build Frontend
cd frontend
npm run lint
npm run test
npm run build
```

---

## Déploiement Production

Consultez [DEPLOY.md](DEPLOY.md) et [deploy/SMOKE_STAGING.md](deploy/SMOKE_STAGING.md) pour la mise en production complète (Docker Compose, Nginx, TLS Let's Encrypt, Celery, backups automatiques).

## Licence

Propriétaire — © 2026 EduCore / CodeCraft Cortex. Tous droits réservés.
