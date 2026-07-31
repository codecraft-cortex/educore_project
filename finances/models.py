"""
EduCore – Modèles Finances
Traçabilité infalsifiable : chaîne de hash + signature RSA
"""
import uuid
from django.db import models
from core.models import TenantModel
from core.managers import TenantManager, TenantQuerySet


class FeeType(TenantModel):
    """Types de frais : scolarité, pension, examen, tenue, etc."""
    name        = models.CharField(max_length=100, verbose_name="Libellé")
    amount      = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant FCFA")
    description = models.TextField(blank=True)
    is_active   = models.BooleanField(default=True)
    is_recurring = models.BooleanField(default=False, help_text="Frais récurrent (mensuel)")

    class Meta:
        verbose_name = "Type de frais"
        verbose_name_plural = "Types de frais"
        ordering = ['name']
        unique_together = [('school', 'name')]

    def __str__(self):
        return f"{self.name} — {self.amount} FCFA"


class AppendOnlyTransactionQuerySet(TenantQuerySet):
    """Refuse bulk update/delete — la chaîne financière est append-only."""

    def update(self, **kwargs):
        raise ValueError(
            "Les transactions sont append-only et ne peuvent pas être mises à jour "
            "via QuerySet.update(). Utilisez TransactionService.cancel() pour annuler, "
            "ou Transaction.unrestricted pour les réparations contrôlées."
        )

    def delete(self):
        raise ValueError(
            "Les transactions sont append-only et ne peuvent pas être supprimées."
        )


class AppendOnlyTransactionManager(TenantManager):
    def get_queryset(self):
        return AppendOnlyTransactionQuerySet(self.model, using=self._db)


class UnrestrictedTransactionManager(TenantManager):
    """Bypass append-only — tests d'intégrité / réparation admin uniquement."""
    pass


class Transaction(TenantModel):
    """
    Transaction financière — APPEND ONLY.
    ⚠️  Jamais de UPDATE ou DELETE sur cette table.
    Les annulations se font via une transaction corrective (montant négatif).
    """

    STATUS_CHOICES = [
        ('pending',   'En attente'),    # Saisie hors-ligne, pas encore signée
        ('confirmed', 'Confirmée'),     # Signée par le serveur
        ('cancelled', 'Annulée'),       # Annulée par transaction corrective
    ]

    PAYMENT_METHOD_CHOICES = [
        ('cash',         'Espèces'),
        ('mobile_money', 'Mobile Money (MTN/Orange)'),
        ('bank',         'Virement bancaire'),
        ('check',        'Chèque'),
    ]

    # Identification
    uuid           = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    receipt_number = models.CharField(max_length=50, unique=True, verbose_name="N° Reçu")
    offline_uuid   = models.UUIDField(null=True, blank=True, help_text="UUID généré hors-ligne pour déduplication")

    # Données métier
    student        = models.ForeignKey(
        'students.Student', on_delete=models.PROTECT,
        related_name='transactions', verbose_name="Élève"
    )
    fee_type       = models.ForeignKey(
        FeeType, on_delete=models.PROTECT,
        related_name='transactions', verbose_name="Type de frais"
    )
    amount         = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant FCFA")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash')
    recorded_by    = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.PROTECT,
        related_name='recorded_transactions', verbose_name="Enregistré par"
    )
    academic_year  = models.CharField(max_length=9, default='2025-2026', verbose_name="Année scolaire")
    notes          = models.TextField(blank=True, verbose_name="Notes")
    status         = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # ── Traçabilité (chaîne de hash) ──────────────
    previous_hash  = models.CharField(max_length=64, verbose_name="Hash précédent")
    payload_json   = models.TextField(verbose_name="Payload signé (JSON)")
    hash           = models.CharField(max_length=64, unique=True, verbose_name="Hash SHA-256")
    signature      = models.TextField(verbose_name="Signature RSA")
    signed_at      = models.DateTimeField(null=True, blank=True, verbose_name="Signé le")

    # ── Annulation ────────────────────────────────
    cancelled_by_tx = models.OneToOneField(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='cancels',
        verbose_name="Annulée par"
    )

    objects = AppendOnlyTransactionManager()
    unrestricted = UnrestrictedTransactionManager()

    class Meta:
        verbose_name = "Transaction"
        verbose_name_plural = "Transactions"
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['school', 'created_at']),
            models.Index(fields=['school', 'student']),
            models.Index(fields=['receipt_number']),
            models.Index(fields=['uuid']),
            models.Index(fields=['offline_uuid']),
        ]

    def __str__(self):
        return f"Reçu #{self.receipt_number} — {self.student} — {self.amount} FCFA"

    def delete(self, *args, **kwargs):
        raise ValueError(
            "Les transactions sont append-only et ne peuvent pas être supprimées. "
            "Utilisez TransactionService.cancel()."
        )

    def save(self, *args, **kwargs):
        """Empêche toute modification d'une transaction confirmée."""
        if self.pk:
            original = Transaction.unrestricted.get(pk=self.pk)
            if original.status == 'confirmed':
                allowed = {'status', 'cancelled_by_tx', 'updated_at'}
                changed = {
                    f.name for f in self._meta.fields
                    if getattr(self, f.name) != getattr(original, f.name)
                }
                if changed - allowed:
                    raise ValueError(
                        "Une transaction confirmée ne peut pas être modifiée. "
                        "Créez une transaction corrective."
                    )
        super().save(*args, **kwargs)
