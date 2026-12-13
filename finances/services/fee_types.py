"""
Types de frais par défaut — nécessaires pour enregistrer un paiement.
"""
from decimal import Decimal

from finances.models import FeeType

# (name, amount, recurring, description, category)
# Pension : AUCUN montant par défaut — la pension est définie par niveau,
# par série ou par classe (streams Arts/Science) dans la grille de l'école.
DEFAULT_FEE_TYPES = (
    ('Pension', Decimal('0'), False, 'Pension / scolarité — montants définis par niveau, série ou classe', FeeType.CATEGORY_PENSION),
    ('Inscription', Decimal('15000'), False, "Frais d'inscription", FeeType.CATEGORY_INSCRIPTION),
    ('Tenue scolaire', Decimal('10000'), False, 'Uniforme / tenue', FeeType.CATEGORY_STANDARD),
    ('Matériel', Decimal('5000'), False, 'Fournitures et matériel', FeeType.CATEGORY_STANDARD),
    ('Examen', Decimal('5000'), False, "Frais d'examen", FeeType.CATEGORY_STANDARD),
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
    for name, amount, recurring, description, category in DEFAULT_FEE_TYPES:
        _, was_created = FeeType.objects.get_or_create(
            school=school,
            name=name,
            parent=None,
            defaults={
                'amount': amount,
                'is_recurring': recurring,
                'description': description,
                'is_active': True,
                'category': category,
            },
        )
        if was_created:
            created += 1
    return created
