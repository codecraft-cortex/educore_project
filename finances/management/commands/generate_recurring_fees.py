"""
Rapport des types de frais récurrents (is_recurring=True).

La génération automatique d'échéances / transactions n'est pas encore
productisée : cette commande inventorie les FeeType concernés et sort 0.

Ne PAS planifier en cron production tant que la génération de charges
n'existe pas (la case UI « récurrent » est masquée côté Settings).
"""

from django.core.management.base import BaseCommand
from django.db.models import Count

from finances.models import FeeType


class Command(BaseCommand):
    help = (
        "Liste les types de frais récurrents actifs par école "
        "(génération de charges non implémentée)."
    )

    def handle(self, *args, **options):
        qs = (
            FeeType.objects.filter(is_recurring=True, is_active=True)
            .select_related('school')
            .order_by('school__name', 'name')
        )
        total = qs.count()
        schools = qs.values('school_id').annotate(n=Count('id')).count()

        self.stdout.write(
            self.style.SUCCESS(
                f"Types de frais récurrents actifs: {total} "
                f"({schools} école(s))."
            )
        )
        for fee in qs[:100]:
            self.stdout.write(
                f"  · {fee.school.name} — {fee.name} "
                f"({fee.amount} FCFA)"
            )
        if total > 100:
            self.stdout.write(f"  … +{total - 100} type(s)")

        self.stdout.write(
            self.style.WARNING(
                "\nNote: la création automatique d'échéances élève n'est pas "
                "encore disponible. Aucune transaction n'a été générée."
            )
        )
