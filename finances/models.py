"""
EduCore – Modèles Finances
Traçabilité infalsifiable : chaîne de hash + signature RSA
"""
import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q, Sum

from core.models import TenantModel
from core.managers import TenantManager, TenantQuerySet


class FeeType(TenantModel):
    """
    Types de frais : inscription, pension (éventuellement découpée en tranches), autres.

    Pension :
      - parent category=pension, amount = total annuel
      - enfants (installments) avec parent=pension, amount = sous-montant
      - paiement uniquement sur les feuilles payables (tranches, ou pension sans tranche)
    """

    CATEGORY_STANDARD = 'standard'
    CATEGORY_PENSION = 'pension'
    CATEGORY_INSCRIPTION = 'inscription'
    CATEGORY_CHOICES = [
        (CATEGORY_STANDARD, 'Autre'),
        (CATEGORY_PENSION, 'Pension / Scolarité'),
        (CATEGORY_INSCRIPTION, 'Inscription'),
    ]

    name = models.CharField(max_length=100, verbose_name="Libellé")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant FCFA")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_recurring = models.BooleanField(default=False, help_text="Frais récurrent (mensuel)")
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_STANDARD,
        verbose_name="Catégorie",
    )
    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='installments',
        verbose_name="Pension parente",
        help_text="Renseigné uniquement pour une tranche de pension",
    )
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="Ordre")
    # Échéance de paiement (tranches) — mois/année ; null = pas d'échéance fixe
    due_month = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        verbose_name="Mois d'échéance",
        help_text="1–12 ; pour les tranches de pension",
    )
    due_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
        verbose_name="Année d'échéance",
    )

    class Meta:
        verbose_name = "Type de frais"
        verbose_name_plural = "Types de frais"
        ordering = ['sort_order', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'name'],
                condition=Q(parent__isnull=True),
                name='uniq_feetype_root_name_per_school',
            ),
            models.UniqueConstraint(
                fields=['school', 'parent', 'name'],
                condition=Q(parent__isnull=False),
                name='uniq_feetype_installment_name_per_parent',
            ),
        ]

    def __str__(self):
        return f"{self.display_name} — {self.amount} FCFA"

    @property
    def is_installment(self) -> bool:
        return self.parent_id is not None

    @property
    def display_name(self) -> str:
        if self.parent_id:
            parent_name = getattr(self.parent, 'name', None) or ''
            if parent_name:
                return f"{parent_name} — {self.name}"
        return self.name

    def has_active_installments(self) -> bool:
        if self.parent_id:
            return False
        return self.installments.filter(is_active=True).exists()

    def is_payable(self) -> bool:
        """Seules les feuilles (tranches ou frais sans enfants) sont encaissables."""
        if not self.is_active:
            return False
        if self.is_installment:
            return True
        return not self.has_active_installments()

    def clean(self):
        super().clean()
        if self.parent_id:
            if self.category != self.CATEGORY_STANDARD:
                # Les tranches héritent conceptuellement de la pension ; category reste standard
                # pour éviter une double pension. On force standard.
                self.category = self.CATEGORY_STANDARD
            parent = self.parent
            if parent is None:
                raise ValidationError({'parent': "Pension parente introuvable."})
            if parent.school_id != self.school_id:
                raise ValidationError({'parent': "La tranche doit appartenir à la même école."})
            if parent.category != self.CATEGORY_PENSION:
                raise ValidationError({'parent': "Une tranche ne peut être liée qu'à une pension."})
            if parent.parent_id:
                raise ValidationError({'parent': "Impossible d'imbriquer des tranches."})
        elif self.category == self.CATEGORY_PENSION and self.parent_id:
            raise ValidationError({'parent': "Une pension ne peut pas être une tranche."})

    def installments_total(self) -> Decimal:
        total = (
            self.installments.filter(is_active=True)
            .aggregate(s=Sum('amount'))['s']
        )
        return Decimal(str(total or 0))

    def validate_installments_sum(self):
        """Lève ValidationError si la somme des tranches actives ≠ montant pension."""
        if self.category != self.CATEGORY_PENSION or self.parent_id:
            return
        if not self.has_active_installments():
            return
        total = self.installments_total()
        expected = Decimal(str(self.amount or 0))
        if total != expected:
            raise ValidationError(
                f"La somme des tranches ({total} FCFA) doit être égale "
                f"au montant de la pension ({expected} FCFA)."
            )


class FeeTypeNiveauAmount(TenantModel):
    """
    Montant d'un type de frais (typiquement une pension) pour un niveau donné.
    Utilisé pour les classes type ABC / groupes (Form 1 A/B/C, 6ème M1…, Form 4 groupes).
    Résolution : voir finances.services.pension.resolve_root_fee_amount.
    """

    fee_type = models.ForeignKey(
        FeeType,
        on_delete=models.CASCADE,
        related_name='niveau_amounts',
        verbose_name="Type de frais",
    )
    niveau = models.ForeignKey(
        'students.Niveau',
        on_delete=models.CASCADE,
        related_name='fee_amounts',
        verbose_name="Niveau",
    )
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Montant FCFA",
    )

    objects = TenantManager()

    class Meta:
        verbose_name = "Montant de frais par niveau"
        verbose_name_plural = "Montants de frais par niveau"
        ordering = ['niveau__ordre', 'niveau__nom']
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'fee_type', 'niveau'],
                name='uniq_feetype_niveau_amount',
            ),
        ]

    def __str__(self):
        return f"{self.fee_type_id} / {self.niveau_id} — {self.amount}"

    def clean(self):
        super().clean()
        if self.fee_type_id and self.fee_type.parent_id:
            raise ValidationError({
                'fee_type': "Les montants par niveau s'appliquent à la pension (racine), pas aux tranches.",
            })
        if self.fee_type_id and self.school_id and self.fee_type.school_id != self.school_id:
            raise ValidationError({'fee_type': "Type de frais d'une autre école."})
        if self.niveau_id and self.school_id and self.niveau.school_id != self.school_id:
            raise ValidationError({'niveau': "Niveau d'une autre école."})
        if self.amount is not None and self.amount < 0:
            raise ValidationError({'amount': "Le montant ne peut pas être négatif."})


class FeeTypeClassAmount(TenantModel):
    """
    Montant d'un type de frais pour une classe donnée.
    Résolu uniquement pour les classes « stream » Arts/Science
    (Form 4 stream, Form 5, Lower/Upper Sixth). Sinon → montant niveau / défaut.
    """

    fee_type = models.ForeignKey(
        FeeType,
        on_delete=models.CASCADE,
        related_name='class_amounts',
        verbose_name="Type de frais",
    )
    classe = models.ForeignKey(
        'students.Classe',
        on_delete=models.CASCADE,
        related_name='fee_amounts',
        verbose_name="Classe",
    )
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Montant FCFA",
    )

    objects = TenantManager()

    class Meta:
        verbose_name = "Montant de frais par classe"
        verbose_name_plural = "Montants de frais par classe"
        ordering = ['classe__niveau__ordre', 'classe__nom']
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'fee_type', 'classe'],
                name='uniq_feetype_class_amount',
            ),
        ]

    def __str__(self):
        return f"{self.fee_type_id} / {self.classe_id} — {self.amount}"

    def clean(self):
        super().clean()
        if self.fee_type_id and self.fee_type.parent_id:
            raise ValidationError({
                'fee_type': "Les montants par classe s'appliquent à la pension (racine), pas aux tranches.",
            })
        if self.fee_type_id and self.school_id and self.fee_type.school_id != self.school_id:
            raise ValidationError({'fee_type': "Type de frais d'une autre école."})
        if self.classe_id and self.school_id and self.classe.school_id != self.school_id:
            raise ValidationError({'classe': "Classe d'une autre école."})
        if self.amount is not None and self.amount < 0:
            raise ValidationError({'amount': "Le montant ne peut pas être négatif."})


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
