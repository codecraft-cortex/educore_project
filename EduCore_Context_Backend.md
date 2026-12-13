# EduCore — Fichier de Contexte Backend
**Date de génération :** Juillet 2026
**Projet :** EduCore (déployé localement sous le nom EduPro)
**Stack :** Django 4.2 + PostgreSQL + DRF + JWT

---

## 🏗️ Architecture générale

```
Stack Backend :
├── Django 4.2 (Python 3.12)
├── PostgreSQL 16 (port 5433)
├── Django REST Framework + JWT (SimpleJWT)
├── Cryptographie RSA-2048 (traçabilité financière)
├── ReportLab (génération PDF)
├── openpyxl + pandas (Excel/CSV)
└── Gunicorn + Nginx (production)

Structure du projet (dossier : ~/Desktop/Projects/EduPro/) :
├── edupro/          → Config Django (settings, urls, wsgi)
├── middleware/      → TenantMiddleware, SubscriptionMiddleware
├── core/            → TenantModel, TenantManager, Permissions
├── schools/         → School, Subscription, Referral
├── accounts/        → CustomUser (5 rôles)
├── students/        → Student, Classe, Niveau, Note, Bulletin...
├── finances/        → Transaction, FeeType (traçabilité RSA)
├── attendance/      → Attendance, AttendanceSession
├── dashboard/       → Statistiques par rôle
├── superadmin/      → Super Admin central EduCore
├── exams/           → Examens, Emploi du temps
├── hr/              → RH Personnel (EN COURS)
└── stock/           → Stocks & Uniformes (EN COURS)
```

---

## ✅ Étapes RÉALISÉES ET VALIDÉES

### Étape 1 — Initialisation Django
- Structure du projet avec apps séparées
- Multi-tenant : TenantMiddleware (détection école par sous-domaine)
- SubscriptionMiddleware (vérification abonnement + période de grâce)
- Modèle School + Subscription + CustomUser (5 rôles)
- JWT configuré (8h access / 30j refresh)
- CORS wildcard *.educore.cm
- Docker + Nginx + docker-compose.yml
- **Tests :** ✅ 0 erreur

### Étape 2 — Modèles de données
- Student, Classe, Niveau (gestion élèves)
- FeeType, Transaction (finances, append-only)
- Attendance, AttendanceSession (présences)
- Migrations générées et appliquées
- **Tests :** ✅ migrations OK

### Étape 3 — API Auth JWT
- Login / Logout / Refresh token
- Profil utilisateur (GET/PATCH /api/auth/me/)
- Changement de mot de passe
- Gestion utilisateurs par école (admin)
- Token blacklist (logout propre)
- **Tests :** ✅ migrations token_blacklist OK

### Étape 4 — API Métier
- CRUD Niveaux, Classes, Matières
- CRUD Élèves avec recherche, filtres, pagination
- Import CSV template (placeholder)
- Export liste élèves
- CRUD Types de frais
- CRUD Transactions (paiements)
- Annulation transaction (corrective)
- Pointage présences (bulk)
- Tableau de bord financier (totaux par mois/type)
- **Tests :** ✅ API fonctionnelle

### Étape 5 — Traçabilité RSA complète
- Hash SHA-256 de chaque transaction
- Signature RSA-2048 avec PSS padding
- Chaîne de hash (chaque TX pointe vers la précédente)
- Vérification publique par QR code (/api/verify/{uuid}/)
- Vérification chaîne complète (/api/finances/chain/verify/)
- Reçu PDF A5 avec QR code (ReportLab)
- Clés RSA générées via `python3 manage.py generate_rsa_keys`
- Mode dégradé si clé absente (signature provisoire)
- **Tests :** ✅ 11 tests (signature, falsification, annulation, PDF)

### Étape 5b — Gestion académique avancée
- Modèles : Serie, Matiere, PeriodeEvaluation, Note, Bulletin
- Saisie notes par matière/trimestre (unitaire + bulk)
- Calcul automatique moyenne pondérée
- Calcul des rangs par classe
- Mentions automatiques (Très Bien, Bien, Assez Bien...)
- Signature électronique directeur sur bulletins (SHA-256)
- Génération bulletins PDF (ReportLab, A4)
- Import élèves CSV/Excel (pandas)
- Export liste élèves Excel (openpyxl)
- Template CSV téléchargeable
- **Tests :** ✅ 22 tests

### Étape 5c — Dashboard & Statistiques
- Dashboard Admin : élèves, finances, présences, créances, alertes
- Dashboard Comptable : transactions récentes, types frais, semaines
- Dashboard Enseignant : mes classes, mes matières, présences du jour
- Graphiques encaissements (par mois / par semaine)
- Statistiques présences par classe et période
- Alertes : abonnement expirant, créances, grâce
- Endpoint adaptatif selon rôle (/api/dashboard/)
- **Tests :** ✅ 27 tests

### Étape 5d — Super Admin central
- Statistiques agrégées toutes écoles (MRR, ARR, écoles actives...)
- Liste paginée des écoles avec filtres (search, status, plan)
- Détail école avec stats (élèves, transactions, abonnement)
- Activation manuelle d'abonnement (Phase 1 sans CinetPay)
- Gestion early adopters (20 premières écoles)
- Backup base de données (pg_dump)
- Liste des backups disponibles
- Admin Django personnalisé (EduCoreAdminSite)
- Permission IsSuperAdmin séparée
- **Tests :** ✅ 30 tests

### Modèle économique & Parrainage (intégré dans schools/)
- Plan unique Premium avec 4 sous-plans :
  - Mensuel Classique : 20 000 FCFA / 30j
  - Mensuel Fidélité : 15 000 FCFA / 30j (dans les délais)
  - Annuel Standard : 120 000 FCFA / 365j
  - Annuel Promo : 100 000 FCFA / 365j (early adopters ou bonus)
- 2 mois offerts au 1er abonnement (tous plans)
- Logique fidélité : mois sauté → 20 000F ce mois, restauré après
- Code parrainage unique 8 caractères par école
- Bonus débloqué après 3 parrainages validés → annuel 100 000F à vie
- 20 premiers slots early adopter → annuel 100 000F
- Barre de progression parrainage (0/3 → 3/3)
- Règles strictes : pas d'auto-parrainage, une école = un parrain max
- **Tests :** ✅ 28 tests (plans, fidélité, parrainage, early adopters)

### Étape 5e — Examens & Emploi du temps
- Modèle Salle (capacité, type)
- Modèle ExamSession (BEPC, BAC, compositions...)
- Modèle Epreuve (matière, classe, salle, horaire, surveillant)
- Modèle EmploiDuTemps (créneaux hebdomadaires)
- Détection conflits automatique :
  - Conflit de salle (même créneau)
  - Conflit de surveillant
  - Conflit de classe (deux épreuves au même moment)
- Génération convocations PDF individuelles
- Export emploi du temps Excel
- Vérification conflits globaux (/api/exams/conflicts/)
- **Tests :** ✅ 17 tests

---

## 🔄 Étapes EN COURS

### Étape 5f — Module RH & Stocks (TERMINÉ)

**Fait :**
- `hr/models.py` : Personnel, Contrat, AbsencePersonnel, FichePaie
- `hr/serializers.py` : Serializers pour tous les modèles RH
- `hr/views.py` + `hr/urls.py` + `hr/admin.py`
- `stock/models.py` : ArticleStock, MouvementStock
- `stock/serializers.py` + `stock/views.py` + `stock/urls.py` + `stock/admin.py`
- Intégration dans `settings.py`, `urls.py` et migrations validées.

---

## ❌ Étapes RESTANTES (non commencées ou partiellement terminées)

### Étape 5g — Personnalisation & Transversal (TERMINÉ)
- Logo école sur reçus, bulletins, interface (Fait)
- Thème couleurs personnalisable par école (Fait, champ `theme_color` ajouté)
- Champs personnalisés dans les formulaires (Fait)
- Signature électronique directeur (Fait)
- Support bilingue FR/EN (Fait : `LANGUAGES`, `LocaleMiddleware`, `locale/fr|en`)
  - Langues locales (wolof, haoussa, etc.) : **PAUSE** — traduction participative plus tard
- Interface de gestion backups (Fait)

### Étape 6 — Frontend React PWA
- Dashboard React (indicateurs, graphiques)
- Gestion élèves (liste, fiche, import)
- Module paiements (saisie, reçu, annulation)
- Module présences (pointage, historique)
- Module notes & bulletins
- Module examens & emploi du temps
- Authentification JWT côté React

### Étape 7 — Mode hors-ligne PWA
- Service Worker (cache assets + API GET)
- IndexedDB / Dexie.js (stockage local)
- Background Sync (resynchronisation auto)
- Bannière statut hors-ligne / synchronisation
- Reçu provisoire hors-ligne (sans signature RSA)

### Étape 8 — Déploiement production
- VPS Ubuntu + Docker Compose
- Certbot wildcard *.educore.cm (SSL)
- Nginx configuration finale
- CI/CD basique (GitHub Actions)
- Monitoring uptime

---

## 📊 Résumé des tests

| Module        | Tests | Statut |
|---------------|-------|--------|
| Traçabilité   | 11    | ✅     |
| Académique 5b | 22    | ✅     |
| Dashboard 5c  | 27    | ✅     |
| Super Admin 5d| 30    | ✅     |
| Parrainage    | 28    | ✅     |
| Examens 5e    | 17    | ✅     |
| RH 5f         | —     | 🔄     |
| Stocks 5f     | —     | 🔄     |
| **TOTAL**     | **135+** | —  |

---

## 🔧 Configuration actuelle (EduPro local)

```
DB_NAME=edupro_db
DB_USER=edupro_user
DB_PASSWORD=<votre-mot-de-passe-db>
DB_HOST=localhost
DB_PORT=5433

EDUCORE_PRIVATE_KEY_PATH=/home/codecraft/Desktop/Projects/EduPro/.edupro_keys/private_key.pem
EDUCORE_PUBLIC_KEY_PATH=/home/codecraft/Desktop/Projects/EduPro/.edupro_keys/public_key.pem

DEBUG=True
SECRET_KEY=dev-secret-key-...
```

## 📍 Endpoints API disponibles

```
/api/auth/login/              POST  — Connexion JWT
/api/auth/logout/             POST  — Déconnexion
/api/auth/refresh/            POST  — Refresh token
/api/auth/me/                 GET/PATCH — Profil
/api/auth/users/              GET/POST  — Gestion utilisateurs

/api/schools/profile/         GET/PATCH — Profil école
/api/schools/subscription/    GET       — Statut abonnement
/api/schools/subscription/renew/ GET/POST — Renouvellement
/api/schools/referral/        GET       — Statut parrainage
/api/schools/referral/apply/  POST      — Appliquer code parrainage
/api/schools/pricing/         GET       — Grille tarifaire (public)

/api/students/                GET/POST  — Élèves
/api/students/{id}/           GET/PATCH/DELETE
/api/students/classes/        GET/POST  — Classes
/api/students/niveaux/        GET/POST  — Niveaux
/api/students/matieres/       GET/POST  — Matières
/api/students/import/         GET/POST  — Import CSV
/api/students/export/         GET       — Export Excel
/api/students/notes/          GET/POST  — Notes
/api/students/notes/bulk/     POST      — Saisie en masse
/api/students/bulletins/      GET       — Bulletins
/api/students/bulletins/generate/ POST  — Générer bulletins classe
/api/students/bulletins/{id}/download/ GET — PDF bulletin
/api/students/bulletins/{id}/signer/   POST — Signer bulletin

/api/finances/fees/           GET/POST  — Types de frais
/api/finances/transactions/   GET/POST  — Transactions
/api/finances/transactions/{id}/cancel/ POST — Annuler
/api/finances/transactions/{id}/recu/   GET  — PDF reçu
/api/finances/dashboard/      GET       — Tableau de bord
/api/finances/chain/verify/   GET       — Vérifier chaîne
/api/verify/{uuid}/           GET       — Vérifier reçu (public)

/api/attendance/              POST      — Pointer présences
/api/attendance/sessions/     GET       — Sessions
/api/attendance/detail/       GET       — Détail par classe/date

/api/dashboard/               GET       — Dashboard adaptatif
/api/dashboard/charts/finances/ GET     — Graphiques
/api/dashboard/stats/presences/ GET     — Stats présences
/api/dashboard/alertes/       GET       — Alertes actives

/api/superadmin/stats/        GET       — Stats globales
/api/superadmin/schools/      GET       — Liste toutes écoles
/api/superadmin/schools/{id}/activate/ POST — Activation manuelle
/api/superadmin/backups/      GET/POST  — Backups

/api/exams/sessions/          GET/POST  — Sessions examen
/api/exams/epreuves/          GET/POST  — Épreuves
/api/exams/emploi-du-temps/   GET/POST  — EDT
/api/exams/conflicts/         GET       — Détection conflits
/api/exams/epreuves/{id}/convocation/{student_id}/ GET — PDF convocation

/api/health/                  GET       — Health check (public)
```
