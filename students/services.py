"""
EduCore – Services étape 5b
Import Excel, Export Excel/PDF/Word, Génération Bulletins PDF, Signature électronique
"""
import io
import logging
import hashlib
from datetime import datetime

logger = logging.getLogger('educore')

# ─────────────────────────────────────────────
# Colonnes import Excel (doc 07_TEMPLATES…)
# matricule optionnel → auto-généré si vide
# ─────────────────────────────────────────────
COLONNES_REQUISES = ['nom', 'prenom']
COLONNES_OPTIONNELLES = [
    'matricule', 'sexe', 'date_naissance', 'lieu_naissance', 'nationalite',
    'classe', 'nom_parent', 'phone_parent', 'email_parent', 'profession_parent',
]
STUDENT_COLUMN_ALIASES = {
    'matricule': [
        'mat', 'id_eleve', 'student_id', 'registration_number', 'reg_no',
        'numero', 'n_matricule', 'student_number', 'admission_no', 'numero_eleve',
    ],
    'nom': [
        'name', 'last_name', 'lastname', 'surname', 'family_name', 'nom_eleve',
        'nom_de_famille',
    ],
    'prenom': [
        'first_name', 'firstname', 'given_name', 'prenoms', 'prenom_eleve',
    ],
    'sexe': ['sex', 'gender', 'genre'],
    'date_naissance': [
        'birth_date', 'birthday', 'dob', 'date_of_birth', 'naissance',
        'date naissance', 'date_de_naissance',
    ],
    'lieu_naissance': [
        'birth_place', 'place_of_birth', 'lieu_de_naissance', 'lieu naissance',
    ],
    'nationalite': ['nationality', 'citoyennete'],
    'classe': ['class', 'class_name', 'nom_classe', 'classroom'],
    'nom_parent': [
        'parent_name', 'guardian_name', 'nom_tuteur', 'parent', 'tuteur',
        'nom parent',
    ],
    'phone_parent': [
        'parent_phone', 'guardian_phone', 'tel_parent', 'telephone_parent',
        'telephone parent', 'phone', 'telephone',
    ],
    'email_parent': [
        'parent_email', 'guardian_email', 'mail_parent', 'email parent',
    ],
    'profession_parent': [
        'parent_job', 'parent_occupation', 'profession', 'profession parent',
    ],
}
EXPORT_HEADERS = [
    'Matricule', 'Nom', 'Prénom', 'Sexe', 'Date naissance',
    'Lieu naissance', 'Nationalité', 'Classe', 'Statut',
    'Nom parent', 'Téléphone parent', 'Email parent',
]


def _export_headers_for_school(school=None):
    from schools.document_i18n import is_document_english, student_list_labels
    en = is_document_english(school) if school is not None else False
    return student_list_labels(en)['headers']


def generate_next_student_matricule(school):
    """
    Matricule unique école : {année}-{NNN} (ex. 2026-042),
    d'après school.current_year ou l'année civile.
    """
    from students.models import Student

    year = None
    cy = (getattr(school, 'current_year', None) or '').strip()
    if cy and '-' in cy:
        end = cy.split('-')[-1].strip()
        if end.isdigit() and len(end) == 4:
            year = int(end)
    if year is None:
        year = datetime.now().year

    prefix = f'{year}-'
    max_n = 0
    for m in Student.objects.for_school(school).filter(
        matricule__startswith=prefix,
    ).values_list('matricule', flat=True):
        suffix = m[len(prefix):]
        if suffix.isdigit():
            max_n = max(max_n, int(suffix))

    for _ in range(10000):
        max_n += 1
        candidate = f'{prefix}{max_n:03d}'
        if not Student.objects.for_school(school).filter(matricule=candidate).exists():
            return candidate
    return f'MAT-{int(datetime.now().timestamp()) % 100_000_000}'


# ─────────────────────────────────────────────
# Import Excel
# ─────────────────────────────────────────────
def import_students_from_file(fichier, school, classe=None,
                               annee_scolaire='2025-2026', maj_existants=False):
    """
    Importe des élèves depuis un fichier Excel (.xlsx / .xls).
    Colonnes reconnues via aliases FR/EN.
    Matricule vide → génération automatique (comme le formulaire).
    """
    from core.excel_utils import (
        clean_cell,
        empty_import_result,
        read_excel_dataframe,
        validate_required_columns,
    )
    from students.models import Student, Classe

    df, err = read_excel_dataframe(fichier, aliases=STUDENT_COLUMN_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, COLONNES_REQUISES, COLONNES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            matricule = clean_cell(row.get('matricule', ''))
            nom = clean_cell(row.get('nom', '')).upper()
            prenom = clean_cell(row.get('prenom', '')).title()

            if not nom or not prenom:
                results['errors'].append({
                    'ligne': ligne,
                    'error': 'Nom ou prénom manquant.',
                })
                continue

            classe_obj = classe
            if 'classe' in df.columns and clean_cell(row.get('classe')):
                try:
                    classe_obj = Classe.objects.for_school(school).get(
                        nom__iexact=clean_cell(row['classe']),
                    )
                except Classe.DoesNotExist:
                    pass

            nat = clean_cell(row.get('nationalite', ''))
            data = {
                'nom': nom,
                'prenom': prenom,
                'sexe': _parse_sexe(row.get('sexe', '')),
                'date_naissance': _parse_date(row.get('date_naissance', '')),
                'lieu_naissance': clean_cell(row.get('lieu_naissance', '')),
                'nationalite': nat or 'Camerounaise',
                'classe': classe_obj,
                'annee_scolaire': annee_scolaire,
                'nom_parent': clean_cell(row.get('nom_parent', '')),
                'phone_parent': clean_cell(row.get('phone_parent', '')),
                'email_parent': clean_cell(row.get('email_parent', '')),
                'profession_parent': clean_cell(row.get('profession_parent', '')),
            }

            existing = None
            if matricule:
                existing = Student.objects.for_school(school).filter(
                    matricule=matricule,
                ).first()
            else:
                # Sans matricule : tenter une correspondance nom+prénom unique
                matches = list(
                    Student.objects.for_school(school).filter(
                        nom__iexact=nom, prenom__iexact=prenom,
                    )[:2]
                )
                if len(matches) == 1:
                    existing = matches[0]
                    matricule = existing.matricule

            if existing:
                if maj_existants:
                    new_classe = data.get('classe')
                    if (
                        new_classe
                        and new_classe.pk != getattr(existing.classe, 'pk', None)
                        and new_classe.is_at_capacity(exclude_student_id=existing.pk)
                    ):
                        results['errors'].append({
                            'ligne': ligne,
                            'error': (
                                f"Limite d'effectif atteinte pour {new_classe.nom} "
                                f"({new_classe.effectif_max})."
                            ),
                        })
                        continue
                    for k, v in data.items():
                        if v not in (None, ''):
                            setattr(existing, k, v)
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                if classe_obj and classe_obj.is_at_capacity():
                    results['errors'].append({
                        'ligne': ligne,
                        'error': (
                            f"Limite d'effectif atteinte pour {classe_obj.nom} "
                            f"({classe_obj.effectif_max})."
                        ),
                    })
                    continue
                if not matricule:
                    matricule = generate_next_student_matricule(school)
                Student.objects.create(school=school, matricule=matricule, **data)
                results['created'] += 1

        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        f"[Import] {results['created']} créés, {results['updated']} mis à jour, "
        f"{results['skipped']} ignorés, {len(results['errors'])} erreurs | {school.name}"
    )
    return results


def _parse_sexe(value):
    from core.excel_utils import clean_cell
    v = clean_cell(value).upper()
    if v in ['M', 'MASCULIN', 'GARCON', 'GARÇON', 'G', 'MALE', 'BOY']:
        return 'M'
    if v in ['F', 'FEMININ', 'FÉMININ', 'FILLE', 'FEMALE', 'GIRL']:
        return 'F'
    return 'M'


def _parse_date(value):
    from core.excel_utils import clean_cell
    s = clean_cell(value)
    if not s:
        return None
    for fmt in ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d.%m.%Y', '%m/%d/%Y']:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


# ─────────────────────────────────────────────
# Export élèves (Excel / PDF / Word)
# ─────────────────────────────────────────────
def _payment_status_label(student, en=False):
    from schools.document_i18n import payment_status_export_label
    return payment_status_export_label(
        getattr(student, '_export_payment_status', None),
        en=en,
        is_debtor=bool(getattr(student, '_export_is_debtor', False)),
    )


def _student_export_row(student, en=False):
    return [
        student.matricule or '',
        student.nom or '',
        student.prenom or '',
        student.get_sexe_display() if student.sexe else '',
        str(student.date_naissance) if student.date_naissance else '',
        student.lieu_naissance or '',
        student.nationalite or '',
        student.classe.nom if student.classe else '',
        student.get_status_display() if student.status else '',
        _payment_status_label(student, en=en),
        student.nom_parent or '',
        student.phone_parent or '',
        student.email_parent or '',
    ]


def export_students_to_excel(students_qs, school=None, request=None):
    """Exporte une liste d'élèves vers un fichier Excel formaté."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from schools.document_i18n import is_document_english, is_ui_english, student_list_labels

    if request is not None:
        en = is_ui_english(request)
    elif school is not None:
        en = is_document_english(school)
    else:
        en = False
    labels = student_list_labels(en)
    headers = labels['headers']

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = labels['sheet']

    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    from core.security import sanitize_excel_value

    for row, student in enumerate(students_qs, 2):
        for col, value in enumerate(_student_export_row(student, en=en), 1):
            ws.cell(row=row, column=col, value=sanitize_excel_value(value))

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def export_students_to_pdf(students_qs, school_name='', school=None, payment_filter=None, request=None):
    """Exporte la liste des élèves en PDF (tableau paysage)."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ExportTitle',
        parent=styles['Heading1'],
        fontSize=14,
        alignment=TA_CENTER,
        spaceAfter=8,
    )
    subtitle_style = ParagraphStyle(
        'ExportSub',
        parent=styles['Normal'],
        fontSize=9,
        alignment=TA_CENTER,
        textColor=colors.grey,
        spaceAfter=12,
    )

    story = []
    from schools.document_i18n import is_document_english, is_ui_english, student_list_labels
    if request is not None:
        en = is_ui_english(request)
    elif school is not None:
        en = is_document_english(school)
    else:
        en = False
    labels = student_list_labels(en)
    # Matricule, Nom, Prénom, Sexe, Classe, Statut dossier, Scolarité
    header_idx = [0, 1, 2, 3, 7, 8, 9]
    headers = [labels['headers'][i] for i in header_idx]
    data = [headers]
    for student in students_qs:
        row = _student_export_row(student, en=en)
        data.append([row[i] for i in header_idx])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1B4FD8')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))

    title = labels['title']
    if payment_filter:
        from schools.document_i18n import student_payment_filter_title
        ft = student_payment_filter_title(payment_filter, en=en)
        if ft:
            title = f"{labels['title']} — {ft}"

    if school is not None:
        from schools.document_branding import append_school_header
        append_school_header(story, school, title_style, subtitle_style, logo_mm=18)
        story.append(Paragraph(title, subtitle_style))
    else:
        story.extend([
            Paragraph(school_name or 'EduCore', title_style),
            Paragraph(title, subtitle_style),
        ])
    story.append(table)
    doc.build(story)
    return buffer.getvalue()


def export_students_to_word(students_qs, school_name='', school=None, request=None):
    """Exporte la liste des élèves en document Word (.docx)."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor
    from schools.document_i18n import is_document_english, is_ui_english, student_list_labels

    if request is not None:
        en = is_ui_english(request)
    elif school is not None:
        en = is_document_english(school)
    else:
        en = False
    labels = student_list_labels(en)
    headers = labels['headers']

    document = Document()
    title = document.add_heading(school_name or 'EduCore', level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = document.add_paragraph(labels['title'])
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    table = document.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    header_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        header_cells[i].text = header
        for paragraph in header_cells[i].paragraphs:
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x1B, 0x4F, 0xD8)

    for student in students_qs:
        row = table.add_row().cells
        for i, value in enumerate(_student_export_row(student, en=en)):
            row[i].text = str(value)
            for paragraph in row[i].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(8)

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# ─────────────────────────────────────────────
# Génération Bulletin PDF
# ─────────────────────────────────────────────
def generate_bulletin_pdf(bulletin, lang=None):
    """Génère un bulletin scolaire PDF complet. Retourne les bytes du PDF."""
    from students.bulletin_pdf import generate_bulletin_pdf as _generate
    return _generate(bulletin, lang=lang)


def sync_bulletin_absences(bulletin):
    """
    Remplit les compteurs d'heures d'absences / retards depuis le module attendance
    pour la fenêtre de la période (si dates renseignées).
    Cumule les heures manquées toutes matières confondues (somme de `heures`).
    Pour trimestre / annuel : union des fenêtres des séquences enfants.
    """
    from django.db.models import Count, Q, Sum
    from attendance.models import Attendance
    from students.period_structure import all_sequences, sequences_for_trimestre

    periode = bulletin.periode
    qs = Attendance.objects.for_school(bulletin.school).filter(student=bulletin.student)

    date_debut = periode.date_debut
    date_fin = periode.date_fin

    if periode.type_periode == 'trimestre':
        seq_a, seq_b = sequences_for_trimestre(bulletin.school, periode)
        starts = [p.date_debut for p in (seq_a, seq_b) if p and p.date_debut]
        ends = [p.date_fin for p in (seq_a, seq_b) if p and p.date_fin]
        if starts:
            date_debut = min(starts)
        if ends:
            date_fin = max(ends)
    elif periode.type_periode == 'annuel':
        seqs = all_sequences(bulletin.school, periode.annee_scolaire)
        starts = [p.date_debut for p in seqs if p.date_debut]
        ends = [p.date_fin for p in seqs if p.date_fin]
        if starts:
            date_debut = min(starts)
        if ends:
            date_fin = max(ends)

    if date_debut:
        qs = qs.filter(date__gte=date_debut)
    if date_fin:
        qs = qs.filter(date__lte=date_fin)

    counts = qs.aggregate(
        justifiees=Sum('heures', filter=Q(status='excused')),
        injustifiees=Sum('heures', filter=Q(status='absent')),
        retards=Count('id', filter=Q(status='late')),
    )
    bulletin.absences_justifiees = counts['justifiees'] or 0
    bulletin.absences_injustifiees = counts['injustifiees'] or 0
    bulletin.retards = counts['retards'] or 0
    bulletin.save(update_fields=['absences_justifiees', 'absences_injustifiees', 'retards'])
    return bulletin


# ─────────────────────────────────────────────
# Signature électronique bulletin
# ─────────────────────────────────────────────
def signer_bulletin(bulletin, directeur):
    """
    Appose une signature électronique SHA-256 sur un bulletin.
    Basée sur le contenu : matricule + période + moyenne + notes + directeur + timestamp.
    """
    from django.utils import timezone
    from students.models import Note

    notes = Note.objects.for_school(bulletin.school).filter(
        student=bulletin.student, periode=bulletin.periode
    ).values_list('note', flat=True)

    contenu = (
        f"{bulletin.student.matricule}|"
        f"{bulletin.periode.id}|"
        f"{bulletin.moyenne_generale}|"
        f"{','.join(str(n) for n in notes)}|"
        f"{directeur.id}|"
        f"{timezone.now().isoformat()}"
    )
    sig_hash = hashlib.sha256(contenu.encode('utf-8')).hexdigest()

    bulletin.signe_par      = directeur
    bulletin.signature_date = timezone.now()
    bulletin.signature_hash = sig_hash
    bulletin.save(update_fields=['signe_par', 'signature_date', 'signature_hash'])

    return sig_hash


# ─────────────────────────────────────────────
# Template Excel (aide à l'import)
# ─────────────────────────────────────────────
def generate_excel_template():
    """Génère un fichier Excel template avec les colonnes attendues."""
    from core.excel_utils import generate_excel_template as _gen

    headers = [
        'Matricule', 'Nom', 'Prenom', 'Sexe', 'Date naissance', 'Lieu naissance',
        'Nationalite', 'Classe', 'Nom parent', 'Telephone parent', 'Email parent',
        'Profession parent',
    ]
    sample = [
        '2026-001', 'DUPONT', 'Jean',
        'M', '15/03/2008', 'Yaoundé', 'Camerounaise',
        'Tle A', 'DUPONT Pierre', '699000001', 'parent@email.cm', 'Commerçant',
    ]
    instructions = [
        '• Matricule (optionnel) — si vide, attribution automatique (ex. 2026-042)',
        '• Nom* / Prenom* — obligatoires',
        '• Sexe — M ou F',
        '• Date naissance — JJ/MM/AAAA',
        '• Classe — nom exact de la classe (ex. Tle A)',
    ]
    return _gen(
        headers,
        sample,
        sheet_title='Eleves',
        instructions=instructions,
        filename_hint='template_import_eleves.xlsx',
    )
