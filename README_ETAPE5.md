# Gescole — Étape 5 : Traçabilité financière complète (SHA-256 + RSA-2048)

## Ce que contient cette étape

```
finances/
├── services/
│   └── transaction_service.py   → Service RSA complet (signature + vérification)
├── receipt.py                    → Génération de reçus PDF (A5 + QR code)
├── views_receipt.py              → Endpoints de téléchargement PDF
├── urls.py                       → + route /transactions/{id}/recu/
├── urls_public.py                → + route /verify/{uuid}/pdf/
├── management/commands/
│   └── generate_rsa_keys.py      → Commande pour générer les clés RSA
└── tests/
    ├── test_traceability.py      → 9 tests (signature, chaîne, falsification, annulation)
    └── test_receipt.py           → 2 tests (génération PDF)
```

## Installation

### 1. Copier les fichiers dans EduPro/ (mêmes emplacements relatifs)

### 2. Générer les clés RSA pour le développement local

⚠️ Le chemin par défaut `/etc/gescole/` nécessite des droits root.
Pour le développement local, utilisez un dossier dans votre home :

Dans `EduPro/.env`, ajoutez/modifiez :
```
GESCOLE_PRIVATE_KEY_PATH=/home/codecraft/.gescole_keys/private_key.pem
GESCOLE_PUBLIC_KEY_PATH=/home/codecraft/.gescole_keys/public_key.pem
```

Puis générez les clés :
```bash
mkdir -p ~/.gescole_keys
python3 manage.py generate_rsa_keys
```

Vous devriez voir :
```
✓ Clés RSA générées avec succès !
  Privée  : /home/codecraft/.gescole_keys/private_key.pem (permissions 400)
  Publique: /home/codecraft/.gescole_keys/public_key.pem (permissions 444)
```

### 3. Lancer les tests (valide tout le mécanisme de traçabilité)

```bash
python3 manage.py test finances -v 2
```

Résultat attendu : **11 tests, OK**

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
- En production, utiliser `/etc/gescole/` avec permissions strictes (400/444)
- Faire une sauvegarde sécurisée de la clé privée — sa perte rend impossible
  la vérification rétroactive des anciens reçus (mais pas la création de nouveaux)
- Si la clé privée est absente, le système bascule en mode dégradé
  (`NO_KEY:` préfixe la signature) — utile en dev mais à éviter en prod
