"""
Passe en « expiré » les contrats RH actifs dont la date de fin est dépassée.

À planifier en cron quotidien (ex. 01:00) :

    0 1 * * * cd /path/to/EduCore && venv/bin/python manage.py expire_contracts
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from hr.models import Contrat


class Command(BaseCommand):
    help = "Marque expirés les contrats actifs dont date_fin < aujourd'hui."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Liste les contrats concernés sans les modifier.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        today = timezone.now().date()

        qs = Contrat.objects.filter(
            statut='actif',
            date_fin__isnull=False,
            date_fin__lt=today,
        ).select_related('personnel', 'school').order_by('date_fin')

        count = qs.count()

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"[dry-run] {count} contrat(s) seraient marqués expirés "
                    f"(date_fin < {today:%Y-%m-%d})."
                )
            )
            for contrat in qs[:50]:
                self.stdout.write(
                    f"  · #{contrat.id} {contrat.personnel.nom_complet} "
                    f"({contrat.get_type_contrat_display()}, fin {contrat.date_fin}) "
                    f"— {contrat.school.name}"
                )
            if count > 50:
                self.stdout.write(f"  … +{count - 50} contrat(s)")
            return

        with transaction.atomic():
            updated = qs.update(statut='expire', updated_at=timezone.now())

        self.stdout.write(
            self.style.SUCCESS(
                f"Contrats expirés: {updated} (date_fin < {today:%Y-%m-%d})."
            )
        )
