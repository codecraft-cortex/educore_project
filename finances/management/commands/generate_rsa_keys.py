"""
Gescole – Commande de génération des clés RSA
Usage : python manage.py generate_rsa_keys
"""
import os
from django.core.management.base import BaseCommand
from django.conf import settings
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization


class Command(BaseCommand):
    help = "Génère la paire de clés RSA-2048 pour la signature des transactions (traçabilité financière)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help="Écrase les clés existantes si présentes.",
        )

    def handle(self, *args, **options):
        private_path = getattr(settings, 'GESCOLE_PRIVATE_KEY_PATH', '/etc/gescole/private_key.pem')
        public_path  = getattr(settings, 'GESCOLE_PUBLIC_KEY_PATH', '/etc/gescole/public_key.pem')

        if os.path.exists(private_path) and not options['force']:
            self.stdout.write(self.style.WARNING(
                f"Une clé privée existe déjà : {private_path}\n"
                f"Utilisez --force pour l'écraser (⚠️ invalidera toutes les signatures existantes)."
            ))
            return

        # Créer le dossier parent si besoin
        os.makedirs(os.path.dirname(private_path), exist_ok=True)
        os.makedirs(os.path.dirname(public_path), exist_ok=True)

        # Les clés déjà présentes sont en lecture seule (400/444) :
        # les rendre inscriptibles avant réécriture (cas --force).
        for path in (private_path, public_path):
            if os.path.exists(path):
                os.chmod(path, 0o600)

        self.stdout.write("Génération de la paire de clés RSA-2048...")

        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        # Sauvegarder la clé privée
        with open(private_path, 'wb') as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))
        os.chmod(private_path, 0o400)  # Lecture seule, propriétaire uniquement

        # Sauvegarder la clé publique
        with open(public_path, 'wb') as f:
            f.write(private_key.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            ))
        os.chmod(public_path, 0o444)  # Lecture seule pour tous

        self.stdout.write(self.style.SUCCESS(
            f"\n✓ Clés RSA générées avec succès !\n"
            f"  Privée  : {private_path} (permissions 400)\n"
            f"  Publique: {public_path} (permissions 444)\n\n"
            f"⚠️  IMPORTANT :\n"
            f"  - Ne JAMAIS committer ces fichiers dans Git\n"
            f"  - Faire une sauvegarde sécurisée de la clé privée\n"
            f"  - La clé publique peut être partagée pour la vérification externe"
        ))
