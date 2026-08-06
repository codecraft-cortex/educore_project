# EduCore — Étape 5 : Traçabilité financière complète (SHA-256 + RSA-2048)

## Formule de la clé de traçabilité

Chaque transaction possède un champ `previous_hash` (chaîne : `GENESIS` pour la première, sinon le `hash` de la précédente).

```
hash_n = SHA256(
    previous_hash_n
  + id_transaction_n
  + student_id
  + montant          # Decimal canonique, 2 décimales (ex. 50000.00)
  + timestamp         # UTC ISO-8601, secondes (ex. 2026-08-04T07:45:00+00:00)
  + recu_numero
)
```

Cette valeur `hash_n` est ensuite **signée avec la clé privée RSA** du système (RSA-2048, PSS + SHA-256). Le résultat hexadécimal est stocké dans `signature`.

**Vérification par un auditeur externe :**
1. Rejouer la chaîne (`previous_hash` → `hash`) dans l’ordre chronologique.
2. Recalculer chaque hash avec la formule ci-dessus à partir des colonnes.
3. Vérifier chaque `signature` avec la **clé publique** RSA.

Endpoints :
- Reçu public (QR) : `GET /api/verify/<uuid>/`
- Chaîne école (admin) : `GET /api/finances/chain/verify/`

## Ce que contient cette étape

```
finances/
├── services/
│   └── transaction_service.py   → Hash concat + signature RSA + vérification
├── receipt.py                    → Génération de reçus PDF (A5 + QR code)
├── views_receipt.py              → Endpoints de téléchargement PDF
├── urls.py                       → + route /transactions/{id}/recu/
├── urls_public.py                → + route /verify/{uuid}/pdf/
├── management/commands/
│   └── generate_rsa_keys.py      → Commande pour générer les clés RSA
└── tests/
    ├── test_traceability.py      → Tests (signature, chaîne, falsification, annulation)
    └── test_receipt.py           → Tests génération PDF
```

## Installation

### 1. Copier les fichiers dans EduPro/ (mêmes emplacements relatifs)

### 2. Générer les clés RSA pour le développement local

⚠️ Le chemin par défaut `/etc/educore/` nécessite des droits root.
Pour le développement local, utilisez un dossier dans votre home :

Dans `EduPro/.env`, ajoutez/modifiez :
```
EDUCORE_PRIVATE_KEY_PATH=/home/codecraft/.educore_keys/private_key.pem
EDUCORE_PUBLIC_KEY_PATH=/home/codecraft/.educore_keys/public_key.pem
```

Puis générez les clés :
```bash
mkdir -p ~/.educore_keys
python3 manage.py generate_rsa_keys
```

Vous devriez voir :
```
✓ Clés RSA générées avec succès !
  Privée  : /home/codecraft/.educore_keys/private_key.pem (permissions 400)
  Publique: /home/codecraft/.educore_keys/public_key.pem (permissions 444)
```

### 3. Lancer les tests (valide tout le mécanisme de traçabilité)

```bash
python3 manage.py test finances -v 2
```

### 4. Tester manuellement avec Postman

```
# Créer une transaction (signée RSA automatiquement)
POST /api/finances/transactions/
{
  "student_id": 1,
  "fee_type_id": 1,
  "amount": 50000,
  "payment_method": "cash"
}

# Télécharger le reçu PDF
GET /api/finances/transactions/{id}/recu/

# Vérifier un reçu publiquement (scan QR code)
GET /api/verify/{uuid}/

# Vérifier toute la chaîne de l'école (admin)
GET /api/finances/chain/verify/
```

## ⚠️ Important — production

- Ne JAMAIS committer le dossier de clés dans Git (déjà dans `.gitignore`)
- En production, utiliser `/etc/educore/` avec permissions strictes (400/444)
- Faire une sauvegarde sécurisée de la clé privée — sa perte rend impossible
  la vérification rétroactive des anciens reçus (mais pas la création de nouveaux)
- Si la clé privée est absente, le système bascule en mode dégradé
  (`NO_KEY:` préfixe la signature) — utile en dev mais à éviter en prod
- Les reçus créés avec l’ancien hash JSON ne sont plus supportés ;
  seules les transactions au format concat (formule ci-dessus) sont valides.
- Clé publique pour audit hors-ligne : `GET /api/verify/public-key/`
- Module Vérification (UI) : `/verify` — saisie n° reçu ou UUID / scan QR
- Lookup API : `GET /api/verify/lookup/?q=<n°|uuid|url>`
