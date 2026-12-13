"""
Generate monthly FeeObligation rows for recurring fee types.

Idempotent on (school, student, fee_type, year, month).
Does NOT create confirmed payments.
"""
import calendar
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from finances.models import FeeObligation, FeeType
from finances.services.pension import resolve_fee_amount
from students.models import Student


class Command(BaseCommand):
    help = (
        "Crée les obligations mensuelles (FeeObligation) pour les frais "
        "récurrents actifs — idempotent, sans paiement confirmé."
    )

    def add_arguments(self, parser):
        parser.add_argument('--year', type=int, default=None)
        parser.add_argument('--month', type=int, default=None)
        parser.add_argument('--school-id', type=int, default=None)
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Affiche le volume sans écrire.',
        )

    def handle(self, *args, **options):
        today = timezone.localdate()
        year = options['year'] or today.year
        month = options['month'] or today.month
        if month < 1 or month > 12:
            self.stderr.write('month invalide (1–12)')
            return
        calendar.monthrange(year, month)  # validate

        fees_qs = FeeType.objects.filter(is_recurring=True, is_active=True)
        if options['school_id']:
            fees_qs = fees_qs.filter(school_id=options['school_id'])
        fees = list(fees_qs.select_related('school'))
        if not fees:
            self.stdout.write(self.style.WARNING('Aucun frais récurrent actif.'))
            return

        created = 0
        skipped = 0
        dry = options['dry_run']

        by_school = {}
        for fee in fees:
            by_school.setdefault(fee.school_id, []).append(fee)

        for school_id, school_fees in by_school.items():
            students = list(
                Student.objects.filter(
                    school_id=school_id, status='active', is_active=True,
                ).select_related('classe')
            )
            school_name = school_fees[0].school.name
            self.stdout.write(
                f"{school_name}: {len(students)} élève(s) × "
                f"{len(school_fees)} frais"
            )
            for student in students:
                for fee in school_fees:
                    amount = Decimal(str(resolve_fee_amount(fee, student=student)))
                    exists = FeeObligation.objects.filter(
                        school_id=school_id,
                        student_id=student.id,
                        fee_type_id=fee.id,
                        year=year,
                        month=month,
                    ).exists()
                    if exists:
                        skipped += 1
                        continue
                    if dry:
                        created += 1
                        continue
                    with transaction.atomic():
                        _, was_created = FeeObligation.objects.get_or_create(
                            school_id=school_id,
                            student_id=student.id,
                            fee_type_id=fee.id,
                            year=year,
                            month=month,
                            defaults={
                                'amount': amount,
                                'status': FeeObligation.STATUS_PENDING,
                            },
                        )
                    if was_created:
                        created += 1
                    else:
                        skipped += 1

        verb = 'seraient créées' if dry else 'créées'
        self.stdout.write(
            self.style.SUCCESS(
                f"Obligations {verb}: {created} | déjà présentes: {skipped} "
                f"| période {year}-{month:02d}"
            )
        )
