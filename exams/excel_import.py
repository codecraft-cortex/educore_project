"""
EduCore — Import Excel examens : salles, EDT, sessions, épreuves.
"""
import logging
from decimal import Decimal

from django.contrib.auth import get_user_model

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
from exams.models import EmploiDuTemps, Epreuve, ExamSession, Salle
from students.excel_resolve import parse_excel_date, parse_excel_time
from students.models import Classe, Matiere

logger = logging.getLogger('educore')
CustomUser = get_user_model()

JOUR_MAP = {
    '0': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5,
    'lundi': 0, 'mardi': 1, 'mercredi': 2, 'jeudi': 3,
    'vendredi': 4, 'samedi': 5,
    'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
    'friday': 4, 'saturday': 5,
    'lun': 0, 'mar': 1, 'mer': 2, 'jeu': 3, 'ven': 4, 'sam': 5,
}

SESSION_TYPES = frozenset({'composition', 'bepc', 'bac', 'rattrapage', 'autre'})

# ── Salles ────────────────────────────────────────────────
SALLES_REQUISES = ['nom']
SALLES_OPTIONNELLES = ['capacite', 'type_salle', 'is_active']
SALLES_HEADERS = ['Nom', 'Capacite', 'Type salle', 'Actif']
SALLES_SAMPLE = ['Salle A', '40', 'Salle normale', 'TRUE']
SALLES_ALIASES = {
    'nom': ['name', 'salle', 'room', 'libelle', 'libellé'],
    'capacite': ['capacity', 'places', 'capacité'],
    'type_salle': ['type', 'room_type', 'categorie', 'type salle'],
    'is_active': ['active', 'actif', 'enabled'],
}

# ── EDT ───────────────────────────────────────────────────
EDT_REQUISES = [
    'classe', 'matiere', 'jour', 'heure_debut', 'heure_fin', 'annee_scolaire',
]
EDT_OPTIONNELLES = ['enseignant_username', 'salle', 'is_active']
EDT_HEADERS = [
    'Classe', 'Matiere', 'Enseignant username', 'Salle',
    'Jour', 'Heure debut', 'Heure fin', 'Annee scolaire', 'Actif',
]
EDT_SAMPLE = [
    'Tle A', 'MATH', 'jdupont', 'Salle A', '0', '08:00', '10:00', '2025-2026', 'TRUE',
]
EDT_ALIASES = {
    'classe': ['class', 'class_name', 'nom_classe'],
    'matiere': ['matière', 'subject', 'code_matiere', 'discipline'],
    'enseignant_username': [
        'enseignant', 'teacher', 'username', 'prof', 'enseignant_login',
        'enseignant username',
    ],
    'salle': ['room', 'salle_nom', 'room_name'],
    'jour': ['day', 'weekday', 'jour_semaine'],
    'heure_debut': ['start', 'debut', 'start_time', 'from', 'heure debut'],
    'heure_fin': ['end', 'fin', 'end_time', 'to', 'heure fin'],
    'annee_scolaire': [
        'annee', 'année', 'year', 'academic_year', 'school_year', 'annee scolaire',
    ],
    'is_active': ['active', 'actif', 'enabled'],
}

# ── Sessions ──────────────────────────────────────────────
SESSIONS_REQUISES = ['nom', 'type_examen', 'annee_scolaire', 'date_debut', 'date_fin']
SESSIONS_OPTIONNELLES = ['description']
SESSIONS_HEADERS = [
    'Nom', 'Type examen', 'Annee scolaire', 'Date debut', 'Date fin', 'Description',
]
SESSIONS_SAMPLE = [
    'Composition T1', 'composition', '2025-2026', '01/12/2025', '15/12/2025', '',
]
SESSIONS_ALIASES = {
    'nom': ['name', 'session', 'libelle', 'libellé', 'titre'],
    'type_examen': ['type', 'exam_type', 'type_exam', 'type examen'],
    'annee_scolaire': [
        'annee', 'année', 'year', 'academic_year', 'school_year', 'annee scolaire',
    ],
    'date_debut': ['start_date', 'debut', 'from', 'date debut'],
    'date_fin': ['end_date', 'fin', 'to', 'date fin'],
    'description': ['desc', 'details', 'commentaire'],
}

# ── Épreuves ──────────────────────────────────────────────
EPREUVES_REQUISES = [
    'session', 'classe', 'matiere', 'date', 'heure_debut', 'heure_fin',
]
EPREUVES_OPTIONNELLES = [
    'salle', 'surveillant_username', 'duree_minutes', 'coefficient',
]
EPREUVES_HEADERS = [
    'Session', 'Classe', 'Matiere', 'Date', 'Heure debut', 'Heure fin',
    'Salle', 'Surveillant username', 'Duree minutes', 'Coefficient',
]
EPREUVES_SAMPLE = [
    'Composition T1', 'Tle A', 'MATH', '05/12/2025', '08:00', '10:00',
    'Salle A', 'surv1', '120', '4',
]
EPREUVES_ALIASES = {
    'session': ['session_nom', 'exam_session', 'nom_session'],
    'classe': ['class', 'class_name', 'nom_classe'],
    'matiere': ['matière', 'subject', 'code_matiere', 'discipline'],
    'date': ['jour', 'exam_date'],
    'heure_debut': ['start', 'debut', 'start_time', 'heure debut'],
    'heure_fin': ['end', 'fin', 'end_time', 'heure fin'],
    'salle': ['room', 'salle_nom'],
    'surveillant_username': [
        'surveillant', 'supervisor', 'proctor', 'username_surveillant',
        'surveillant username',
    ],
    'duree_minutes': ['duree', 'duration', 'minutes', 'duree minutes'],
    'coefficient': ['coef', 'coeff'],
}


def _resolve_classe(school, nom):
    key = clean_cell(nom)
    if not key:
        return None
    return Classe.objects.for_school(school).filter(nom__iexact=key).first()


def _resolve_matiere(school, key, classe_obj):
    k = clean_cell(key)
    if not k or not classe_obj:
        return None
    qs = Matiere.objects.for_school(school).filter(classe=classe_obj)
    obj = qs.filter(code__iexact=k).first()
    if obj:
        return obj
    return qs.filter(nom__iexact=k).first()


def _resolve_salle(school, nom):
    key = clean_cell(nom)
    if not key:
        return None
    return Salle.objects.for_school(school).filter(nom__iexact=key).first()


def _resolve_user(username):
    key = clean_cell(username)
    if not key:
        return None
    return CustomUser.objects.filter(username__iexact=key).first()


def _parse_jour(value):
    s = clean_cell(value).lower()
    if not s:
        return None
    if s in JOUR_MAP:
        return JOUR_MAP[s]
    n = parse_int(s)
    if n is not None and 0 <= n <= 5:
        return n
    return None


# ── Templates ─────────────────────────────────────────────
def generate_salles_template():
    return generate_excel_template(
        SALLES_HEADERS, SALLES_SAMPLE,
        sheet_title='Salles', filename_hint='import_salles.xlsx',
        instructions=[
            '• nom* — unique par école',
            '• capacite — nombre de places (défaut 30)',
            '• type_salle — texte libre',
        ],
    )


def generate_edt_template():
    return generate_excel_template(
        EDT_HEADERS, EDT_SAMPLE,
        sheet_title='EDT', filename_hint='import_edt.xlsx',
        instructions=[
            '• classe* / matiere* (code ou nom) / jour* / heures* / annee_scolaire*',
            '• jour : 0-5 ou Lundi…Samedi',
            '• enseignant_username / salle — optionnels',
        ],
    )


def generate_sessions_template():
    return generate_excel_template(
        SESSIONS_HEADERS, SESSIONS_SAMPLE,
        sheet_title='Sessions', filename_hint='import_sessions_examen.xlsx',
        instructions=[
            '• nom* | type_examen* | annee_scolaire* | date_debut* | date_fin*',
            '• type_examen ∈ composition | bepc | bac | rattrapage | autre',
        ],
    )


def generate_epreuves_template():
    return generate_excel_template(
        EPREUVES_HEADERS, EPREUVES_SAMPLE,
        sheet_title='Épreuves', filename_hint='import_epreuves.xlsx',
        instructions=[
            '• session* — nom exact de la session d’examen',
            '• classe* / matiere* / date* / heure_debut* / heure_fin*',
            '• salle / surveillant_username — optionnels',
        ],
    )


# ── Imports ───────────────────────────────────────────────
def import_salles_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=SALLES_ALIASES)
    if err:
        return err
    col_err = validate_required_columns(df, SALLES_REQUISES, SALLES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))
    for index, row in df.iterrows():
        ligne = index + 2
        try:
            nom = clean_cell(row.get('nom', ''))
            if not nom:
                results['errors'].append({'ligne': ligne, 'error': 'nom manquant.'})
                continue
            capacite = parse_int(row.get('capacite'), default=30) or 30
            type_salle = clean_cell(row.get('type_salle', ''))
            is_active = parse_bool(row.get('is_active'), default=True)

            existing = Salle.objects.for_school(school).filter(nom__iexact=nom).first()
            if existing:
                if maj_existants:
                    existing.capacite = capacite
                    existing.type_salle = type_salle or existing.type_salle
                    existing.is_active = is_active
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                Salle.objects.create(
                    school=school, nom=nom, capacite=capacite,
                    type_salle=type_salle, is_active=is_active,
                )
                results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})
    return results


def import_edt_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=EDT_ALIASES)
    if err:
        return err
    col_err = validate_required_columns(df, EDT_REQUISES, EDT_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))
    for index, row in df.iterrows():
        ligne = index + 2
        try:
            classe_obj = _resolve_classe(school, row.get('classe'))
            if not classe_obj:
                results['errors'].append({'ligne': ligne, 'error': 'Classe introuvable.'})
                continue
            matiere = _resolve_matiere(school, row.get('matiere'), classe_obj)
            if not matiere:
                results['errors'].append({'ligne': ligne, 'error': 'Matière introuvable.'})
                continue
            jour = _parse_jour(row.get('jour'))
            if jour is None:
                results['errors'].append({'ligne': ligne, 'error': 'jour invalide (0-5 ou Lundi…).'})
                continue
            h_debut = parse_excel_time(row.get('heure_debut'))
            h_fin = parse_excel_time(row.get('heure_fin'))
            if not h_debut or not h_fin:
                results['errors'].append({'ligne': ligne, 'error': 'Heures invalides.'})
                continue
            if h_fin <= h_debut:
                results['errors'].append({
                    'ligne': ligne, 'error': 'heure_fin doit être après heure_debut.',
                })
                continue
            annee = clean_cell(row.get('annee_scolaire', ''))
            if not annee:
                results['errors'].append({'ligne': ligne, 'error': 'annee_scolaire manquante.'})
                continue

            enseignant = _resolve_user(row.get('enseignant_username'))
            if clean_cell(row.get('enseignant_username')) and not enseignant:
                results['errors'].append({
                    'ligne': ligne, 'error': 'enseignant_username introuvable.',
                })
                continue
            salle = None
            salle_nom = clean_cell(row.get('salle', ''))
            if salle_nom:
                salle = _resolve_salle(school, salle_nom)
                if not salle:
                    results['errors'].append({
                        'ligne': ligne, 'error': f'Salle « {salle_nom} » introuvable.',
                    })
                    continue
            is_active = parse_bool(row.get('is_active'), default=True)

            existing = EmploiDuTemps.objects.for_school(school).filter(
                classe=classe_obj,
                matiere=matiere,
                jour=jour,
                heure_debut=h_debut,
                annee_scolaire=annee,
            ).first()
            if existing:
                if maj_existants:
                    existing.heure_fin = h_fin
                    existing.enseignant = enseignant
                    existing.salle = salle
                    existing.is_active = is_active
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                EmploiDuTemps.objects.create(
                    school=school,
                    classe=classe_obj,
                    matiere=matiere,
                    enseignant=enseignant,
                    salle=salle,
                    jour=jour,
                    heure_debut=h_debut,
                    heure_fin=h_fin,
                    annee_scolaire=annee,
                    is_active=is_active,
                )
                results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})
    return results


def import_sessions_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=SESSIONS_ALIASES)
    if err:
        return err
    col_err = validate_required_columns(df, SESSIONS_REQUISES, SESSIONS_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))
    for index, row in df.iterrows():
        ligne = index + 2
        try:
            nom = clean_cell(row.get('nom', ''))
            type_examen = clean_cell(row.get('type_examen', '')).lower()
            annee = clean_cell(row.get('annee_scolaire', ''))
            d_debut = parse_excel_date(row.get('date_debut'))
            d_fin = parse_excel_date(row.get('date_fin'))
            if not nom:
                results['errors'].append({'ligne': ligne, 'error': 'nom manquant.'})
                continue
            if type_examen not in SESSION_TYPES:
                results['errors'].append({
                    'ligne': ligne,
                    'error': f'type_examen invalide ({type_examen or "vide"}).',
                })
                continue
            if not annee:
                results['errors'].append({'ligne': ligne, 'error': 'annee_scolaire manquante.'})
                continue
            if not d_debut or not d_fin:
                results['errors'].append({'ligne': ligne, 'error': 'Dates invalides.'})
                continue
            if d_fin < d_debut:
                results['errors'].append({
                    'ligne': ligne, 'error': 'date_fin avant date_debut.',
                })
                continue
            description = clean_cell(row.get('description', ''))

            existing = ExamSession.objects.for_school(school).filter(
                nom__iexact=nom, annee_scolaire=annee,
            ).first()
            if existing:
                if maj_existants:
                    existing.type_examen = type_examen
                    existing.date_debut = d_debut
                    existing.date_fin = d_fin
                    if description:
                        existing.description = description
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                ExamSession.objects.create(
                    school=school,
                    nom=nom,
                    type_examen=type_examen,
                    annee_scolaire=annee,
                    date_debut=d_debut,
                    date_fin=d_fin,
                    description=description,
                )
                results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})
    return results


def import_epreuves_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=EPREUVES_ALIASES)
    if err:
        return err
    col_err = validate_required_columns(df, EPREUVES_REQUISES, EPREUVES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))
    for index, row in df.iterrows():
        ligne = index + 2
        try:
            session_nom = clean_cell(row.get('session', ''))
            session = ExamSession.objects.for_school(school).filter(
                nom__iexact=session_nom,
            ).first()
            if not session:
                results['errors'].append({
                    'ligne': ligne, 'error': f'Session « {session_nom} » introuvable.',
                })
                continue
            if session.is_closed:
                results['errors'].append({
                    'ligne': ligne, 'error': 'Session clôturée.',
                })
                continue

            classe_obj = _resolve_classe(school, row.get('classe'))
            if not classe_obj:
                results['errors'].append({'ligne': ligne, 'error': 'Classe introuvable.'})
                continue
            matiere = _resolve_matiere(school, row.get('matiere'), classe_obj)
            if not matiere:
                results['errors'].append({'ligne': ligne, 'error': 'Matière introuvable.'})
                continue

            d = parse_excel_date(row.get('date'))
            h_debut = parse_excel_time(row.get('heure_debut'))
            h_fin = parse_excel_time(row.get('heure_fin'))
            if not d or not h_debut or not h_fin:
                results['errors'].append({
                    'ligne': ligne, 'error': 'date / heures invalides.',
                })
                continue
            if h_fin <= h_debut:
                results['errors'].append({
                    'ligne': ligne, 'error': 'heure_fin doit être après heure_debut.',
                })
                continue

            salle = None
            salle_nom = clean_cell(row.get('salle', ''))
            if salle_nom:
                salle = _resolve_salle(school, salle_nom)
                if not salle:
                    results['errors'].append({
                        'ligne': ligne, 'error': f'Salle « {salle_nom} » introuvable.',
                    })
                    continue

            surveillant = None
            surv_user = clean_cell(row.get('surveillant_username', ''))
            if surv_user:
                surveillant = _resolve_user(surv_user)
                if not surveillant:
                    results['errors'].append({
                        'ligne': ligne, 'error': 'surveillant_username introuvable.',
                    })
                    continue

            duree = parse_int(row.get('duree_minutes'), default=120) or 120
            coef = parse_decimal(row.get('coefficient'), default=Decimal('1')) or Decimal('1')

            existing = Epreuve.objects.for_school(school).filter(
                session=session,
                classe=classe_obj,
                matiere=matiere,
                date=d,
                heure_debut=h_debut,
            ).first()
            defaults = {
                'heure_fin': h_fin,
                'salle': salle,
                'surveillant': surveillant,
                'duree_minutes': duree,
                'coefficient': coef,
            }
            if existing:
                if maj_existants:
                    for k, v in defaults.items():
                        setattr(existing, k, v)
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                Epreuve.objects.create(
                    school=school,
                    session=session,
                    classe=classe_obj,
                    matiere=matiere,
                    date=d,
                    heure_debut=h_debut,
                    **defaults,
                )
                results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})
    return results
