from django.utils import timezone


def generate_receipt_number(school):
    """
    Format : REC-{ID_ECOLE}-{ANNEE}{MOIS}-{SEQUENCE}
    Exemple : REC-1-202601-00001

    Doit être appelé sous verrou (SELECT FOR UPDATE sur School / dernière TX)
    pour éviter les collisions de séquence sous concurrence.
    """
    from finances.models import Transaction

    now = timezone.now()
    prefix = f"REC-{school.id}-{now.strftime('%Y%m')}"
    last = (
        Transaction.objects
        .filter(school=school, receipt_number__startswith=prefix)
        .order_by('-receipt_number')
        .values_list('receipt_number', flat=True)
        .first()
    )
    if last:
        try:
            seq = int(last.rsplit('-', 1)[-1]) + 1
        except ValueError:
            seq = 1
    else:
        seq = 1
    return f"{prefix}-{str(seq).zfill(5)}"
