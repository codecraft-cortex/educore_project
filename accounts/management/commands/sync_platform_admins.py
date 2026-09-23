"""
Aligne is_staff / is_superuser pour les comptes role=super_admin.

Usage :
  python manage.py sync_platform_admins
  python manage.py sync_platform_admins --username isaac_fouane
"""
from django.core.management.base import BaseCommand

from accounts.models import CustomUser


class Command(BaseCommand):
    help = (
        'Pour chaque utilisateur role=super_admin : active is_staff + is_superuser '
        '(requis pour Django /admin/).'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            default='',
            help='Limiter à un username (sinon tous les super_admin).',
        )

    def handle(self, *args, **options):
        qs = CustomUser.objects.filter(role='super_admin', is_active=True)
        username = (options.get('username') or '').strip()
        if username:
            qs = qs.filter(username__iexact=username)

        count = 0
        for user in qs:
            changed = []
            if not user.is_staff:
                user.is_staff = True
                changed.append('is_staff')
            if not user.is_superuser:
                user.is_superuser = True
                changed.append('is_superuser')
            if changed:
                user.save(update_fields=['is_staff', 'is_superuser'])
                self.stdout.write(self.style.SUCCESS(
                    f'✓ {user.username} : activé {", ".join(changed)}'
                ))
                count += 1
            else:
                self.stdout.write(f'= {user.username} : déjà OK (staff+superuser)')

        if count == 0 and username and not qs.exists():
            self.stderr.write(self.style.ERROR(
                f'Aucun utilisateur super_admin actif nommé « {username} ».'
            ))
            return

        self.stdout.write(self.style.NOTICE(
            f'{count} compte(s) mis à jour. '
            'Connexion Django /admin/ : username + mot de passe, avec role=super_admin.'
        ))
