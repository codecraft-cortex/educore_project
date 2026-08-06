"""
EduCore — Import Excel présences (mode flat).
"""
import logging

from django.db import transaction

from attendance.models import Attendance, AttendanceSession
from core.excel_utils import (
    clean_cell,
    empty_import_result,
    generate_excel_template,
    read_excel_dataframe,
    validate_required_columns,
)
from students.excel_resolve import (
    parse_excel_date,
    parse_status_attendance,
    resolve_student,
)
from students.models import Classe

logger = logging.getLogger('educore')

ATT_REQUISES = ['date', 'classe', 'status']
ATT_OPTIONNELLES = ['nom', 'prenom', 'matricule', 'notes']
ATT_HEADERS = ['date', 'classe', 'nom', 'prenom', 'matricule', 'status', 'notes']
ATT_SAMPLE = [
    '03/08/2026', '3ème A', 'MBARGA', 'Paul', '', 'present', '',
]
ATT_ALIASES = {
    'date': ['jour', 'attendance_date', 'day'],
    'classe': ['class', 'class_name', 'nom_classe'],
    'nom': ['lastname', 'last_name', 'family_name', 'name'],
    'prenom': ['prénom', 'firstname', 'first_name', 'given_name'],
    'matricule': ['mat', 'student_id', 'registration_number', 'numero_eleve'],
    'status': ['statut', 'etat', 'état', 'presence', 'présence', 'state'],
    'notes': ['note', 'observation', 'observations', 'commentaire', 'comment'],
}


def generate_attendance_template():
    return generate_excel_template(
        ATT_HEADERS,
        ATT_SAMPLE,
        sheet_title='Présences',
        filename_hint='import_presences.xlsx',
        instructions=[
            '• date* | classe* | status* — obligatoires',
            '• Identité élève : nom+prenom (préféré) OU matricule',
            '• status ∈ present | absent | late | excused (P/A/R/E, Présent…)',
            '• Upsert par (élève, classe, date)',
        ],
    )


def import_attendance_from_file(fichier, school, user):
    df, err = read_excel_dataframe(fichier, aliases=ATT_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, ATT_REQUISES, ATT_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            d = parse_excel_date(row.get('date'))
            if not d:
                results['errors'].append({'ligne': ligne, 'error': 'Date invalide ou manquante.'})
                continue

            classe_nom = clean_cell(row.get('classe', ''))
            if not classe_nom:
                results['errors'].append({'ligne': ligne, 'error': 'Classe manquante.'})
                continue
            classe_obj = Classe.objects.for_school(school).filter(
                nom__iexact=classe_nom,
            ).first()
            if not classe_obj:
                results['errors'].append({
                    'ligne': ligne, 'error': f'Classe « {classe_nom} » introuvable.',
                })
                continue

            status = parse_status_attendance(row.get('status'))
            if not status:
                results['errors'].append({
                    'ligne': ligne,
                    'error': 'status invalide (present/absent/late/excused ou P/A/R/E).',
                })
                continue

            matricule = clean_cell(row.get('matricule', ''))
            nom = clean_cell(row.get('nom', ''))
            prenom = clean_cell(row.get('prenom', ''))
            if not matricule and not (nom and prenom):
                results['errors'].append({
                    'ligne': ligne,
                    'error': 'Identité élève requise : matricule OU (nom + prenom).',
                })
                continue

            student = resolve_student(
                school,
                matricule=matricule,
                nom=nom,
                prenom=prenom,
                classe_obj=classe_obj if not matricule else None,
            )
            if not student:
                label = matricule or f'{nom} {prenom}'
                results['errors'].append({
                    'ligne': ligne,
                    'error': f'Élève introuvable ou ambigu : {label}.',
                })
                continue

            notes = clean_cell(row.get('notes', ''))

            with transaction.atomic():
                AttendanceSession.objects.get_or_create(
                    school=school,
                    classe=classe_obj,
                    date=d,
                    defaults={'recorded_by': user, 'is_complete': False},
                )
                _, created = Attendance.objects.update_or_create(
                    school=school,
                    student=student,
                    classe=classe_obj,
                    date=d,
                    defaults={
                        'status': status,
                        'notes': notes,
                        'recorded_by': user,
                        'is_synced': True,
                    },
                )
                if created:
                    results['created'] += 1
                else:
                    results['updated'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import attendance] %s créées, %s MAJ, %s erreurs | %s',
        results['created'], results['updated'], len(results['errors']), school.name,
    )
    return results
