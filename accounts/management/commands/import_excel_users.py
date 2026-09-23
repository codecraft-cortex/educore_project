"""
Commande Django pour importer les utilisateurs depuis le fichier Excel 01_utilisateurs.xlsx
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from openpyxl import load_workbook

CustomUser = get_user_model()


class Command(BaseCommand):
    help = 'Importe les utilisateurs depuis le fichier Excel 01_utilisateurs.xlsx'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            default='excel_templates/01_utilisateurs.xlsx',
            help='Chemin vers le fichier Excel des utilisateurs',
        )

    def handle(self, *args, **options):
        file_path = options['file']
        if not os.path.exists(file_path):
            self.stderr.write(self.style.ERROR(f"Fichier introuvable: {file_path}"))
            return

        wb = load_workbook(file_path)
        ws = wb.active

        # Lire les en-têtes (ligne 4)
        headers = []
        for cell in ws[4]:
            headers.append(cell.value)

        # Lire les données (à partir de la ligne 5)
        created = 0
        updated = 0
        errors = 0

        for row_idx, row in enumerate(ws.iter_rows(min_row=5), start=5):
            try:
                data = dict(zip(headers, [cell.value for cell in row]))
                
                # Ignorer les lignes vides
                if not data.get('username*'):
                    continue

                username = data['username*']
                email = data.get('email', '')
                first_name = data.get('first_name', '')
                last_name = data.get('last_name', '')
                phone = data.get('phone', '')
                role = data.get('role*', 'readonly')
                is_staff = data.get('is_staff', 'False') == 'True'
                is_superuser = data.get('is_superuser', 'False') == 'True'
                is_active = data.get('is_active', 'True') == 'True'
                password = data.get('password', 'ChangeMe123!')

                user, created_user = CustomUser.objects.get_or_create(
                    username=username,
                    defaults={
                        'email': email,
                        'first_name': first_name,
                        'last_name': last_name,
                        'phone': phone,
                        'role': role,
                        'is_staff': is_staff,
                        'is_superuser': is_superuser,
                        'is_active': is_active,
                    }
                )

                if created_user:
                    user.set_password(password)
                    user.save()
                    created += 1
                    self.stdout.write(self.style.SUCCESS(f"✓ Créé: {username}"))
                else:
                    # Mise à jour
                    user.email = email or user.email
                    user.first_name = first_name or user.first_name
                    user.last_name = last_name or user.last_name
                    user.phone = phone or user.phone
                    user.role = role or user.role
                    user.is_staff = is_staff
                    user.is_superuser = is_superuser
                    user.is_active = is_active
                    user.save()
                    updated += 1
                    self.stdout.write(f"↑ Mis à jour: {username}")

            except Exception as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f"Erreur ligne {row_idx}: {e}"))

        self.stdout.write(self.style.SUCCESS(
            f"\nImport terminé: {created} créés, {updated} mis à jour, {errors} erreurs"
        ))
