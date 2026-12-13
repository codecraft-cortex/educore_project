"""
EduCore – Modèles abstraits de base
"""
from django.db import models
from .managers import TenantManager

# Re-export audit model for migrations discovery
from .audit import AuditLog  # noqa: F401


class TenantModel(models.Model):
    """
    Classe abstraite dont héritent tous les modèles métier.
    Ajoute automatiquement school, created_at, updated_at.
    """
    school = models.ForeignKey(
        'schools.School',
        on_delete=models.CASCADE,
        db_index=True,
        verbose_name="École",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Modifié le")

    objects = TenantManager()

    class Meta:
        abstract = True
        ordering = ['-created_at']
