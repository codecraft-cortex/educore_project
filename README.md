# Gescole — Étape 1 : Structure de base

## Installation

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. Configurer l'environnement
cp .env.example .env
# Éditer .env avec vos valeurs

# 3. Appliquer les migrations
python manage.py migrate

# 4. Créer un superutilisateur
python manage.py createsuperuser

# 5. Lancer le serveur
python manage.py runserver
```

## Structure des dossiers

```
EduPro/
├── edupro/          → Configuration Django (settings, urls, wsgi)
├── middleware/      → TenantMiddleware + SubscriptionMiddleware
├── core/            → TenantModel, TenantManager, Permissions
├── schools/         → Modèles School et Subscription
├── accounts/        → CustomUser (5 rôles)
├── students/        → (Étape 2)
├── finances/        → (Étape 2)
├── attendance/      → (Étape 2)
└── manage.py
```

## Note importante
Le fichier `edupro/settings.py` REMPLACE le settings.py original.
Faire une sauvegarde avant de remplacer.
