"""
Commande Django pour importer les affiliations depuis le fichier Excel 03_affiliations.xlsx
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from openpyxl import load_workbook
from accounts.models import UserSchool
from schools.models import School

CustomUser = get_user_model()


class Command(BaseCommand):
    help = 'Importe les affiliations utilisateur-école depuis le fichier Excel 03_affiliations.xlsx'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            default='excel_templates/03_affiliations.xlsx',
            help='Chemin vers le fichier Excel des affiliations',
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
                school_subdomain = data['school_subdomain*']
                role = data['role*']
                is_active = data.get('is_active', 'True') == 'True'

                user = CustomUser.objects.filter(username=username).first()
                if not user:
                    self.stderr.write(self.style.WARNING(f"Utilisateur introuvable: {username}"))
                    errors += 1
                    continue

                school = School.objects.filter(subdomain=school_subdomain).first()
                if not school:
                    self.stderr.write(self.style.WARNING(f"École introuvable: {school_subdomain}"))
                    errors += 1
                    continue

                membership, created_m = UserSchool.objects.get_or_create(
                    user=user,
                    school=school,
                    role=role,
                    defaults={'is_active': is_active}
                )

                if created_m:
                    created += 1
                    self.stdout.write(self.style.SUCCESS(
                        f"✓ Créé: {username} @ {school.name} ({role})"
                    ))
                else:
                    if not membership.is_active:
                        membership.is_active = True
                        membership.save()
                        updated += 1
                        self.stdout.write(f"↑ Réactivé: {username} @ {school.name}")
                    else:
                        self.stdout.write(f"= Existe déjà: {username} @ {school.name}")

            except Exception as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f"Erreur ligne {row_idx}: {e}"))

        self.stdout.write(self.style.SUCCESS(
            f"\nImport terminé: {created} créés, {updated} mis à jour, {errors} erreurs"
        ))
