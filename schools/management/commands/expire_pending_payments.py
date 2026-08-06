"""
Marque expirées les inscriptions NotchPay et paiements d'abonnement en attente
dépassés (TTL 24 h — voir schools.payments.PENDING_TTL_HOURS).

À planifier en cron (ex. toutes les heures) :

    0 * * * * cd /path/to/EduCore && venv/bin/python manage.py expire_pending_payments
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from schools.models import PendingRegistration, SubscriptionPayment
from schools.payments import PENDING_TTL_HOURS


class Command(BaseCommand):
    help = (
        "Expire les PendingRegistration et SubscriptionPayment NotchPay "
        "encore en attente après leur date d'expiration / TTL."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Liste les enregistrements concernés sans les modifier.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        now = timezone.now()
        renewal_cutoff = now - timedelta(hours=PENDING_TTL_HOURS)

        pending_regs = PendingRegistration.objects.filter(
            status='pending',
            expires_at__lte=now,
        ).order_by('expires_at')

        payment_filter = Q(
            purpose='renewal',
            created_at__lte=renewal_cutoff,
        ) | Q(
            purpose='signup',
            pending_registration__expires_at__lte=now,
        ) | Q(
            purpose='signup',
            pending_registration__status='expired',
        ) | Q(
            purpose='signup',
            pending_registration__isnull=True,
            created_at__lte=renewal_cutoff,
        )
        pending_payments = SubscriptionPayment.objects.filter(
            status='pending',
        ).filter(payment_filter).select_related(
            'pending_registration', 'school',
        ).order_by('created_at')

        reg_count = pending_regs.count()
        pay_count = pending_payments.count()

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"[dry-run] {reg_count} inscription(s) et {pay_count} paiement(s) "
                    f"seraient marqués expirés (TTL={PENDING_TTL_HOURS}h)."
                )
            )
            for reg in pending_regs[:50]:
                self.stdout.write(
                    f"  · inscription #{reg.id} {reg.school_name} "
                    f"(expire {reg.expires_at:%Y-%m-%d %H:%M})"
                )
            if reg_count > 50:
                self.stdout.write(f"  … +{reg_count - 50} inscription(s)")
            for pay in pending_payments[:50]:
                label = pay.reference
                if pay.school_id:
                    label = f"{label} — {pay.school.name}"
                elif pay.pending_registration_id:
                    label = f"{label} — {pay.pending_registration.school_name}"
                self.stdout.write(f"  · paiement {label}")
            if pay_count > 50:
                self.stdout.write(f"  … +{pay_count - 50} paiement(s)")
            return

        expired_regs = 0
        expired_payments = 0

        with transaction.atomic():
            expired_regs = pending_regs.update(status='expired', updated_at=now)

            # Re-sync signup payments whose registration vient d'être expirée.
            pending_payments = SubscriptionPayment.objects.filter(
                status='pending',
            ).filter(payment_filter).select_related(
                'pending_registration', 'school',
            ).order_by('created_at')

            for payment in pending_payments:
                payment.status = 'expired'
                payment.save(update_fields=['status', 'updated_at'])
                expired_payments += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Expirés: {expired_regs} inscription(s), "
                f"{expired_payments} paiement(s) (TTL={PENDING_TTL_HOURS}h)."
            )
        )
