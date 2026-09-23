"""
Commande Django pour importer les séries depuis le fichier Excel 05_series.xlsx
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')
django.setup()

from django.core.management.base import BaseCommand
from openpyxl import load_workbook
from students.models import Serie, Niveau
from schools.models import School


class Command(BaseCommand):
    help = 'Importe les séries depuis le fichier Excel 05_series.xlsx'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            default='excel_templates/05_series.xlsx',
            help='Chemin vers le fichier Excel des séries',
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
                if not data.get('school_subdomain*'):
                    continue

                school_subdomain = data['school_subdomain*']
                nom = data['nom*']
                niveau_nom = data['niveau_nom*']
                description = data.get('description', '')
                catalog_variant_code = data.get('catalog_variant_code', '')
                catalog_variant = None
                if catalog_variant_code:
                    from students.models import CatalogVariant
                    catalog_variant = CatalogVariant.objects.filter(code=catalog_variant_code).first()

                school = School.objects.filter(subdomain=school_subdomain).first()
                if not school:
                    self.stderr.write(self.style.WARNING(f"École introuvable: {school_subdomain}"))
                    errors += 1
                    continue

                niveau = Niveau.objects.filter(school=school, nom=niveau_nom).first()
                if not niveau:
                    self.stderr.write(self.style.WARNING(f"Niveau introuvable: {niveau_nom} @ {school.name}"))
                    errors += 1
                    continue

                serie, created_s = Serie.objects.get_or_create(
                    school=school,
                    nom=nom,
                    niveau=niveau,
                    defaults={
                        'description': description,
                        'catalog_variant': catalog_variant,
                    }
                )

                if created_s:
                    created += 1
                    self.stdout.write(self.style.SUCCESS(f"✓ Créé: {nom} ({niveau_nom}) @ {school.name}"))
                else:
                    # Mise à jour
                    serie.description = description
                    serie.catalog_variant = catalog_variant
                    serie.save()
                    updated += 1
                    self.stdout.write(f"↑ Mis à jour: {nom} ({niveau_nom}) @ {school.name}")

            except Exception as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f"Erreur ligne {row_idx}: {e}"))

        self.stdout.write(self.style.SUCCESS(
            f"\nImport terminé: {created} créés, {updated} mis à jour, {errors} erreurs"
        ))
