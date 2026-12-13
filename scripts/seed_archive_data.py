"""
Script de seed pour peupler une année précédente (2025-2026) avec bulletins,
notes, tableaux d'honneur et paiements archivés afin de tester le module Archives.
"""
import os
import sys
from decimal import Decimal
from pathlib import Path
from django.utils import timezone

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')
django.setup()

from schools.models import School, SchoolAcademicYear
from accounts.models import CustomUser, UserSchool
from students.models import (
    Classe, Student, PeriodeEvaluation, Matiere, Note, Bulletin, HonorRollAward
)
from finances.models import Transaction, FeeType
from students.archives import archive_year, build_archive_snapshot


def seed_archive():
    # 1. Récupérer l'école principale (Lycée Général Leclerc)
    school = School.objects.get(id=2)
    print(f"École cible : {school.name} (id={school.id})")

    year_label = '2025-2026'
    acad_year, _ = SchoolAcademicYear.objects.get_or_create(
        school=school,
        label=year_label,
        defaults={
            'source': 'school',
            'is_current': False,
            'is_active': True,
        }
    )

    # Récupérer l'admin et un prof pour signature et professeur principal
    admin_user = CustomUser.objects.filter(memberships__school=school, memberships__role='admin').first()
    teacher_user = CustomUser.objects.filter(memberships__school=school, memberships__role='teacher').first()

    # Assigner un professeur principal sur une classe pour valider le droit titulaire
    classe_test = Classe.objects.filter(school=school, nom='6ème M2').first()
    if classe_test and teacher_user:
        classe_test.titulaire = teacher_user
        classe_test.save(update_fields=['titulaire'])
        print(f"Classe {classe_test.nom} assignée au titulaire {teacher_user.get_full_name()} ({teacher_user.username})")

    # Récupérer les périodes 2025-2026
    periodes = list(PeriodeEvaluation.objects.filter(school=school, annee_scolaire=year_label).order_by('id'))
    if not periodes:
        print("Aucune période trouvée pour 2025-2026 ! Création...")
        p_t1 = PeriodeEvaluation.objects.create(
            school=school, nom='Trimestre 1', type_periode='trimestre', numero=1, annee_scolaire=year_label
        )
        p_t2 = PeriodeEvaluation.objects.create(
            school=school, nom='Trimestre 2', type_periode='trimestre', numero=2, annee_scolaire=year_label
        )
        p_t3 = PeriodeEvaluation.objects.create(
            school=school, nom='Trimestre 3', type_periode='trimestre', numero=3, annee_scolaire=year_label
        )
        p_ann = PeriodeEvaluation.objects.create(
            school=school, nom='Annuel', type_periode='annuel', numero=1, annee_scolaire=year_label
        )
        periodes = [p_t1, p_t2, p_t3, p_ann]

    t1 = next((p for p in periodes if 'Trimestre 1' in p.nom), periodes[0])
    t2 = next((p for p in periodes if 'Trimestre 2' in p.nom), periodes[min(1, len(periodes)-1)])
    t3 = next((p for p in periodes if 'Trimestre 3' in p.nom), None)
    annuel = next((p for p in periodes if 'Annuel' in p.nom), None)

    matieres = list(Matiere.objects.filter(school=school)[:6])

    # 2. Pour plusieurs classes, créer notes et bulletins
    classes = list(Classe.objects.filter(school=school)[:5])
    print(f"Création de données d'archives sur {len(classes)} classes...")

    bulletins_created = 0
    notes_created = 0
    honor_created = 0

    mentions_table = [
        (16.0, "Très Bien", "Félicitations du conseil de classe"),
        (14.0, "Bien", "Tableau d'honneur et encouragements"),
        (12.0, "Assez Bien", "Tableau d'honneur"),
        (10.0, "Passable", "Efforts réguliers constatés"),
        (8.0, "Insuffisant", "Doit redoubler d'efforts au prochain trimestre"),
    ]

    for cls in classes:
        students = list(Student.objects.filter(school=school, classe=cls, is_active=True))
        eff = len(students)
        if eff == 0:
            continue

        # Notes et Bulletins T1
        for idx, st in enumerate(students):
            # Générer une note pour chaque matière
            base_score = 11.0 + ((idx * 3 + 7) % 8)  # notes entre 11 et 18
            for m in matieres:
                n_val = min(20.0, max(6.0, base_score + ((m.id % 5) - 2) * 0.8))
                Note.objects.get_or_create(
                    school=school,
                    student=st,
                    periode=t1,
                    matiere=m,
                    defaults={
                        'note': Decimal(f"{n_val:.2f}"),
                        'note_max': Decimal('20.00'),
                        'saisie_par': teacher_user or admin_user,
                        'appreciation': 'Bon travail dans l ensemble' if n_val >= 12 else 'Peut mieux faire',
                    }
                )
                notes_created += 1

            # Bulletin T1
            moyenne = Decimal(f"{base_score:.2f}")
            mention = "Assez Bien"
            appr = "Tableau d'honneur"
            for threshold, m_label, a_text in mentions_table:
                if float(moyenne) >= threshold:
                    mention = m_label
                    appr = a_text
                    break

            b_t1, _ = Bulletin.objects.update_or_create(
                school=school,
                student=st,
                periode=t1,
                defaults={
                    'classe': cls,
                    'moyenne_generale': moyenne,
                    'effectif_classe': eff,
                    'rang': idx + 1,
                    'mention': mention,
                    'appreciation_generale': appr,
                    'absences_justifiees': (idx * 2) % 4,
                    'absences_injustifiees': idx % 2,
                    'retards': idx % 3,
                    'signe_par': admin_user,
                    'signature_date': timezone.now(),
                    'generated_at': timezone.now(),
                }
            )
            bulletins_created += 1

            # Tableau d'honneur pour les 3 premiers
            if idx < 3:
                HonorRollAward.objects.update_or_create(
                    school=school,
                    student=st,
                    periode=t1,
                    defaults={
                        'classe': cls,
                        'bulletin': b_t1,
                        'criterion': 'top_n',
                        'criterion_top_n': 3,
                        'criterion_min_average': Decimal('12.00'),
                        'reason': f"Félicitations pour le rang {idx+1}e avec une moyenne de {moyenne}/20.",
                        'moyenne': moyenne,
                        'rang': idx + 1,
                        'effectif_classe': eff,
                        'mention': mention,
                        'issued_by': admin_user,
                    }
                )
                honor_created += 1

            # Bulletin T2
            if t2:
                moy_t2 = Decimal(f"{min(19.5, max(7.0, float(moyenne) + 0.5)):.2f}")
                b_t2, _ = Bulletin.objects.update_or_create(
                    school=school,
                    student=st,
                    periode=t2,
                    defaults={
                        'classe': cls,
                        'moyenne_generale': moy_t2,
                        'effectif_classe': eff,
                        'rang': max(1, eff - idx) if idx > eff // 2 else idx + 1,
                        'mention': mention,
                        'appreciation_generale': "Progression constante et attitude positive",
                        'absences_justifiees': 1,
                        'absences_injustifiees': 0,
                        'retards': 0,
                        'signe_par': admin_user,
                        'signature_date': timezone.now(),
                        'generated_at': timezone.now(),
                    }
                )
                bulletins_created += 1

    # 3. Vérifier les transactions pour 2025-2026
    tx_count = Transaction.objects.filter(school=school, academic_year=year_label).count()
    print(f"Transactions existantes 2025-2026 : {tx_count}")

    # 4. Archiver l'année scolaire et générer le snapshot
    res = archive_year(school, acad_year)
    print(f"Archivage de l'année {year_label} : {res}")

    # Forcer la regénération du snapshot pour intégrer les bulletins et tableaux créés
    acad_year.archive_snapshot = build_archive_snapshot(school, year_label)
    acad_year.is_archived = True
    acad_year.archived_at = timezone.now()
    acad_year.save(update_fields=['archive_snapshot', 'is_archived', 'archived_at'])

    print(f"Snapshot créé avec succès !")
    print(f"Statistiques finales pour l'archive {year_label} :")
    print(f"  - Bulletins : {acad_year.archive_snapshot['totals']['bulletins']}")
    print(f"  - Tableaux d'honneur : {acad_year.archive_snapshot['totals']['honor_awards']}")
    print(f"  - Paiements total : {acad_year.archive_snapshot['totals']['transactions_total']}")
    print(f"  - Élèves : {acad_year.archive_snapshot['totals']['students']}")


if __name__ == '__main__':
    seed_archive()
