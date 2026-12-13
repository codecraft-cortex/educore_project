"""
Journal d'audit de la grille de frais : qui a modifié quoi (avant / après).
Toutes les écritures passent par record_fee_audit — tolerante aux erreurs
(le journal ne doit jamais bloquer une opération métier).
"""
from django.core.exceptions import ObjectDoesNotExist

from finances.models import FeeAuditLog


def _amount_str(value) -> str:
    if value is None:
        return ''
    return str(value)


def record_fee_audit(school, user=None, fee_type=None, action: str = '',
                     target: str = '', target_id=None,
                     old_value=None, new_value=None):
    """
    Écrit une ligne d'audit inconditionnellement (jamais toutefois une
    erreur du journal ne fait échouer l'opération appelante).
    user : CustomUser | None (tâches planifiées / seeds)
    """
    try:
        FeeAuditLog.objects.create(
            school=school,
            fee_type=fee_type,
            fee_name=(getattr(fee_type, 'name', None) or '—')[:120],
            action=action,
            target=(target or '')[:120],
            target_id=target_id,
            old_value=_amount_str(old_value)[:50],
            new_value=_amount_str(new_value)[:50],
            changed_by=user if user is not None and getattr(user, 'pk', None) else None,
        )
    except ObjectDoesNotExist:
        pass
    except Exception:
        # L'audit ne doit jamais casser l'opération métier
        import logging
        logging.getLogger('educore').exception('[AuditGrilleFrais] enregistrement échoué')
