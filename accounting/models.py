"""
EduCore – Saisies manuelles de comptabilité (école ou plateforme).
Les agrégats auto (frais, paie, abonnements) sont calculés à la lecture.
"""
from django.conf import settings
from django.db import models


class LedgerEntry(models.Model):
    KIND_INCOME = 'income'
    KIND_EXPENSE = 'expense'
    KIND_CHOICES = [
        (KIND_INCOME, 'Entrée'),
        (KIND_EXPENSE, 'Sortie'),
    ]

    SCOPE_SCHOOL = 'school'
    SCOPE_PLATFORM = 'platform'
    SCOPE_CHOICES = [
        (SCOPE_SCHOOL, 'École'),
        (SCOPE_PLATFORM, 'Plateforme'),
    ]

    school = models.ForeignKey(
        'schools.School',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='ledger_entries',
        verbose_name='École',
    )
    scope = models.CharField(max_length=20, choices=SCOPE_CHOICES, default=SCOPE_SCHOOL)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    label = models.CharField(max_length=255)
    category = models.CharField(max_length=80, blank=True, default='')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    entry_date = models.DateField()
    notes = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ledger_entries_created',
    )
    # Lien vers une source métier (ex. transaction) — exclus des agrégats « manuels »
    source_type = models.CharField(max_length=40, blank=True, default='', db_index=True)
    source_id = models.CharField(max_length=64, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Écriture comptable'
        verbose_name_plural = 'Écritures comptables'
        ordering = ['-entry_date', '-id']
        indexes = [
            models.Index(fields=['school', 'entry_date']),
            models.Index(fields=['scope', 'entry_date']),
        ]

    def __str__(self):
        return f'{self.get_kind_display()} — {self.label} ({self.amount})'
