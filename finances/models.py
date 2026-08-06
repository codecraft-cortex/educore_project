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

    def confirmed_payments(self):
        """
        Encaissements nets pour agrégats / soldes / créances.

        Après cancel(), l'original passe en cancelled et le REVERSAL reste
        confirmed avec un montant négatif. Sommer status=confirmed seul
        double-soustrait. On ne compte que les paiements confirmés.
        """
        return self.filter(status='confirmed', tx_type='payment')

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
    """
    Manager append-only.

    TenantManager.get_queryset() renvoie TenantQuerySet ; on le surcharge
    pour exposer AppendOnlyTransactionQuerySet (confirmed_payments, garde-fous).
    """

    def get_queryset(self):
        return AppendOnlyTransactionQuerySet(self.model, using=self._db)

    def confirmed_payments(self):
        return self.get_queryset().confirmed_payments()


class UnrestrictedTransactionManager(TenantManager):
    """Bypass append-only — tests d'intégrité / réparation admin uniquement."""
    pass


class Transaction(TenantModel):
    """
    Transaction financière — APPEND ONLY.
    ⚠️  Jamais de DELETE. Pas de modification des champs métier une fois confirmée.

    Chaîne globale par école (tous élèves confondus) :
      previous_hash_n = hash de la TX précédente de l'école (ou GENESIS)
      hash_n = SHA256(previous_hash + id + student_id + montant + timestamp + recu_numero)
      signature = RSA-PSS(clé privée serveur, hash_n)

    Vérification auditeur : clé publique + rejeu de toute la chaîne.

    Annulation : nouvelle TX tx_type=REVERSAL qui référence l'originale
    via reverses_tx — l'originale n'est jamais supprimée.
    """

    TX_TYPE_PAYMENT = 'payment'
    TX_TYPE_REVERSAL = 'reversal'
    TX_TYPE_CHOICES = [
        (TX_TYPE_PAYMENT,  'Paiement'),
        (TX_TYPE_REVERSAL, 'Reversal (annulation)'),
    ]

    STATUS_CHOICES = [
        ('pending',   'En attente'),    # Saisie hors-ligne, pas encore signée
        ('confirmed', 'Confirmée'),     # Signée par le serveur
        ('cancelled', 'Annulée'),       # Annulée par une TX REVERSAL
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
    tx_type        = models.CharField(
        max_length=20, choices=TX_TYPE_CHOICES, default=TX_TYPE_PAYMENT,
        verbose_name="Type de transaction",
        help_text="payment = encaissement ; reversal = annulation (réf. reverses_tx)",
    )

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

    # ── Traçabilité (chaîne de hash globale / école) ─
    previous_hash  = models.CharField(
        max_length=64, verbose_name="Hash précédent",
        help_text="Hash de la TX précédente de l'école (chaîne globale), ou GENESIS",
    )
    payload_json   = models.TextField(
        verbose_name="Entrée de hash (payload)",
        help_text="Chaîne canonique hachée : previous_hash+id+student_id+montant+timestamp+recu",
    )
    hash           = models.CharField(max_length=64, unique=True, verbose_name="Hash SHA-256")
    signature      = models.TextField(
        verbose_name="Signature RSA",
        help_text="Signature RSA-PSS de hash_n avec la clé privée serveur",
    )
    signed_at      = models.DateTimeField(null=True, blank=True, verbose_name="Signé le")

    # ── Annulation / REVERSAL ─────────────────────
    reverses_tx = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.PROTECT,
        related_name='reversals',
        verbose_name="Annule la transaction",
        help_text="Renseigné uniquement sur une TX de type REVERSAL",
    )
    cancelled_by_tx = models.OneToOneField(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='cancels',
        verbose_name="Annulée par",
        help_text="Sur la TX originale : pointe vers la REVERSAL",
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
                        "Créez une transaction REVERSAL via TransactionService.cancel()."
                    )
        super().save(*args, **kwargs)
