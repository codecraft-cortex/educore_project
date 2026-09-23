"""
Commande Django pour importer les écoles depuis le fichier Excel 02_ecoles.xlsx
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')
django.setup()

from django.core.management.base import BaseCommand
from openpyxl import load_workbook
from schools.models import School, Subscription
from django.utils import timezone
from datetime import timedelta


class Command(BaseCommand):
    help = 'Importe les écoles depuis le fichier Excel 02_ecoles.xlsx'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            default='excel_templates/02_ecoles.xlsx',
            help='Chemin vers le fichier Excel des écoles',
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
                if not data.get('name*'):
                    continue

                name = data['name*']
                subdomain = data['subdomain*']
                is_active = data.get('is_active', 'True') == 'True'
                address = data.get('address', '')
                city = data.get('city', '')
                country = data.get('country', '')
                phone = data.get('phone', '')
                email = data.get('email', '')
                education_system = data.get('education_system', '')
                current_year = data.get('current_year', '2025-2026')
                mode_paie = data.get('mode_paie', 'fixe')
                mode_bulletin = data.get('mode_bulletin', 'trimestriel')
                seuil_admission = data.get('seuil_admission', '10.00')

                school, created_school = School.objects.get_or_create(
                    subdomain=subdomain,
                    defaults={
                        'name': name,
                        'is_active': is_active,
                        'address': address,
                        'city': city,
                        'country': country,
                        'phone': phone,
                        'email': email,
                        'education_system': education_system,
                        'current_year': current_year,
                        'mode_paie': mode_paie,
                        'mode_bulletin': mode_bulletin,
                        'seuil_admission': seuil_admission,
                    }
                )

                if created_school:
                    # Créer un abonnement par défaut (1 an)
                    Subscription.objects.create(
                        school=school,
                        plan='classic',
                        duration_months=12,
                        start_date=timezone.now(),
                        end_date=timezone.now() + timedelta(days=365),
                        is_active=True,
                    )
                    created += 1
                    self.stdout.write(self.style.SUCCESS(f"✓ Créé: {name} ({subdomain})"))
                else:
                    # Mise à jour
                    school.name = name or school.name
                    school.is_active = is_active
                    school.address = address or school.address
                    school.city = city or school.city
                    school.country = country or school.country
                    school.phone = phone or school.phone
                    school.email = email or school.email
                    school.education_system = education_system or school.education_system
                    school.current_year = current_year or school.current_year
                    school.mode_paie = mode_paie or school.mode_paie
                    school.mode_bulletin = mode_bulletin or school.mode_bulletin
                    school.seuil_admission = seuil_admission or school.seuil_admission
                    school.save()
                    updated += 1
                    self.stdout.write(f"↑ Mis à jour: {name}")

            except Exception as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f"Erreur ligne {row_idx}: {e}"))

        self.stdout.write(self.style.SUCCESS(
            f"\nImport terminé: {created} créés, {updated} mis à jour, {errors} erreurs"
        ))
