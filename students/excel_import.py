"""
EduCore — Import Excel notes, structure classes, matières, périodes (students).
"""
import logging
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction

from core.excel_utils import (
    clean_cell,
    empty_import_result,
    generate_excel_template,
    parse_bool,
    parse_decimal,
    parse_int,
    read_excel_dataframe,
    validate_required_columns,
)
from students.excel_resolve import parse_excel_date, resolve_student
from students.models import Classe, Matiere, Niveau, Note, PeriodeEvaluation, Serie

logger = logging.getLogger('educore')
CustomUser = get_user_model()

# ── Notes ─────────────────────────────────────────────────
NOTES_REQUISES = ['matiere', 'periode', 'note']
NOTES_OPTIONNELLES = ['matricule', 'nom', 'prenom', 'classe', 'note_max', 'appreciation']
NOTES_HEADERS = [
    'Matricule', 'Nom', 'Prenom', 'Classe', 'Matiere', 'Periode', 'Note', 'Note max', 'Appreciation',
]
NOTES_SAMPLE = [
    '', 'DUPONT', 'Jean', 'Tle A', 'MATH', 'Trimestre 1', '14.50', '20', 'Bon travail',
]
NOTES_ALIASES = {
    'matricule': [
        'mat', 'student_id', 'id_eleve', 'registration_number', 'numero_eleve',
    ],
    'nom': ['lastname', 'last_name', 'family_name', 'name'],
    'prenom': ['prénom', 'firstname', 'first_name', 'given_name'],
    'classe': ['class', 'class_name', 'nom_classe'],
    'matiere': [
        'matière', 'subject', 'subject_code', 'code_matiere', 'code', 'discipline',
    ],
    'periode': [
        'période', 'period', 'trimestre', 'term', 'sequence', 'evaluation_period',
    ],
    'note': ['grade', 'score', 'mark', 'marks', 'moyenne'],
    'note_max': ['max', 'bareme', 'barème', 'out_of', 'sur', 'note_sur', 'note max'],
    'appreciation': [
        'appréciation', 'comment', 'commentaire', 'remark', 'remarks', 'obs',
    ],
}

# ── Structure classes ─────────────────────────────────────
STRUCTURE_REQUISES = ['niveau', 'classe', 'annee_scolaire']
STRUCTURE_OPTIONNELLES = [
    'serie', 'section', 'group_code', 'effectif_max', 'titulaire_username', 'is_active',
]
STRUCTURE_HEADERS = [
    'Niveau', 'Serie', 'Classe', 'Section', 'Group code',
    'Annee scolaire', 'Effectif max', 'Titulaire username', 'Actif',
]
STRUCTURE_SAMPLE = ['Terminale', 'A', 'Tle A', '', '', '2025-2026', '60', 'censeur1', 'TRUE']
STRUCTURE_ALIASES = {
    'niveau': ['level', 'grade_level', 'cycle', 'niveau_scolaire'],
    'serie': ['série', 'stream', 'series', 'filiere', 'filière'],
    'classe': ['class', 'class_name', 'nom_classe', 'classroom'],
    'section': ['sec'],
    'group_code': ['group', 'groupe', 'form_group', 'code_groupe', 'group code'],
    'annee_scolaire': [
        'annee', 'année', 'year', 'academic_year', 'school_year', 'annee_scol',
        'annee scolaire',
    ],
    'effectif_max': ['capacity', 'capacite', 'max_students', 'places', 'effectif max'],
    'titulaire_username': [
        'titulaire', 'form_teacher', 'head_teacher', 'username_titulaire', 'teacher',
        'titulaire username',
    ],
    'is_active': ['active', 'actif', 'enabled'],
}

# ── Matières ──────────────────────────────────────────────
MATIERES_REQUISES = ['classe', 'nom', 'coefficient']
MATIERES_OPTIONNELLES = ['code', 'enseignant_username', 'enseignants', 'is_active']
MATIERES_HEADERS = [
    'Classe', 'Nom', 'Code', 'Coefficient', 'Enseignant username', 'Actif',
]
MATIERES_SAMPLE = ['Tle A', 'Mathématiques', 'MATH', '4', 'jdupont', 'TRUE']
MATIERES_ALIASES = {
    'classe': ['class', 'class_name', 'nom_classe'],
    'nom': ['name', 'matiere', 'matière', 'subject', 'discipline', 'libelle'],
    'code': ['subject_code', 'code_matiere', 'abbr'],
    'coefficient': ['coef', 'coeff', 'ponderation'],
    'enseignant_username': [
        'enseignant', 'teacher', 'username', 'prof', 'enseignants',
        'enseignant username',
    ],
    'is_active': ['active', 'actif', 'enabled'],
}

# ── Périodes ──────────────────────────────────────────────
PERIODES_REQUISES = ['nom', 'type_periode', 'numero', 'annee_scolaire']
PERIODES_OPTIONNELLES = ['date_debut', 'date_fin', 'is_active']
PERIODES_HEADERS = [
    'Nom', 'Type periode', 'Numero', 'Annee scolaire', 'Date debut', 'Date fin', 'Actif',
]
PERIODES_SAMPLE = [
    'Trimestre 1', 'trimestre', '1', '2025-2026', '15/09/2025', '20/12/2025', 'TRUE',
]
PERIODES_ALIASES = {
    'nom': ['name', 'periode', 'période', 'libelle', 'libellé'],
    'type_periode': ['type', 'period_type', 'kind', 'type periode'],
    'numero': ['number', 'num', 'n', 'ordre'],
    'annee_scolaire': [
        'annee', 'année', 'year', 'academic_year', 'school_year', 'annee scolaire',
    ],
    'date_debut': ['start_date', 'debut', 'from', 'date debut'],
    'date_fin': ['end_date', 'fin', 'to', 'date fin'],
    'is_active': ['active', 'actif', 'enabled'],
}
PERIODE_TYPES = frozenset({'trimestre', 'sequence', 'annuel'})


def generate_notes_template():
    return generate_excel_template(
        NOTES_HEADERS,
        NOTES_SAMPLE,
        sheet_title='Notes',
        filename_hint='import_notes.xlsx',
        instructions=[
            '• Identité élève : matricule OU (nom + prenom) — au moins l’un des deux',
            '• matiere* — code ou nom de matière (ex. MATH)',
            '• periode* — nom exact de la période (ex. Trimestre 1)',
            '• note* — valeur numérique ; note_max défaut 20',
            '• Upsert : même élève + matière + période → mise à jour',
        ],
    )


def generate_structure_template():
    return generate_excel_template(
        STRUCTURE_HEADERS,
        STRUCTURE_SAMPLE,
        sheet_title='Structure',
        filename_hint='import_structure_classes.xlsx',
        instructions=[
            '• niveau* / classe* / annee_scolaire* — obligatoires',
            '• serie, section, group_code — optionnels',
            '• titulaire_username — username d’un compte existant',
            '• is_active — TRUE/FALSE (défaut TRUE)',
        ],
    )


def generate_matieres_template():
    return generate_excel_template(
        MATIERES_HEADERS,
        MATIERES_SAMPLE,
        sheet_title='Matières',
        filename_hint='import_matieres.xlsx',
        instructions=[
            '• classe* / nom* / coefficient* — obligatoires',
            '• enseignant_username — un username, ou plusieurs séparés par ;',
            '• Plusieurs enseignants : lignes dupliquées (même classe+nom) ou ;',
            '• Upsert par (école, classe, nom)',
        ],
    )


def generate_periodes_template():
    return generate_excel_template(
        PERIODES_HEADERS,
        PERIODES_SAMPLE,
        sheet_title='Périodes',
        filename_hint='import_periodes.xlsx',
        instructions=[
            '• nom* | type_periode* | numero* | annee_scolaire*',
            '• type_periode ∈ trimestre | sequence | annuel',
            '• Upsert unique (école, annee_scolaire, type_periode, numero)',
        ],
    )


def _resolve_matiere(school, matiere_key, classe_obj=None):
    key = clean_cell(matiere_key)
    if not key:
        return None
    qs = Matiere.objects.for_school(school).filter(is_active=True)
    if classe_obj:
        qs = qs.filter(classe=classe_obj)
    obj = qs.filter(code__iexact=key).first()
    if obj:
        return obj
    return qs.filter(nom__iexact=key).first()


def _resolve_periode(school, periode_key):
    key = clean_cell(periode_key)
    if not key:
        return None
    return PeriodeEvaluation.objects.for_school(school).filter(nom__iexact=key).first()


def _teacher_can_grade(user, role, matiere):
    if role == 'admin':
        return True
    if role != 'teacher':
        return False
    if matiere.enseignant_id == user.id:
        return True
    return matiere.enseignants.filter(pk=user.pk).exists()


def _split_usernames(raw):
    s = clean_cell(raw)
    if not s:
        return []
    parts = []
    for chunk in s.replace(',', ';').split(';'):
        u = chunk.strip()
        if u:
            parts.append(u)
    return parts


def import_notes_from_file(fichier, school, user, active_role):
    df, err = read_excel_dataframe(fichier, aliases=NOTES_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, NOTES_REQUISES, NOTES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            matricule = clean_cell(row.get('matricule', ''))
            nom = clean_cell(row.get('nom', ''))
            prenom = clean_cell(row.get('prenom', ''))
            note_val = parse_decimal(row.get('note'))

            if not matricule and not (nom and prenom):
                results['errors'].append({
                    'ligne': ligne,
                    'error': 'Identité élève requise : matricule OU (nom + prenom).',
                })
                continue
            if note_val is None:
                results['errors'].append({'ligne': ligne, 'error': 'Note invalide.'})
                continue

            classe_obj = None
            if 'classe' in df.columns and clean_cell(row.get('classe')):
                try:
                    classe_obj = Classe.objects.for_school(school).get(
                        nom__iexact=clean_cell(row['classe']),
                    )
                except Classe.DoesNotExist:
                    results['errors'].append({'ligne': ligne, 'error': 'Classe introuvable.'})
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

            if classe_obj is None:
                classe_obj = student.classe

            matiere = _resolve_matiere(school, row.get('matiere'), classe_obj)
            if not matiere:
                results['errors'].append({'ligne': ligne, 'error': 'Matière introuvable.'})
                continue

            periode = _resolve_periode(school, row.get('periode'))
            if not periode:
                results['errors'].append({'ligne': ligne, 'error': 'Période introuvable.'})
                continue
            if periode.is_closed:
                results['errors'].append({'ligne': ligne, 'error': 'Période clôturée.'})
                continue

            if not _teacher_can_grade(user, active_role, matiere):
                results['errors'].append({'ligne': ligne, 'error': 'Matière non assignée.'})
                continue

            note_max = parse_decimal(row.get('note_max'), default=Decimal('20'))
            if note_max is None or note_max <= 0:
                note_max = Decimal('20')

            appreciation = clean_cell(row.get('appreciation', ''))

            _, created = Note.objects.update_or_create(
                school=school,
                student=student,
                matiere=matiere,
                periode=periode,
                defaults={
                    'note': note_val,
                    'note_max': note_max,
                    'appreciation': appreciation,
                    'saisie_par': user,
                },
            )
            if created:
                results['created'] += 1
            else:
                results['updated'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import notes] %s créées, %s MAJ, %s erreurs | %s',
        results['created'], results['updated'], len(results['errors']), school.name,
    )
    return results


def import_structure_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=STRUCTURE_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, STRUCTURE_REQUISES, STRUCTURE_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            niveau_nom = clean_cell(row.get('niveau', ''))
            classe_nom = clean_cell(row.get('classe', ''))
            annee = clean_cell(row.get('annee_scolaire', ''))
            if not niveau_nom or not classe_nom or not annee:
                results['errors'].append({
                    'ligne': ligne,
                    'error': 'niveau, classe ou annee_scolaire manquant.',
                })
                continue

            with transaction.atomic():
                niveau, _ = Niveau.objects.get_or_create(
                    school=school,
                    nom=niveau_nom,
                    defaults={'ordre': Niveau.objects.for_school(school).count()},
                )

                serie_obj = None
                serie_nom = clean_cell(row.get('serie', ''))
                if serie_nom:
                    serie_obj, _ = Serie.objects.get_or_create(
                        school=school,
                        nom=serie_nom,
                        niveau=niveau,
                        defaults={'description': ''},
                    )

                titulaire = None
                titulaire_username = clean_cell(row.get('titulaire_username', ''))
                if titulaire_username:
                    titulaire = CustomUser.objects.filter(
                        username__iexact=titulaire_username,
                    ).first()

                defaults = {
                    'niveau': niveau,
                    'serie': serie_obj,
                    'section': clean_cell(row.get('section', '')),
                    'group_code': clean_cell(row.get('group_code', '')),
                    'annee_scolaire': annee,
                    'effectif_max': parse_int(row.get('effectif_max'), default=60) or 60,
                    'titulaire': titulaire,
                    'is_active': parse_bool(row.get('is_active'), default=True),
                }

                existing = Classe.objects.for_school(school).filter(
                    nom__iexact=classe_nom,
                ).first()
                if existing:
                    if maj_existants:
                        for k, v in defaults.items():
                            setattr(existing, k, v)
                        existing.save()
                        results['updated'] += 1
                    else:
                        results['skipped'] += 1
                else:
                    Classe.objects.create(school=school, nom=classe_nom, **defaults)
                    results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import structure] %s créées, %s MAJ, %s ignorés | %s',
        results['created'], results['updated'], results['skipped'], school.name,
    )
    return results


def import_matieres_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=MATIERES_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, MATIERES_REQUISES, MATIERES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            classe_nom = clean_cell(row.get('classe', ''))
            nom = clean_cell(row.get('nom', ''))
            if not classe_nom or not nom:
                results['errors'].append({
                    'ligne': ligne, 'error': 'classe ou nom manquant.',
                })
                continue

            classe_obj = Classe.objects.for_school(school).filter(
                nom__iexact=classe_nom,
            ).first()
            if not classe_obj:
                results['errors'].append({
                    'ligne': ligne, 'error': f'Classe « {classe_nom} » introuvable.',
                })
                continue

            coef = parse_decimal(row.get('coefficient'))
            if coef is None or coef < 1:
                results['errors'].append({
                    'ligne': ligne, 'error': 'coefficient invalide (min 1).',
                })
                continue

            code = clean_cell(row.get('code', ''))
            is_active = parse_bool(row.get('is_active'), default=True)
            usernames = _split_usernames(row.get('enseignant_username'))

            teachers = []
            for uname in usernames:
                u = CustomUser.objects.filter(username__iexact=uname).first()
                if not u:
                    results['errors'].append({
                        'ligne': ligne,
                        'error': f'Enseignant « {uname} » introuvable.',
                    })
                    teachers = None
                    break
                teachers.append(u)
            if teachers is None:
                continue

            with transaction.atomic():
                matiere, created = Matiere.objects.get_or_create(
                    school=school,
                    classe=classe_obj,
                    nom=nom,
                    defaults={
                        'code': code,
                        'coefficient': coef,
                        'is_active': is_active,
                    },
                )
                if created:
                    results['created'] += 1
                elif maj_existants:
                    matiere.code = code or matiere.code
                    matiere.coefficient = coef
                    matiere.is_active = is_active
                    matiere.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1

                for teacher in teachers:
                    matiere.add_enseignant(teacher)
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import matieres] %s créées, %s MAJ, %s ignorés, %s erreurs | %s',
        results['created'], results['updated'], results['skipped'],
        len(results['errors']), school.name,
    )
    return results


def import_periodes_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=PERIODES_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, PERIODES_REQUISES, PERIODES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            nom = clean_cell(row.get('nom', ''))
            type_periode = clean_cell(row.get('type_periode', '')).lower()
            numero = parse_int(row.get('numero'))
            annee = clean_cell(row.get('annee_scolaire', ''))
            if not nom or not annee or numero is None:
                results['errors'].append({
                    'ligne': ligne,
                    'error': 'nom, type_periode, numero ou annee_scolaire manquant.',
                })
                continue
            if type_periode not in PERIODE_TYPES:
                results['errors'].append({
                    'ligne': ligne,
                    'error': f'type_periode invalide ({type_periode or "vide"}).',
                })
                continue

            date_debut = parse_excel_date(row.get('date_debut'))
            date_fin = parse_excel_date(row.get('date_fin'))
            is_active = parse_bool(row.get('is_active'), default=True)

            existing = PeriodeEvaluation.objects.for_school(school).filter(
                annee_scolaire=annee,
                type_periode=type_periode,
                numero=numero,
            ).first()
            if existing:
                if maj_existants:
                    existing.nom = nom
                    existing.date_debut = date_debut
                    existing.date_fin = date_fin
                    existing.is_active = is_active
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                PeriodeEvaluation.objects.create(
                    school=school,
                    nom=nom,
                    type_periode=type_periode,
                    numero=numero,
                    annee_scolaire=annee,
                    date_debut=date_debut,
                    date_fin=date_fin,
                    is_active=is_active,
                )
                results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import periodes] %s créées, %s MAJ, %s ignorés | %s',
        results['created'], results['updated'], results['skipped'], school.name,
    )
    return results
