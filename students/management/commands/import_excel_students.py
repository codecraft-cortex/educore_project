"""
Commande Django pour importer les élèves depuis le fichier Excel 07_eleves.xlsx
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')
django.setup()

from django.core.management.base import BaseCommand
from openpyxl import load_workbook
from students.models import Student, Classe
from schools.models import School
from datetime import datetime


class Command(BaseCommand):
    help = 'Importe les élèves depuis le fichier Excel 07_eleves.xlsx'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            default='excel_templates/07_eleves.xlsx',
            help='Chemin vers le fichier Excel des élèves',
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
                postnom = data.get('postnom', '')
                prenom = data.get('prenom', '')
                sexe = data['sexe*']
                date_naissance_str = data['date_naissance*']
                lieu_naissance = data.get('lieu_naissance', '')
                classe_nom = data['classe_nom*']
                matricule = data.get('matricule', '')
                nom_parent = data.get('nom_parent', '')
                telephone_parent = data.get('telephone_parent', '')
                adresse = data.get('adresse', '')
                is_active = data.get('is_active', 'True') == 'True'
                photo_path = data.get('photo_path', '')

                school = School.objects.filter(subdomain=school_subdomain).first()
                if not school:
                    self.stderr.write(self.style.WARNING(f"École introuvable: {school_subdomain}"))
                    errors += 1
                    continue

                classe = Classe.objects.filter(school=school, nom=classe_nom).first()
                if not classe:
                    self.stderr.write(self.style.WARNING(f"Classe introuvable: {classe_nom} @ {school.name}"))
                    errors += 1
                    continue

                # Convertir la date de naissance
                date_naissance = None
                if date_naissance_str:
                    if isinstance(date_naissance_str, datetime):
                        date_naissance = date_naissance_str.date()
                    else:
                        try:
                            date_naissance = datetime.strptime(str(date_naissance_str), '%Y-%m-%d').date()
                        except:
                            self.stderr.write(self.style.WARNING(f"Date invalide: {date_naissance_str}"))
                            date_naissance = None

                # Générer un matricule si non fourni
                if not matricule:
                    matricule = f"MAT{datetime.now().strftime('%Y%m%d')}{Student.objects.filter(school=school).count() + 1:04d}"

                student, created_s = Student.objects.get_or_create(
                    school=school,
                    matricule=matricule,
                    defaults={
                        'nom': f"{nom} {postnom}".strip(),
                        'prenom': prenom,
                        'sexe': sexe,
                        'date_naissance': date_naissance,
                        'lieu_naissance': lieu_naissance,
                        'classe': classe,
                        'nom_parent': nom_parent,
                        'phone_parent': telephone_parent,
                        'is_active': is_active,
                        'champs_custom': {'adresse': adresse} if adresse else {},
                    }
                )

                if created_s:
                    created += 1
                    self.stdout.write(self.style.SUCCESS(f"✓ Créé: {nom} {prenom} ({matricule}) @ {school.name}"))
                else:
                    # Mise à jour
                    student.nom = f"{nom} {postnom}".strip()
                    student.prenom = prenom
                    student.sexe = sexe
                    if date_naissance:
                        student.date_naissance = date_naissance
                    student.lieu_naissance = lieu_naissance
                    student.classe = classe
                    student.nom_parent = nom_parent
                    student.phone_parent = telephone_parent
                    student.is_active = is_active
                    if adresse:
                        custom = student.champs_custom or {}
                        custom['adresse'] = adresse
                        student.champs_custom = custom
                    student.save()
                    updated += 1
                    self.stdout.write(f"↑ Mis à jour: {nom} {prenom} ({matricule})")

            except Exception as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f"Erreur ligne {row_idx}: {e}"))

        self.stdout.write(self.style.SUCCESS(
            f"\nImport terminé: {created} créés, {updated} mis à jour, {errors} erreurs"
        ))
