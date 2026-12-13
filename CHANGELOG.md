# Changelog — EduCore

Toutes les évolutions notables de la plateforme EduCore sont documentées dans ce fichier.

## [1.0.0] — 2026-12-13

### Ajouté
- **Console SuperAdmin Control Plane** : refonte complète distincte de l'espace école (barre de commande horizontale à 2 niveaux, palette `Ctrl+K`, télémétrie MRR/ARR, graphique 6 mois glissants, gestionnaire de sauvegardes PostgreSQL par périmètre, jauge Early Adopters).
- **Présences par matière & durée (`1h–4h`)** : pointage par matière avec cumul automatique des heures d'absence reporté sur les bulletins PDF.
- **4 modèles de Tableaux d'Honneur bilingues** : *Prestige Royal*, *Moderne Géométrique*, *Académique Classique* et *Excellence Or* avec sceau cérémonial et détourage automatique du logo établissement.
- **Passage d'année & Paliers d'orientation** : statut *En attente de choix* (`PENDING`) pour les classes d'orientation avec affectation guidée lors du paiement de la rentrée.
- **Nouvelle grille tarifaire officielle** : `10 000 / 27 000 / 48 000 / 84 000 FCFA`, offre lancement / parrainage `70 000 FCFA/an`, élèves illimités.
- **Qualité & CI/CD** : configuration Ruff & coverage (`pyproject.toml`), `requirements.lock`, Dependabot, tests unitaires frontend **Vitest**, documentation (`README.md`, `CONTRIBUTING.md`).

### Corrigé
- Résolution automatique de `pg_dump` (`embedded_postgres` / système) et répertoire de backup accessible en écriture dans `superadmin/services.py`.
- Correction `KeyError: 9` dans `superadmin/services.py` suite au retrait de l'offre 9 mois.
- Correction de l'interpolation i18n et de l'alignement sur `YearRolloverSettings.jsx`.
- Isolation complète de `RenewIdempotencyTests` (`@override_settings`) pour exécution CI sans `.env`.
- Suppression des mots de passe par défaut codés en dur dans les commandes de peuplement et scripts locaux.
