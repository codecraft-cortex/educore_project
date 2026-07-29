from django.utils import timezone


def generate_receipt_number(school):
    """
    Format : REC-{ID_ECOLE}-{ANNEE}{MOIS}-{SEQUENCE}
    Exemple : REC-1-202601-00001
    """
    from finances.models import Transaction
    now    = timezone.now()
    prefix = f"REC-{school.id}-{now.strftime('%Y%m')}"
    count  = Transaction.objects.filter(
        school=school,
        receipt_number__startswith=prefix
    ).count()
    return f"{prefix}-{str(count + 1).zfill(5)}"
