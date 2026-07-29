"""
Gescole – Génération de clés RSA éphémères pour les tests.

Les tests de traçabilité et de reçus signent des transactions avec RSA-2048.
Ce helper garantit qu'une paire de clés valide existe à l'emplacement attendu,
rendant la suite auto-suffisante (aucune clé pré-installée requise).
"""
import os

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def ensure_test_rsa_keys(keys_dir):
    """Crée une paire de clés RSA-2048 dans ``keys_dir`` si absente."""
    private_path = os.path.join(keys_dir, 'private_key.pem')
    public_path = os.path.join(keys_dir, 'public_key.pem')

    if os.path.exists(private_path) and os.path.exists(public_path):
        return private_path, public_path

    os.makedirs(keys_dir, exist_ok=True)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    with open(private_path, 'wb') as f:
        f.write(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ))

    with open(public_path, 'wb') as f:
        f.write(private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ))

    return private_path, public_path
