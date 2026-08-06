"""
Types de frais par défaut — nécessaires pour enregistrer un paiement.
"""
from decimal import Decimal

from finances.models import FeeType

DEFAULT_FEE_TYPES = (
    ('Scolarité', Decimal('50000'), True, 'Frais de scolarité'),
    ('Inscription', Decimal('15000'), False, "Frais d'inscription"),
    ('Tenue scolaire', Decimal('10000'), False, 'Uniforme / tenue'),
    ('Matériel', Decimal('5000'), False, 'Fournitures et matériel'),
    ('Examen', Decimal('5000'), False, "Frais d'examen"),
)


def ensure_default_fee_types(school):
    """
    Garantit des types de frais de base pour l'école.
    Idempotent — ne crée que les libellés manquants.
    Retourne le nombre de types créés.
    """
    if school is None:
        return 0
    created = 0
    for name, amount, recurring, description in DEFAULT_FEE_TYPES:
        _, was_created = FeeType.objects.get_or_create(
            school=school,
            name=name,
            defaults={
                'amount': amount,
                'is_recurring': recurring,
                'description': description,
                'is_active': True,
            },
        )
        if was_created:
            created += 1
    return created
