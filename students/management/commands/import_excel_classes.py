"""
Commande Django pour importer les classes depuis le fichier Excel 06_classes.xlsx
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from openpyxl import load_workbook
from students.models import Classe, Niveau, Serie
from schools.models import School

CustomUser = get_user_model()


class Command(BaseCommand):
    help = 'Importe les classes depuis le fichier Excel 06_classes.xlsx'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            default='excel_templates/06_classes.xlsx',
            help='Chemin vers le fichier Excel des classes',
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
                serie_nom = data.get('serie_nom', '') or ''
                section = data.get('section', '') or ''
                annee_scolaire = data.get('annee_scolaire', '2025-2026') or '2025-2026'
                effectif_max = int(data.get('effectif_max', 60) or 60)
                is_active = data.get('is_active', 'True') == 'True'
                titulaire_username = data.get('titulaire_username', '')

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

                serie = None
                if serie_nom:
                    serie = Serie.objects.filter(school=school, nom=serie_nom, niveau=niveau).first()

                titulaire = None
                if titulaire_username:
                    titulaire = CustomUser.objects.filter(username=titulaire_username).first()

                classe, created_c = Classe.objects.get_or_create(
                    school=school,
                    nom=nom,
                    defaults={
                        'niveau': niveau,
                        'serie': serie,
                        'section': section,
                        'annee_scolaire': annee_scolaire,
                        'effectif_max': effectif_max,
                        'is_active': is_active,
                        'titulaire': titulaire,
                    }
                )

                if created_c:
                    created += 1
                    self.stdout.write(self.style.SUCCESS(f"✓ Créé: {nom} ({niveau_nom}) @ {school.name}"))
                else:
                    # Mise à jour
                    classe.niveau = niveau
                    classe.serie = serie
                    classe.section = section
                    classe.annee_scolaire = annee_scolaire
                    classe.effectif_max = effectif_max
                    classe.is_active = is_active
                    classe.titulaire = titulaire
                    classe.save()
                    updated += 1
                    self.stdout.write(f"↑ Mis à jour: {nom} @ {school.name}")

            except Exception as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f"Erreur ligne {row_idx}: {e}"))

        self.stdout.write(self.style.SUCCESS(
            f"\nImport terminé: {created} créés, {updated} mis à jour, {errors} erreurs"
        ))
