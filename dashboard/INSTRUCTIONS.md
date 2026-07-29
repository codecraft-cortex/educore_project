# Étape 5c — Dashboard & Statistiques

## Fichiers à modifier dans EduPro/

### 1. edupro/settings.py — Ajouter 'dashboard' dans INSTALLED_APPS
```python
LOCAL_APPS = [
    'core',
    'schools',
    'accounts',
    'students',
    'finances',
    'attendance',
    'dashboard',   # ← AJOUTER
]
```

### 2. edupro/urls.py — Ajouter la route dashboard
```python
path('api/dashboard/', include('dashboard.urls')),
```

## Endpoints disponibles après intégration
```
GET /api/dashboard/              → Dashboard adaptatif selon rôle
GET /api/dashboard/admin/        → Dashboard admin/directeur
GET /api/dashboard/comptable/    → Dashboard comptable
GET /api/dashboard/enseignant/   → Dashboard enseignant
GET /api/dashboard/charts/finances/?periode=month&annees=1
GET /api/dashboard/stats/presences/?classe_id=1&date_from=2026-01-01
GET /api/dashboard/alertes/      → Alertes actives
```

## Lancer les tests
```bash
python3 manage.py test dashboard -v 1   # → 27 tests OK
```
