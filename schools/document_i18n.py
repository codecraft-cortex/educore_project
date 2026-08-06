"""
EduCore – Localisation FR/EN des documents officiels (PDF, exports).

Règle (identique aux reçus) :
  - école education_system=en → anglais
  - école bilingual + élève.education_system=en → anglais
  - sinon → français
  - documents sans élève (liste, EDT) : langue de l'école ; bilingue → FR par défaut
"""
from __future__ import annotations

from decimal import Decimal


def is_document_english(school, student=None) -> bool:
    """Anglophone si l'école est EN ; bilingue → langue de l'élève si dispo."""
    system = (getattr(school, 'education_system', '') or '').lower()
    if system == 'en':
        return True
    if system == 'bilingual' and student is not None:
        return (getattr(student, 'education_system', '') or '').lower() == 'en'
    return False


def translate_mention(mention: str, *, en: bool) -> str:
    if not mention:
        return mention
    if not en:
        return mention
    mapping = {
        'Excellent': 'Excellent',
        'Très Bien': 'Very Good',
        'Bien': 'Good',
        'Assez Bien': 'Fairly Good',
        'Passable': 'Fair',
        'Médiocre': 'Mediocre',
        'Faible': 'Weak',
        'Insuffisant': 'Insufficient',
        'Minable': 'Dreadful',
    }
    return mapping.get(mention, mention)


def receipt_labels(en: bool) -> dict:
    if en:
        return {
            'republic': 'DEMOCRATIC REPUBLIC OF CAMEROON',
            'receipt': 'RECEIPT',
            'date': 'Date',
            'time': 'Time',
            'receipt_no': 'Receipt No.',
            'payment_code': 'Payment Code',
            'session': 'Session',
            'cashier': 'Cashier',
            'student': 'STUDENT',
            'gender': 'Gender',
            'cycle': 'Cycle',
            'track': 'Track',
            'option': 'Option',
            'class': 'Class',
            'operation': 'OPERATION',
            'amount_paid': 'Amount paid in FCFA',
            'fee_type': 'FEE TYPE',
            'motif': 'STATUS',
            'amount': 'AMOUNT',
            'remaining': 'BALANCE DUE',
            'installment': 'Installment',
            'settled': 'Settled in full',
            'provisional': 'PROVISIONAL RECEIPT',
            'nb1': 'NB: Fees paid at the cashier are non-refundable.',
            'nb2': 'Any altered or falsified receipt is void.',
            'signature': 'Signature',
            'male': 'Male',
            'female': 'Female',
            'cycle_first': 'First cycle',
            'cycle_second': 'Second cycle',
            'track_general': 'General',
            'track_technical': 'Technical',
            'verify': 'Scan to verify authenticity',
        }
    return {
        'republic': 'REPUBLIQUE DEMOCRATIQUE DU CAMEROUN',
        'receipt': 'REÇU',
        'date': 'Date',
        'time': 'Heure',
        'receipt_no': 'N° Reçu',
        'payment_code': 'Code Paiement',
        'session': 'Session',
        'cashier': 'Percepteur (rice)',
        'student': 'ELEVE',
        'gender': 'Genre',
        'cycle': 'Cycle',
        'track': 'Filière',
        'option': 'Option',
        'class': 'Classe',
        'operation': 'OPERATION',
        'amount_paid': 'Montant versé en FCFA',
        'fee_type': 'TYPE DE FRAIS',
        'motif': 'MOTIF',
        'amount': 'MONTANT',
        'remaining': 'RESTE A PAYER',
        'installment': 'Acompte',
        'settled': 'Soldé',
        'provisional': 'REÇU PROVISOIRE',
        'nb1': 'NB : Tous les frais payés à la caisse ne sont pas remboursables.',
        'nb2': 'Tout reçu raturé ou falsifié est sans valeur.',
        'signature': 'Signature',
        'male': 'Masculin',
        'female': 'Féminin',
        'cycle_first': 'Premier cycle',
        'cycle_second': 'Second cycle',
        'track_general': 'Général',
        'track_technical': 'Technique',
        'verify': 'Scanner pour vérifier l’authenticité',
    }


def bulletin_labels(en: bool) -> dict:
    if en:
        return {
            'title': 'REPORT CARD — {periode}',
            'title_bilingual': 'BULLETIN DE NOTES / REPORT CARD — {periode}',
            'academic_year': 'Academic year : {year}',
            'academic_year_bilingual': 'Année scolaire / Academic year : {year}',
            'full_name': 'Full name',
            'matricule': 'Student ID',
            'class': 'Class',
            'gender': 'Gender',
            'dob': 'Date of birth',
            'born_at': 'in',
            'nationality': 'Nationality',
            'repeater': 'Repeating',
            'effectif': 'Class size',
            'class_teacher': 'Class teacher',
            'parent_name': 'Parent/Guardian',
            'parent_phone': 'Parent phone',
            'yes': 'Yes',
            'no': 'No',
            'subject': 'Subject',
            'coef': 'Coef',
            'grade_20': 'Mark/20',
            'weighted': 'Mark×Coef',
            'rank_subject': 'Rank',
            'appreciation': 'Comment',
            'teacher': 'Teacher',
            'totals': 'TOTALS',
            'overall_average': 'Overall average',
            'mention': 'Mention',
            'rank': 'Rank',
            'class_average': 'Class average',
            'absences': 'Absences',
            'absences_justified': 'Justified absences',
            'absences_unjustified': 'Unjustified absences',
            'lates': 'Lates',
            'total_points': 'Total points / coef',
            'council_remarks': 'Class council remarks',
            'appreciation_prefix': 'Comment : {text}',
            'signed_by': 'Electronically signed by {name} on {date} — Hash : {hash}...',
            'signed_by_short': 'Signed by {name} — {date}',
            'sig_director': "Principal's visa",
            'sig_class_teacher': "Class teacher's signature",
            'sig_parent': "Parent/Guardian's visa",
            'printed_on': 'Printed on {date}',
            'seq_short': 'Seq {n}',
            'seq_a': 'Seq A',
            'seq_b': 'Seq B',
            'avg_subject': 'Avg',
            'seq_averages_reminder': 'Sequence averages : {a_label} = {a} — {b_label} = {b}',
            'council_decision': 'Class council decision',
            'decision_admitted': 'Promoted to the next class',
            'decision_repeating': 'Must repeat the year',
            'decision_pending': '—',
            'annual_avg': 'Annual avg',
        }
    return {
        'title': 'BULLETIN DE NOTES — {periode}',
        'title_bilingual': 'BULLETIN DE NOTES / REPORT CARD — {periode}',
        'academic_year': 'Année scolaire : {year}',
        'academic_year_bilingual': 'Année scolaire / Academic year : {year}',
        'full_name': 'Nom & Prénom',
        'matricule': 'Matricule',
        'class': 'Classe',
        'gender': 'Sexe',
        'dob': 'Date de naissance',
        'born_at': 'à',
        'nationality': 'Nationalité',
        'repeater': 'Redoublant',
        'effectif': 'Effectif',
        'class_teacher': 'Prof. titulaire',
        'parent_name': 'Parent / Tuteur',
        'parent_phone': 'Tél. parent',
        'yes': 'Oui',
        'no': 'Non',
        'subject': 'Matière',
        'coef': 'Coef',
        'grade_20': 'Note/20',
        'weighted': 'Note×Coef',
        'rank_subject': 'Rang',
        'appreciation': 'Appréciation',
        'teacher': 'Professeur',
        'totals': 'TOTAUX',
        'overall_average': 'Moyenne générale',
        'mention': 'Mention',
        'rank': 'Rang',
        'class_average': 'Moyenne de classe',
        'absences': 'Absences',
        'absences_justified': 'Absences justifiées',
        'absences_unjustified': 'Absences non justifiées',
        'lates': 'Retards',
        'total_points': 'Total points / coef',
        'council_remarks': 'Observations du conseil de classe',
        'appreciation_prefix': 'Appréciation : {text}',
        'signed_by': 'Signé électroniquement par {name} le {date} — Hash : {hash}...',
        'signed_by_short': 'Signé par {name} — {date}',
        'sig_director': "Visa du chef d'établissement",
        'sig_class_teacher': 'Signature du professeur principal',
        'sig_parent': 'Visa du parent / tuteur',
        'printed_on': 'Imprimé le {date}',
        'seq_short': 'S{n}',
        'seq_a': 'Séqu. A',
        'seq_b': 'Séqu. B',
        'avg_subject': 'Moy',
        'seq_averages_reminder': 'Moyennes des séquences : {a_label} = {a} — {b_label} = {b}',
        'council_decision': 'Décision du conseil de classe',
        'decision_admitted': 'Admis en classe supérieure',
        'decision_repeating': 'Redouble',
        'decision_pending': '—',
        'annual_avg': 'Moy. annuelle',
    }


def honor_roll_labels(en: bool) -> dict:
    if en:
        return {
            'school_fallback': 'School',
            'title': 'HONOR ROLL',
            'subtitle': 'CERTIFICATE OF COMMENDATION',
            'presented_to': 'Is hereby awarded to',
            'class': 'Class',
            'period': 'Period',
            'year': 'Year',
            'average': 'Average',
            'rank': 'Rank',
            'mention': 'Mention',
            'date': 'DATE',
            'signature': 'SIGNATURE',
            'footer': 'Official document · {school} · Ref. {ref}',
            'reason_template': (
                'For outstanding academic work and remarkable results '
                'during {periode}, with an average of {moyenne}/20{rang_part}.'
            ),
            'rank_part': ' (rank {rang}/{effectif})',
            'rank_part_short': ' (rank {rang})',
        }
    return {
        'school_fallback': 'École',
        'title': "TABLEAU D'HONNEUR",
        'subtitle': 'CERTIFICAT DE FÉLICITATIONS',
        'presented_to': 'Est décerné à',
        'class': 'Classe',
        'period': 'Période',
        'year': 'Année',
        'average': 'Moyenne',
        'rank': 'Rang',
        'mention': 'Mention',
        'date': 'DATE',
        'signature': 'SIGNATURE',
        'footer': 'Document officiel · {school} · Réf. {ref}',
        'reason_template': (
            "Pour l'excellence de son travail scolaire et ses résultats remarquables "
            'au cours de {periode}, avec une moyenne de {moyenne}/20{rang_part}.'
        ),
        'rank_part': ' (rang {rang}/{effectif})',
        'rank_part_short': ' (rang {rang})',
    }


def honor_roll_api_messages(en: bool) -> dict:
    if en:
        return {
            'need_ids': 'classe_id and periode_id are required.',
            'not_found': 'Class or period not found.',
            'bad_criterion': 'criterion must be top_n or min_average.',
            'reason_required': 'The honor roll reason is required.',
            'issued': '{count} honor roll certificate(s) issued.',
            'award_not_found': 'Certificate not found.',
            'hint_empty': 'Generate class report cards first if the list is empty.',
        }
    return {
        'need_ids': 'classe_id et periode_id sont requis.',
        'not_found': 'Classe ou période introuvable.',
        'bad_criterion': 'criterion doit être top_n ou min_average.',
        'reason_required': "Le motif du tableau d'honneur est requis.",
        'issued': "{count} certificat(s) de tableau d'honneur émis.",
        'award_not_found': 'Certificat introuvable.',
        'hint_empty': "Générez d'abord les bulletins de la classe si la liste est vide.",
    }


def convocation_labels(en: bool) -> dict:
    if en:
        return {
            'title': 'EXAMINATION SUMMONS',
            'session': 'Session : {name}',
            'full_name': 'Full name',
            'matricule': 'Student ID',
            'class': 'Class',
            'subject': 'Subject',
            'date': 'Date',
            'time': 'Time',
            'room': 'Room',
            'coef': 'Coefficient',
            'room_tba': 'To be confirmed',
            'rules': [
                '• Arrive 15 minutes before the start of the exam',
                '• Bring this summons and your student ID card',
                '• Late arrivals will not be admitted after 30 minutes',
                '• Mobile phones are forbidden in the examination room',
            ],
        }
    return {
        'title': 'CONVOCATION AUX EXAMENS',
        'session': 'Session : {name}',
        'full_name': 'Nom & Prénom',
        'matricule': 'Matricule',
        'class': 'Classe',
        'subject': 'Matière',
        'date': 'Date',
        'time': 'Heure',
        'room': 'Salle',
        'coef': 'Coefficient',
        'room_tba': 'À définir',
        'rules': [
            "• Se présenter 15 minutes avant le début de l'épreuve",
            "• Apporter cette convocation et votre carte d'élève",
            '• Les retards ne seront pas tolérés après 30 minutes',
            '• Téléphones portables interdits en salle d\'examen',
        ],
    }


def student_list_labels(en: bool) -> dict:
    if en:
        return {
            'title': 'Student list',
            'sheet': 'Students',
            'headers': [
                'Student ID', 'Last name', 'First name', 'Gender', 'Date of birth',
                'Place of birth', 'Nationality', 'Class', 'Status',
                'Parent name', 'Parent phone', 'Parent email',
            ],
        }
    return {
        'title': 'Liste des élèves',
        'sheet': 'Élèves',
        'headers': [
            'Matricule', 'Nom', 'Prénom', 'Sexe', 'Date naissance',
            'Lieu naissance', 'Nationalité', 'Classe', 'Statut',
            'Nom parent', 'Téléphone parent', 'Email parent',
        ],
    }


def edt_labels(en: bool) -> dict:
    if en:
        return {
            'title': 'Timetable — {year}',
            'time': 'Time',
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
        }
    return {
        'title': 'Emploi du temps — {year}',
        'time': 'Horaire',
        'days': ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'],
    }


def default_honor_reason(*, school, student, periode_nom: str, moyenne, rang=None, effectif=None) -> str:
    en = is_document_english(school, student)
    L = honor_roll_labels(en)
    moy = f"{Decimal(moyenne):.2f}" if moyenne is not None else '—'
    rang_part = ''
    if rang:
        if effectif:
            rang_part = L['rank_part'].format(rang=rang, effectif=effectif)
        else:
            rang_part = L['rank_part_short'].format(rang=rang)
    return L['reason_template'].format(
        periode=periode_nom,
        moyenne=moy,
        rang_part=rang_part,
    )
