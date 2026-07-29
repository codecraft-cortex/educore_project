# 🔍 Analyse Complète du Projet EduCore (Gescole)

**Date :** 26 juillet 2026  
**Chemin :** `/home/codecraft/Desktop/Projects/EduCore`

---

## 📋 Vue d'ensemble

**Gescole** est une plateforme SaaS multi-tenant de **gestion scolaire** conçue pour le marché camerounais. Le projet est déployé localement sous le nom **EduPro/EduCore**.

| Caractéristique | Détail |
|---|---|
| **Framework** | Django 6.0 + Django REST Framework |
| **Base de données** | PostgreSQL 16 (port 5433), SQLite pour les tests |
| **Auth** | JWT via SimpleJWT (8h access / 30j refresh) |
| **Multi-tenant** | Par sous-domaine (`*.gescole.cm`) |
| **Sécurité financière** | SHA-256 + RSA-2048 (chaîne de hash infalsifiable) |
| **Génération PDF** | ReportLab (reçus A5, bulletins A4, convocations) |
| **Import/Export** | pandas + openpyxl (CSV/Excel) |
| **Total lignes Python** | **~8 893 lignes** (hors migrations, venv, __pycache__) |

---

## 🏗️ Architecture Multi-Tenant

```mermaid
graph TD
    A[Requête HTTP] --> B[TenantMiddleware]
    B -->|Détection sous-domaine| C{Sous-domaine trouvé?}
    C -->|Oui| D[SubscriptionMiddleware]
    C -->|Non| E[Passe sans school]
    D -->|Actif| F[Vue API]
    D -->|Grâce 7j| G[Vue API + Warning]
    D -->|Expiré| H[403 Forbidden]
    F --> I[TenantManager.for_school]
    I --> J[Données isolées par école]
```

> [!IMPORTANT]
> **Isolation des données** : Tous les modèles métier héritent de `TenantModel` (classe abstraite dans `core/models.py`) qui ajoute automatiquement un champ `school` FK. Le `TenantManager` filtre systématiquement par école.

---

## 📊 Répartition du code par application

| Application | Lignes | Rôle |
|---|---:|---|
| `edupro/` | 337 | Configuration Django (settings, urls, wsgi) |
| `core/` | 117 | TenantModel, TenantManager, Permissions |
| `middleware/` | 134 | TenantMiddleware, SubscriptionMiddleware |
| `accounts/` | 424 | CustomUser (5 rôles), auth JWT |
| `schools/` | 1 222 | School, Subscription, Referral, pricing |
| `students/` | 1 666 | Élèves, Classes, Notes, Bulletins, Import/Export |
| `finances/` | 1 439 | Transactions RSA, Reçus PDF, traçabilité |
| `attendance/` | 354 | Présences, Sessions d'appel |
| `dashboard/` | 1 057 | Dashboard adaptatif par rôle, graphiques |
| `superadmin/` | 1 147 | Admin central Gescole, stats agrégées, backups |
| `exams/` | 974 | Sessions examen, emplois du temps, conflits |
| **Total** | **8 871** | — |

---

## 🗂️ Applications détaillées

### 1. `core/` — Fondations multi-tenant

- [TenantModel](file:///home/codecraft/Desktop/Projects/EduCore/core/models.py) : Classe abstraite (school FK, created_at, updated_at)
- [TenantManager](file:///home/codecraft/Desktop/Projects/EduCore/core/managers.py) : QuerySet filtré `for_school(school)`
- [Permissions](file:///home/codecraft/Desktop/Projects/EduCore/core/permissions.py) : `IsSameSchool`, `IsSchoolAdmin`, `IsAccountant`, `IsTeacherOrAbove`

### 2. `accounts/` — Gestion des utilisateurs

- [CustomUser](file:///home/codecraft/Desktop/Projects/EduCore/accounts/models.py) : Hérite de `AbstractUser`, 5 rôles :
  - `super_admin` — Super Admin central Gescole
  - `admin` — Administrateur d'école
  - `accountant` — Comptable
  - `teacher` — Enseignant
  - `readonly` — Lecture seule
- Endpoints : login, logout, refresh, profil, gestion utilisateurs

### 3. `schools/` — Écoles & Abonnements

- [School](file:///home/codecraft/Desktop/Projects/EduCore/schools/models.py#L18-L108) : Nom, sous-domaine, logo, parrainage
- [Subscription](file:///home/codecraft/Desktop/Projects/EduCore/schools/models.py#L110-L403) : Politique tarifaire complète avec 4 plans :
  
  | Plan | Prix | Durée |
  |---|---:|---:|
  | Mensuel Classique | 20 000 FCFA | 30j |
  | Mensuel Fidélité | 15 000 FCFA | 30j |
  | Annuel Standard | 120 000 FCFA | 365j |
  | Annuel Promo | 100 000 FCFA | 365j |

- [Referral](file:///home/codecraft/Desktop/Projects/EduCore/schools/models.py#L410-L493) : Système de parrainage (3 filleuls → bonus annuel à vie)
- **Logique fidélité** : renouvellement dans les délais → 15 000 FCFA ; mois sauté → 20 000 FCFA ce mois, restauré ensuite
- **2 mois offerts** au 1er abonnement (tous plans)
- **20 premières écoles** → tarif annuel promo automatique

### 4. `students/` — Gestion académique

- [Student](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L60-L97) : Matricule, info personnelle, parents, champs custom JSON
- [Niveau](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L9-L16), [Serie](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L19-L26), [Classe](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L29-L43), [Matiere](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L46-L57)
- [Note](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L116-L136) : Notes sur 20, pondération par coefficient
- [Bulletin](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L139-L181) : Moyenne pondérée, rangs, mentions, signature directeur (SHA-256)
- Import CSV/Excel, Export Excel, génération PDF bulletins

### 5. `finances/` — Traçabilité financière RSA

- [FeeType](file:///home/codecraft/Desktop/Projects/EduCore/finances/models.py#L10-L26) : Types de frais (scolarité, pension, etc.)
- [Transaction](file:///home/codecraft/Desktop/Projects/EduCore/finances/models.py#L28-L118) : **APPEND-ONLY**, chaîne de hash SHA-256 + signature RSA-2048
  - Protection contre la modification (override `save()`)
  - Annulation par transaction corrective (montant négatif)
  - UUID pour vérification publique par QR code
- [transaction_service.py](file:///home/codecraft/Desktop/Projects/EduCore/finances/services/transaction_service.py) : Logique RSA complète
- [receipt.py](file:///home/codecraft/Desktop/Projects/EduCore/finances/receipt.py) : Génération reçus PDF A5 avec QR code

### 6. `attendance/` — Présences

- [Attendance](file:///home/codecraft/Desktop/Projects/EduCore/attendance/models.py#L8-L51) : Statuts (présent, absent, retard, excusé)
- [AttendanceSession](file:///home/codecraft/Desktop/Projects/EduCore/attendance/models.py#L54-L87) : Sessions d'appel avec taux de présence

### 7. `dashboard/` — Tableaux de bord

- [services.py](file:///home/codecraft/Desktop/Projects/EduCore/dashboard/services.py) : Dashboard adaptatif selon le rôle :
  - **Admin** : élèves, finances, présences, créances, alertes
  - **Comptable** : transactions récentes, encaissements, types frais
  - **Enseignant** : mes classes, mes matières, présences du jour
- Graphiques encaissements par mois/semaine, stats présences

### 8. `superadmin/` — Administration centrale

- [services.py](file:///home/codecraft/Desktop/Projects/EduCore/superadmin/services.py) : Stats agrégées (MRR, ARR, écoles actives)
- [admin.py](file:///home/codecraft/Desktop/Projects/EduCore/superadmin/admin.py) : GescoleAdminSite personnalisé
- Activation manuelle d'abonnement, gestion early adopters, backups pg_dump

### 9. `exams/` — Examens & Emploi du temps

- [Salle](file:///home/codecraft/Desktop/Projects/EduCore/exams/models.py#L9-L23), [ExamSession](file:///home/codecraft/Desktop/Projects/EduCore/exams/models.py#L26-L58), [Epreuve](file:///home/codecraft/Desktop/Projects/EduCore/exams/models.py#L61-L128), [EmploiDuTemps](file:///home/codecraft/Desktop/Projects/EduCore/exams/models.py#L131-L199)
- **Détection automatique de conflits** : salle, surveillant, classe
- Convocations PDF individuelles, export emploi du temps Excel

---

## 🧪 Tests unitaires

| Module | Fichier de test | Nb tests |
|---|---|---:|
| Finances (Traçabilité) | [test_traceability.py](file:///home/codecraft/Desktop/Projects/EduCore/finances/tests/test_traceability.py) | 9 |
| Finances (Reçus) | [test_receipt.py](file:///home/codecraft/Desktop/Projects/EduCore/finances/tests/test_receipt.py) | 2 |
| Students (Académique) | [test_academic.py](file:///home/codecraft/Desktop/Projects/EduCore/students/tests/test_academic.py) | 22 |
| Dashboard | [test_dashboard.py](file:///home/codecraft/Desktop/Projects/EduCore/dashboard/tests/test_dashboard.py) | 27 |
| Schools (Abonnement) | [test_subscription.py](file:///home/codecraft/Desktop/Projects/EduCore/schools/tests/test_subscription.py) | 28 |
| Super Admin | [test_superadmin.py](file:///home/codecraft/Desktop/Projects/EduCore/superadmin/tests/test_superadmin.py) | 30 |
| Examens | [test_exams.py](file:///home/codecraft/Desktop/Projects/EduCore/exams/tests/test_exams.py) | 17 |
| **Total** | — | **135** |

> [!NOTE]
> Les modules `accounts/` et `attendance/` ont des fichiers `tests.py` vides (contenant seulement `# Create your tests here.`).

---

## 🔐 Sécurité & Points forts

1. **Traçabilité financière infalsifiable** — Chaîne de hash SHA-256 + signatures RSA-2048 avec PSS padding. Chaque transaction pointe vers le hash de la précédente → toute altération casse la chaîne.
2. **Protection APPEND-ONLY** — La méthode `save()` de Transaction lève une `ValueError` si on tente de modifier des champs d'une transaction confirmée.
3. **Multi-tenant strict** — TenantManager + TenantMiddleware isolent les données par école.
4. **JWT avec blacklist** — Logout propre via token blacklist.
5. **Période de grâce** — 7 jours après expiration de l'abonnement, accès avec avertissement.
6. **Mode dégradé RSA** — Si la clé privée est absente, les transactions sont signées avec le préfixe `NO_KEY:`.

---

## 🔀 Migrations

| Application | Fichiers de migration |
|---|---:|
| `schools/` | 9 |
| `students/` | 4 |
| `finances/` | 3 |
| `attendance/` | 3 |
| `accounts/` | 2 |
| `exams/` | 2 |

---

## 🌐 Surface API

L'API expose **~40 endpoints** organisés par domaine métier :

- `/api/auth/` — 5 endpoints (login, logout, refresh, profil, gestion users)
- `/api/schools/` — 5 endpoints (profil, abonnement, renouvellement, parrainage, pricing)
- `/api/students/` — 13 endpoints (CRUD, import/export, notes, bulletins)
- `/api/finances/` — 7 endpoints (frais, transactions, annulation, reçu PDF, vérification)
- `/api/attendance/` — 3 endpoints (pointage, sessions, détail)
- `/api/dashboard/` — 4 endpoints (dashboard adaptatif, graphiques, alertes)
- `/api/superadmin/` — 4 endpoints (stats, écoles, activation, backups)
- `/api/exams/` — 5 endpoints (sessions, épreuves, emploi du temps, conflits, convocations)
- `/api/health/` — 1 endpoint (health check public)
- `/api/verify/` — 1 endpoint (vérification reçu par QR code, public)

---

## ⚠️ Points d'attention & Problèmes potentiels

### 🔴 Critiques

1. **SECRET_KEY en dur dans le fallback** — `settings.py` L23 : `SECRET_KEY = env('SECRET_KEY', 'changeme-in-production')`. Le fallback est une chaîne faible — risque si `.env` ne définit pas `SECRET_KEY` en production.

2. **Chemins RSA dans `.env` pointent vers `/home/codecraft/Desktop/Projects/EduPro/`** (ancien nom) alors que le projet est dans `EduCore/`. Les clés pourraient ne pas être trouvées.

3. **`db.sqlite3` présent à la racine** (131 Ko) — Probablement un résidu. Le projet est configuré pour PostgreSQL (`edupro_db` sur le port 5433). Ce fichier ne devrait pas être versionné.

4. **Dossier fantôme** : `{edupro,middleware,core,schools,accounts,students,finances,attendance,static,templates,media}` — un dossier nommé littéralement avec des accolades bash (erreur de commande `mkdir`). À supprimer.

### 🟡 Avertissements

5. **Bare `except` dans `Student.solde`** — [students/models.py L96](file:///home/codecraft/Desktop/Projects/EduCore/students/models.py#L96) : `except:` catch-all silencieux, masque les erreurs potentielles. Devrait être `except Exception:` au minimum.

6. **Incohérence version Django** — Le `requirements.txt` spécifie `Django==6.0.*` mais le contexte backend mentionne `Django 4.2`. Le `settings.py` indique `Django 5.x` en commentaire. Clarifier la version réelle.

7. **`BLACKLIST_AFTER_ROTATION = False`** — Les refresh tokens ne sont pas blacklistés après rotation, ce qui pourrait permettre la réutilisation d'anciens tokens.

8. **Tests manquants** — `accounts/tests.py` et `attendance/tests.py` sont vides. La couverture de test de l'authentification et des présences est inexistante.

9. **Pas de `.gitignore` visible** dans le répertoire listé. Risque de commit de `venv/`, `db.sqlite3`, `__pycache__/`, `.env`, clés RSA.

10. **Modules RH et Stocks** — Mentionnés dans le contexte backend comme "en cours" mais les dossiers `hr/` et `stock/` **ne sont pas présents** dans le projet actuel.

### 🟢 Améliorations suggérées

11. **Ajouter du rate limiting** sur les endpoints d'authentification (`/api/auth/login/`) pour prévenir le brute force.

12. **Ajouter des health checks** plus complets (vérification DB, clés RSA, espace disque).

13. **Intégrer CinetPay** — La configuration est présente dans `settings.py` mais l'intégration n'est pas implémentée (activation manuelle uniquement).

14. **Frontend React PWA** — Défini dans le plan (Phase 6-10 dans [Frontend_Context_EduCore.md](file:///home/codecraft/Desktop/Projects/EduCore/Frontend_Context_EduCore.md)) mais **aucun code frontend n'existe encore**.

---

## 📈 Avancement global du projet

```mermaid
gantt
    title Progression EduCore/Gescole
    dateFormat X
    axisFormat %s

    section Backend
    Étape 1 - Init Django         :done, 0, 1
    Étape 2 - Modèles             :done, 1, 2
    Étape 3 - Auth JWT            :done, 2, 3
    Étape 4 - API Métier          :done, 3, 4
    Étape 5 - Traçabilité RSA     :done, 4, 5
    Étape 5b - Académique         :done, 5, 6
    Étape 5c - Dashboard          :done, 6, 7
    Étape 5d - Super Admin        :done, 7, 8
    Étape 5e - Examens            :done, 8, 9
    Étape 5f - RH & Stocks        :active, 9, 10

    section Frontend
    Phase 1-10 React PWA          :crit, 10, 20

    section Déploiement
    Docker + CI/CD                :12, 14
```

| Composant | Avancement |
|---|---|
| Backend API | ✅ **~85%** (RH/Stocks restants) |
| Tests unitaires | ✅ **135 tests** validés |
| Frontend React | ❌ **0%** — Non commencé |
| Mode hors-ligne PWA | ❌ **0%** — Non commencé |
| Déploiement production | ❌ **0%** — Non commencé |

---

## 🗂️ Arborescence résumée

```
EduCore/
├── edupro/              → Configuration Django (settings, urls)
├── core/                → TenantModel, TenantManager, Permissions
├── middleware/           → TenantMiddleware, SubscriptionMiddleware
├── accounts/            → CustomUser (5 rôles), Auth JWT
├── schools/             → School, Subscription, Referral (1222 lignes)
├── students/            → Élèves, Classes, Notes, Bulletins (1666 lignes)
├── finances/            → Transactions RSA, Reçus PDF (1439 lignes)
├── attendance/          → Présences, Sessions
├── dashboard/           → Dashboard adaptatif par rôle
├── superadmin/          → Admin central, stats agrégées, backups
├── exams/               → Examens, Emploi du temps, conflits
├── templates/           → (vide)
├── static/              → (vide)
├── media/               → Fichiers uploadés
├── .env                 → Configuration locale
├── requirements.txt     → Dépendances Python
├── manage.py            → Point d'entrée Django
├── db.sqlite3           → ⚠️ Résidu (PostgreSQL utilisé)
└── venv/                → Environnement virtuel Python
```
