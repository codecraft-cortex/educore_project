"""
Service de mouvements de stock — atomicité, pas de stock négatif, reverse sur edit/delete.
"""
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import ArticleStock


def mouvement_delta(type_mvt: str, quantite: int) -> int:
    """Delta appliqué au stock : entrée/retour +, sortie −."""
    if type_mvt in ('entree', 'retour'):
        return quantite
    if type_mvt == 'sortie':
        return -quantite
    raise ValidationError(f"Type de mouvement inconnu : {type_mvt}")


def _ensure_non_negative(article: ArticleStock, quantity: int) -> None:
    if quantity < 0:
        raise ValidationError(
            f"Stock insuffisant pour « {article.nom} » "
            f"(disponible {article.quantite_actuelle})."
        )


@transaction.atomic
def apply_mouvement_create(mouvement) -> object:
    """Persiste un nouveau mouvement et ajuste le stock sous verrou."""
    if mouvement.quantite <= 0:
        raise ValidationError("La quantité doit être strictement positive.")

    article = ArticleStock.objects.select_for_update().get(pk=mouvement.article_id)
    delta = mouvement_delta(mouvement.type_mvt, mouvement.quantite)
    new_qty = article.quantite_actuelle + delta
    _ensure_non_negative(article, new_qty)
    article.quantite_actuelle = new_qty
    article.save(update_fields=['quantite_actuelle', 'updated_at'])
    mouvement.save()
    return mouvement


@transaction.atomic
def apply_mouvement_update(mouvement, *, previous: dict) -> object:
    """
    Met à jour un mouvement en annulant l'ancien delta puis en appliquant le nouveau.
    previous: {article_id, type_mvt, quantite}
    """
    if mouvement.quantite <= 0:
        raise ValidationError("La quantité doit être strictement positive.")

    article_ids = {previous['article_id'], mouvement.article_id}
    locked = {
        a.pk: a
        for a in ArticleStock.objects.select_for_update().filter(pk__in=article_ids)
    }
    old_article = locked[previous['article_id']]
    new_article = locked[mouvement.article_id]

    after_reverse = old_article.quantite_actuelle - mouvement_delta(
        previous['type_mvt'], previous['quantite']
    )
    new_delta = mouvement_delta(mouvement.type_mvt, mouvement.quantite)

    if old_article.pk == new_article.pk:
        final_qty = after_reverse + new_delta
        _ensure_non_negative(old_article, final_qty)
        old_article.quantite_actuelle = final_qty
        old_article.save(update_fields=['quantite_actuelle', 'updated_at'])
    else:
        _ensure_non_negative(old_article, after_reverse)
        final_qty = new_article.quantite_actuelle + new_delta
        _ensure_non_negative(new_article, final_qty)
        old_article.quantite_actuelle = after_reverse
        new_article.quantite_actuelle = final_qty
        old_article.save(update_fields=['quantite_actuelle', 'updated_at'])
        new_article.save(update_fields=['quantite_actuelle', 'updated_at'])

    mouvement.save()
    return mouvement


@transaction.atomic
def apply_mouvement_delete(mouvement) -> None:
    """Supprime un mouvement en restaurant le stock."""
    article = ArticleStock.objects.select_for_update().get(pk=mouvement.article_id)
    restored = article.quantite_actuelle - mouvement_delta(
        mouvement.type_mvt, mouvement.quantite
    )
    _ensure_non_negative(article, restored)
    article.quantite_actuelle = restored
    article.save(update_fields=['quantite_actuelle', 'updated_at'])
    mouvement.delete()
