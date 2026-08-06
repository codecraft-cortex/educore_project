"""
Envoie les rappels de renouvellement aux écoles dont l'abonnement
expire dans 7 jours (ou moins). À planifier en cron quotidien :

    0 8 * * * cd /path/to/EduCore && venv/bin/python manage.py send_renewal_reminders
"""
from django.core.management.base import BaseCommand

from superadmin.services import send_due_renewal_reminders


class Command(BaseCommand):
    help = "Envoie les rappels auto de renouvellement (≤ 7 jours)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Fenêtre en jours avant expiration (défaut: 7).',
        )

    def handle(self, *args, **options):
        result = send_due_renewal_reminders(within_days=options['days'])
        self.stdout.write(
            self.style.SUCCESS(
                f"Rappels envoyés: {result['count_sent']} "
                f"(ignorés: {len(result['skipped'])})"
            )
        )
        for item in result['sent']:
            self.stdout.write(f"  ✓ {item['name']} → {item.get('emailed_to')}")
        for item in result['skipped']:
            self.stdout.write(f"  · {item['name']}: {item.get('message')}")
