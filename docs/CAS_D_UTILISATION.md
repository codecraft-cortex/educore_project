# EduCore — cas d’utilisation

Inventaire des usages que le code rend possibles (front + API), y compris des chemins peu évidents (paiement public, portail, offline, plateforme).

Les rôles école sont : **admin** (proviseur / censeur), **comptable** (intendant / économe), **enseignant**, **surveillant**, **lecture seule**, **élève**, **parent**. Le **superadmin** est un compte plateforme, pas un rôle d’école.

---

## 1. Public (sans compte)

| Cas | Ce que fait l’utilisateur |
|-----|---------------------------|
| Consulter la vitrine | Ouvre l’accueil : valeurs, tarifs, langue FR/EN. |
| Voir une démo / des références | Visite `/demo` et `/references`. |
| Choisir un plan avant inscription | Compare durées (1, 3, 6, 9, 12 mois), prix indicatif XAF, promo early adopter. |
| S’inscrire en tant qu’école | Saisit nom d’école, contact, e-mail, téléphone, ville, pays, mot de passe, plan (classique ou sandbox test), durée, code parrain optionnel. |
| Payer l’abonnement | Passe au checkout NotchPay (Mobile Money / carte), puis revient via le callback. |
| Vérifier un reçu sans se connecter | Scanne un QR ou saisit un n°, un UUID ou une URL ; télécharge le PDF public ; peut récupérer la clé publique pour un audit hors ligne. |
| Demander un mot de passe oublié | Crée un ticket traité à la main par le superadmin **et/ou** utilise un lien de confirmation (uid + token). |
| Vérifier un code parrain avant paiement | L’inscription interroge `/schools/referral/validate/` pendant la saisie. |
| Consulter les tarifs publics | Appel `GET /api/schools/pricing/` (landing et formulaire). |

Cas un peu déroutants :

- Le paiement d’**abonnement plateforme** (NotchPay) n’est pas le même flux que l’**encaissement des frais scolaires** (espèces / mobile money saisi dans l’école).
- Un plan **sandbox** existe uniquement pour tester un paiement, pas pour faire tourner une vraie école.
- La page « mot de passe oublié » ne réinitialise pas toujours seule : une partie passe par un **ticket support**.

---

## 2. Connexion et session

| Cas | Détail |
|-----|--------|
| Se connecter à une école | `POST /api/auth/login/` — identifiants, option « se souvenir de moi » (localStorage ~1 mois vs session d’onglet). |
| Se connecter en plateforme | `/login/platform` et `/superadmin/login` → `platform-login` (superadmin, sans école active obligatoire). |
| Choisir une école puis un rôle | Si plusieurs affiliations, écran « choisir l’école » : une personne peut avoir **plusieurs écoles** et **plusieurs rôles dans la même école**. |
| Changer d’école ou de rôle | `select-school` / `switch-school` émet de nouveaux JWT (rôle actif embarqué dans le token). |
| Impersonation support | Le superadmin peut ouvrir une session école avec un motif obligatoire. Les rôles **élève** et **parent** sont exclus. |
| Rafraîchir / se déconnecter | Refresh token, logout, changement de mot de passe depuis le compte (`/auth/me/password/`). |
| Être bloqué par la licence | Abonnement expiré, absent ou école désactivée → bannière rouge et accès métier coupé (un simple 403 réseau ne doit pas être pris pour une expiration). |
| Rester hors ligne | PWA : file locale pour créer un paiement, pointer en masse, saisir des notes en masse, ou enregistrer un mouvement de stock, puis resynchroniser au retour du réseau. |
| Changer la langue et l’échelle UI | FR/EN + accessibilité (zoom d’interface). |

Cas déroutants :

- Le rôle affiché n’est **pas** choisi au login : il vient de l’affiliation `UserSchool` après sélection.
- Un même utilisateur peut être admin dans une école et enseignant dans une autre.
- Un ancien service worker peut faire échouer le login s’il appelle encore `localhost` au lieu de `/api`.

---

## 3. Direction — rôle admin

| Cas | Détail |
|-----|--------|
| Tableau de bord direction | KPIs, graphiques financiers, présences, alertes. |
| Gérer les élèves | Créer, modifier, fiche, photo (servie via l’API, pas en fichier public), historique de paiements, import/export Excel. |
| Structurer l’établissement | Niveaux, séries, classes à partir d’un **catalogue** d’offres, matières, affectation d’enseignants (y compris en masse), périodes, import structure / matières / périodes. |
| Système éducatif | Francophone, anglophone ou bilingue ; mode Form 4 (groupes A/B/C **ou** Arts / Science). |
| Années scolaires | Lister, activer, clôturer / préparer une année. |
| Notes et bulletins | Saisie (dont bulk), import Excel, génération, signature, téléchargement unitaire ou en masse. Mode bulletin **séquentiel** (S1–S6 + annuel) ou **trimestriel hybride**. Seuil d’admission configurable (défaut 10). |
| Tableau d’honneur | Élèves éligibles, délivrance, PDF unitaire ou en lot. |
| Performance des enseignants | Stats de suivi pédagogique. |
| Présences | Pointage de classe, sessions, détail, export, import. |
| Examens | Salles, sessions, épreuves, convocations PDF par élève, détection de conflits, emploi du temps + export PDF. |
| Finances scolaires | Types de frais, montants par classe ou niveau, échéancier, checklist des frais récurrents, soldes élève, encaissement, annulation, reçu, vérification de la **chaîne de hachage**. |
| Comptabilité de l’école | Journal, écritures, synthèse, export — distinct du grand livre **plateforme**. |
| Stocks | Articles, mouvements, import Excel (le comptable y a aussi accès). |
| RH | Personnel synchronisé depuis les rôles école, contrats, absences du personnel, fiches de paie, heures enseignées. Paie **fixe** (salaire contrat) ou **horaire** (heures × taux matière-classe). |
| Utilisateurs école | Créer, modifier, désactiver, fixer un mot de passe, import Excel des rôles autorisés. |
| Portail familles | Lier un compte élève/parent à un dossier ; envoyer une invitation. |
| Paramètres | Profil école, logo (public), logo documents, notifications, sauvegardes (liste, téléchargement, aperçu de restauration). |
| Audit école | Consulter le journal d’audit de l’établissement. |
| Abonnement | Voir l’état, renouveler, checkout, parrainage (voir / appliquer / réclamer le bonus : 3 parrainages valides → annuel à 100 000 FCFA). |
| Notifications | Liste, marquer lu, tout marquer lu. |

---

## 4. Intendant / comptable

Même accès finances, stocks, comptabilité école et RH que l’admin pour les écrans prévus (`accountantPlus`, écriture des paiements, RH).

Il **ne** gère en général **pas** les paramètres avancés réservés à l’admin (utilisateurs, structure complète, réglages d’établissement).

Cas typiques :

- Encaisser un frais (y compris hors ligne, avec dédoublonnage si le serveur répond 409).
- Annuler une transaction sans casser la chaîne de reçus.
- Contrôler les impayés et la checklist des frais récurrents (générés aussi par une commande planifiée).
- Suivre le stock (fournitures, manuels, etc.).
- Produire ou consulter la paie et les heures.

---

## 5. Enseignant

| Cas | Détail |
|-----|--------|
| Voir le tableau de bord enseignant | Son activité, classes, alertes. |
| Consulter la liste des élèves | Lecture (pas création : réservée à l’admin). |
| Saisir les notes | Écran de notes + bulk, éventuellement hors ligne. |
| Bulletins, honneur, matières, emploi du temps, examens | Accès pédagogique en écriture avec l’admin. |
| Pointer les présences | Bulk présence, comme le surveillant. |
| Être évalué | Apparaît dans les stats de performance. |
| Être payé à l’heure | Si l’école est en mode horaire, ses heures confirmées alimentent la paie. |

Il n’a pas les écrans finances / stock / compta / RH / paramètres admin.

---

## 6. Surveillant

- Consulter les élèves.
- Gérer classes et présences (saisie, sessions, détail).
- Pas de saisie de notes, pas de finances, pas de paramètres.

Cas « bizarre » : le surveillant voit les classes via le même garde-fou que les présences, alors que l’enseignant voit aussi la pédagogie.

---

## 7. Lecture seule

- Liste et fiche élèves, tableau de bord académique en lecture.
- Pas de création d’élève, pas de pointage, pas de notes, pas d’argent.
- Rôle utilitaire (inspection, stagiaire, consultant) explicitement hors « rôles de lancement ».

---

## 8. Élève et parent (portail)

| Cas | Détail |
|-----|--------|
| Entrer dans le portail | Après login, rôle `student` ou `parent` → `/portal` (pas le menu staff). |
| Voir les notes | `/portal/grades`. |
| Voir les absences | `/portal/attendance`. |
| Voir les paiements | `/portal/payments` (lecture, pas encaissement). |
| Télécharger un bulletin | Liste + PDF. |
| Être invité ou lié | L’admin crée le lien (`/portal/link`, `/portal/invite`). |

Cas déroutant : l’élève/parent est un **utilisateur global** avec une affiliation école, mais le superadmin **ne peut pas** s’impersonner dans ces rôles.

---

## 9. Superadmin plateforme

| Cas | Détail |
|-----|--------|
| Tableau global | Stats toutes écoles. |
| Écoles | Lister, détail, activer à la main, voir les paiements d’abonnement. |
| Relances | Rappel de renouvellement (une école ou lot). |
| Utilisateurs globaux | Recherche / gestion hors d’une seule école. |
| Catalogue d’années | Années scolaires plateforme. |
| Early adopters | Les ~20 premières écoles, promo, actions sur le dossier. |
| Transactions / revenus | Paiements NotchPay de la plateforme. |
| Comptabilité plateforme | Grand livre séparé de celui des écoles. |
| Rapports | Exports / synthèses. |
| Sauvegardes | Backup plateforme. |
| Audit | Journal plateforme. |
| Tickets | Support (création côté API et traitement). |
| Reset de mots de passe | File des demandes « mot de passe oublié », résolution ou rejet. |
| Réglages | Parrainages, paramètres globaux. |
| Django admin | `/admin/` reste un back-office technique séparé de l’UI React. |

---

## 10. Technique et exploitation (peu visibles à l’écran)

| Cas | Détail |
|-----|--------|
| Webhook NotchPay | Le prestataire confirme un paiement d’abonnement sans action utilisateur. |
| Vérifier / relancer un paiement | `verify` et `process` NotchPay. |
| Expirer les paiements en attente | Commande de management. |
| Recalculer les compteurs de parrainage | Commande dédiée. |
| Importer des écoles depuis Excel | Commande superadmin. |
| Générer les frais récurrents | Commande planifiée (cron). |
| Santé de l’API | `GET /api/health/`. |
| Suivre une tâche Celery | `GET /api/health/tasks/<id>/`. |
| Logos publics seulement | `/media/logos/…` ; les photos d’élèves passent par l’API authentifiée. |
| Soft-delete | Un compte peut être marqué supprimé sans être effacé (distinct d’une suspension). |
| Bonus de bienvenue | 2 mois offerts consommés à la première souscription (`is_first_payment` / flag école). |
| Thème / charte | Couleurs d’école encore en base ; l’UI actuelle retire les overrides au chargement. |

---

## 11. Matrice rapide rôle × grand domaine

| Domaine | Admin | Comptable | Enseignant | Surveillant | Lecture | Élève / parent | Superadmin |
|---------|:-----:|:---------:|:----------:|:-----------:|:-------:|:--------------:|:----------:|
| Élèves (lire) | oui | oui | oui | oui | oui | portail | via école / impersonation staff |
| Élèves (écrire) | oui | — | — | — | — | — | idem admin si impersoné |
| Notes / bulletins | oui | — | oui | — | lecture dashboard | lecture portail | — |
| Présences | oui | — | oui | oui | — | lecture portail | — |
| Examens / EDT | oui | — | oui | — | — | — | — |
| Frais / reçus | oui | oui | — | — | — | lecture portail | paiements **plateforme** |
| Stock | oui | oui | — | — | — | — | — |
| RH / paie | oui | oui | — | — | — | — | — |
| Paramètres école | oui | — | — | — | — | — | écoles + abonnements |
| Inscription / NotchPay | public | — | — | — | — | — | suivi + activation manuelle |

« — » = pas d’écran prévu pour ce rôle. L’admin plateforme qui s’impersonne en admin/comptable/enseignant/surveillant hérite de ce rôle, pas du portail.
