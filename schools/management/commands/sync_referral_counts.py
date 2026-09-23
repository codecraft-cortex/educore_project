"""
Recalcule School.referral_count à partir des lignes Referral valides.
Utile après création manuelle de parrainages (admin / seed).
"""
from django.core.management.base import BaseCommand

from schools.models import School


class Command(BaseCommand):
    help = "Synchronise referral_count de chaque école avec les parrainages valides."

    def handle(self, *args, **options):
        fixed = 0
        for school in School.objects.all().iterator():
            before = school.referral_count
            after = school.sync_referral_count(save=True)
            if before != after:
                fixed += 1
                self.stdout.write(
                    f"  {school.name}: {before} → {after}"
                )
        self.stdout.write(self.style.SUCCESS(
            f"Synchronisation terminée — {fixed} école(s) corrigée(s)."
        ))
