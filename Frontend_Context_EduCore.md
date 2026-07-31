# Fichier de context Frontend - EduCore
┌─────────────────────────────────────────────────────────────┐
│  PHASE 1 — Fondations & Auth                               │
│  Durée estimée : 2-3 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Initialisation React (Vite + Tailwind + React Router)   │
│  → Structure des dossiers et charte UI/UX EduCore          │
│  → Page de login (JWT, stockage token)                     │
│  → Gestion des rôles (admin, comptable, enseignant)        │
│  → Layout principal (sidebar, header, zone contenu)        │
│  → Intercepteur Axios (token auto + refresh)               │
│  → Page 404 et route protégée                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 2 — Dashboard & Alertes                             │
│  Durée estimée : 2-3 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Dashboard adaptatif selon le rôle                       │
│  → Indicateurs (élèves, encaissements, présences)          │
│  → Graphiques encaissements (Recharts)                     │
│  → Barre de progression parrainage                         │
│  → Bannière alertes (abonnement, créances)                 │
│  → Statut abonnement + bouton renouveler                   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 3 — Gestion des Élèves                              │
│  Durée estimée : 3-4 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Liste élèves (recherche, filtres, pagination)           │
│  → Fiche élève détaillée                                   │
│  → Formulaire création/modification élève                  │
│  → Import CSV/Excel avec aperçu des résultats              │
│  → Export Excel liste élèves                               │
│  → Gestion classes et niveaux                              │
│  → Historique paiements par élève                          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 4 — Module Finances & Reçus                         │
│  Durée estimée : 3-4 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Saisie d'un paiement (formulaire + confirmation)        │
│  → Liste transactions (filtres, pagination)                │
│  → Téléchargement reçu PDF                                 │
│  → Annulation transaction (avec motif)                     │
│  → Gestion types de frais                                  │
│  → Page vérification reçu publique (QR code)               │
│  → Tableau de bord financier (graphiques par mois)         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 5 — Présences & Notes                               │
│  Durée estimée : 3-4 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Pointage présences (liste classe + statuts)             │
│  → Historique présences par classe/date                    │
│  → Taux d'absentéisme                                      │
│  → Saisie notes par matière et trimestre                   │
│  → Saisie en masse (tableau notes)                         │
│  → Génération bulletins (par classe)                       │
│  → Téléchargement bulletin PDF                             │
│  → Signature électronique bulletin (directeur)             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 6 — Examens & Emploi du temps                       │
│  Durée estimée : 2-3 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Calendrier des sessions d'examen                        │
│  → Création/modification épreuves                          │
│  → Détection conflits (salle, surveillant, classe)         │
│  → Génération convocations PDF                             │
│  → Emploi du temps hebdomadaire (grille visuelle)          │
│  → Export emploi du temps Excel                            │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 7 — RH, Stocks & Super Admin                        │
│  Durée estimée : 3-4 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Fiche personnel (liste, création, modification)         │
│  → Contrats et absences du personnel                       │
│  → Fiches de paie (génération, impression)                 │
│  → Gestion stocks (entrées, sorties, ventes)               │
│  → Alertes rupture de stock                                │
│  → Interface Super Admin (toutes les écoles)               │
│  → Activation manuelle abonnement                          │
│  → Backups depuis l'interface                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 8 — Personnalisation & Paramètres                   │
│  Durée estimée : 2 jours                                   │
├─────────────────────────────────────────────────────────────┤
│  → Upload logo école (apparaît sur reçus et bulletins)     │
│  → Paramètres thème couleurs                               │
│  → Profil utilisateur (modifier infos, mot de passe)       │
│  → Gestion utilisateurs de l'école                         │
│  → Paramètres école (année scolaire, informations)         │
│  → Abonnement & parrainage (statut, code, progression)     │
│  → Basculer FR/EN (i18n) — socle i18next + Django          │
│     Langues locales (wolof, haoussa…) : PAUSE              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 9 — Mode hors-ligne PWA                             │
│  Durée estimée : 3-4 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Service Worker (cache assets + API GET)                 │
│  → IndexedDB / Dexie.js (stockage local)                   │
│  → File d'attente des actions hors-ligne                   │
│  → Background Sync (resync automatique)                    │
│  → Reçu provisoire hors-ligne (sans signature RSA)         │
│  → Bannière statut connecté / hors-ligne / sync            │
│  → Manifest PWA (icônes, splash screen, installable)       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PHASE 10 — Tests, Optimisation & Déploiement              │
│  Durée estimée : 2-3 jours                                 │
├─────────────────────────────────────────────────────────────┤
│  → Tests composants React (Vitest)                         │
│  → Optimisation bundle (lazy loading, code splitting)      │
│  → Responsive mobile/tablette                              │
│  → Build production + Docker                               │
│  → Nginx config frontend + SSL                             │
│  → Variables d'environnement production                    │
│  → Déploiement final sur VPS                               │
└─────────────────────────────────────────────────────────────┘