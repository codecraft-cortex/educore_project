# Guide de contribution — EduCore

Merci de contribuer à **EduCore** ! Voici les règles simples pour garder le dépôt propre, sûr et facile à relire.

## 1. Workflow Git & Branches
- Les développements se font sur des branches dédiées (ex. `verizon` ou `feat/<nom>`) puis sont intégrés via **Pull Request** vers `main`.
- Privilégiez des **commits ciblés** regroupant une fonctionnalité et ses tests automatisés.
- Format de commit recommandé : `feat(scope): ...`, `fix(scope): ...`, `refactor(scope): ...`, `test(scope): ...`, `chore(scope): ...`.

## 2. Règles de sécurité obligatoires
- **Ne jamais commiter** de fichier `.env`, de clé RSA (`.edupro_keys/`, `*.pem`), ni de mot de passe codé en dur (même dans les scripts de démo : utiliser `os.environ`).
- Toute nouvelle vue métier doit hériter des permissions multi-tenant (`core/permissions.py`) et filtrer strictement sur `request.school`.
- Les opérations financières et de renouvellement doivent rester **idempotentes**.

## 3. Support bilingue (FR / EN)
- Toute chaîne visible par l'utilisateur doit être ajoutée simultanément dans `frontend/src/i18n/locales/fr.json` et `frontend/src/i18n/locales/en.json`.

## 4. Vérifications avant d'ouvrir une PR
```bash
# Backend
ruff check --select F,E9 .
python manage.py test --verbosity=1

# Frontend
cd frontend
npm run lint
npm run test
npm run build
```
