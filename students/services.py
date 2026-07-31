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
# Colonnes import Excel
# ─────────────────────────────────────────────
COLONNES_REQUISES    = ['matricule', 'nom', 'prenom']
COLONNES_OPTIONNELLES = [
    'sexe', 'date_naissance', 'lieu_naissance', 'nationalite',
    'classe', 'nom_parent', 'phone_parent', 'email_parent', 'profession_parent',
]
EXPORT_HEADERS = [
    'Matricule', 'Nom', 'Prénom', 'Sexe', 'Date naissance',
    'Lieu naissance', 'Nationalité', 'Classe', 'Statut',
    'Nom parent', 'Téléphone parent', 'Email parent',
]


# ─────────────────────────────────────────────
# Import Excel
# ─────────────────────────────────────────────
def import_students_from_file(fichier, school, classe=None,
                               annee_scolaire='2025-2026', maj_existants=False):
    """
    Importe des élèves depuis un fichier Excel (.xlsx / .xls).
    Retourne un dict de résultats détaillés.
    """
    import pandas as pd
    from students.models import Student, Classe

    ext = fichier.name.split('.')[-1].lower()
    if ext not in ('xlsx', 'xls'):
        return {
            "success": False,
            "error": "Format non supporté. Utilisez un fichier Excel (.xlsx ou .xls).",
        }
    try:
        df = pd.read_excel(fichier, dtype=str)
    except Exception as e:
        return {"success": False, "error": f"Impossible de lire le fichier : {e}"}

    # Normaliser les colonnes
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]

    # Vérifier les colonnes requises
    manquantes = [c for c in COLONNES_REQUISES if c not in df.columns]
    if manquantes:
        return {
            "success": False,
            "error": f"Colonnes manquantes : {', '.join(manquantes)}",
            "colonnes_requises":  COLONNES_REQUISES,
            "colonnes_detectees": list(df.columns),
        }

    results = {"success": True, "total": len(df), "created": 0, "updated": 0, "errors": [], "skipped": 0}

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            matricule = str(row.get('matricule', '')).strip()
            nom       = str(row.get('nom', '')).strip().upper()
            prenom    = str(row.get('prenom', '')).strip().title()

            # Nettoyer les valeurs pandas vides ('nan', 'NaN', 'None')
            matricule = '' if matricule.lower() in ('nan', 'none', 'nat') else matricule
            nom       = '' if nom.lower() in ('NAN', 'NONE', 'NAT') else nom
            prenom    = '' if prenom.lower() in ('nan', 'none', 'nat') else prenom

            if not matricule or not nom or not prenom:
                results['errors'].append({"ligne": ligne, "error": "Matricule, nom ou prénom manquant."})
                continue

            # Classe depuis le fichier ou depuis le paramètre
            classe_obj = classe
            if 'classe' in df.columns and row.get('classe') and str(row['classe']).strip() not in ['', 'nan']:
                try:
                    classe_obj = Classe.objects.for_school(school).get(nom__iexact=str(row['classe']).strip())
                except Classe.DoesNotExist:
                    pass

            data = {
                'nom':              nom,
                'prenom':           prenom,
                'sexe':             _parse_sexe(row.get('sexe', '')),
                'date_naissance':   _parse_date(row.get('date_naissance', '')),
                'lieu_naissance':   str(row.get('lieu_naissance', '')).strip(),
                'nationalite':      str(row.get('nationalite', 'Camerounaise')).strip() or 'Camerounaise',
                'classe':           classe_obj,
                'annee_scolaire':   annee_scolaire,
                'nom_parent':       str(row.get('nom_parent', '')).strip(),
                'phone_parent':     str(row.get('phone_parent', '')).strip(),
                'email_parent':     str(row.get('email_parent', '')).strip(),
                'profession_parent': str(row.get('profession_parent', '')).strip(),
            }

            existing = Student.objects.for_school(school).filter(matricule=matricule).first()
            if existing:
                if maj_existants:
                    for k, v in data.items():
                        if v:
                            setattr(existing, k, v)
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                Student.objects.create(school=school, matricule=matricule, **data)
                results['created'] += 1

        except Exception as e:
            results['errors'].append({"ligne": ligne, "error": str(e)})

    logger.info(
        f"[Import] {results['created']} créés, {results['updated']} mis à jour, "
        f"{results['skipped']} ignorés, {len(results['errors'])} erreurs | {school.name}"
    )
    return results


def _parse_sexe(value):
    v = str(value).strip().upper()
    if v in ['M', 'MASCULIN', 'GARCON', 'G']: return 'M'
    if v in ['F', 'FEMININ', 'FILLE']:         return 'F'
    return 'M'


def _parse_date(value):
    if not value or str(value).strip() in ['', 'nan', 'NaT', 'None']:
        return None
    for fmt in ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d.%m.%Y']:
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            continue
    return None


# ─────────────────────────────────────────────
# Export élèves (Excel / PDF / Word)
# ─────────────────────────────────────────────
def _student_export_row(student):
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
        student.nom_parent or '',
        student.phone_parent or '',
        student.email_parent or '',
    ]


def export_students_to_excel(students_qs):
    """Exporte une liste d'élèves vers un fichier Excel formaté."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Élèves"

    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    for col, header in enumerate(EXPORT_HEADERS, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    for row, student in enumerate(students_qs, 2):
        for col, value in enumerate(_student_export_row(student), 1):
            ws.cell(row=row, column=col, value=value)

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def export_students_to_pdf(students_qs, school_name=''):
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

    headers = EXPORT_HEADERS[:9]  # keep PDF readable
    data = [headers]
    for student in students_qs:
        data.append(_student_export_row(student)[:9])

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

    story = [
        Paragraph(school_name or 'EduCore', title_style),
        Paragraph('Liste des élèves', subtitle_style),
        table,
    ]
    doc.build(story)
    return buffer.getvalue()


def export_students_to_word(students_qs, school_name=''):
    """Exporte la liste des élèves en document Word (.docx)."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor

    document = Document()
    title = document.add_heading(school_name or 'EduCore', level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = document.add_paragraph('Liste des élèves')
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    table = document.add_table(rows=1, cols=len(EXPORT_HEADERS))
    table.style = 'Table Grid'
    header_cells = table.rows[0].cells
    for i, header in enumerate(EXPORT_HEADERS):
        header_cells[i].text = header
        for paragraph in header_cells[i].paragraphs:
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x1B, 0x4F, 0xD8)

    for student in students_qs:
        row = table.add_row().cells
        for i, value in enumerate(_student_export_row(student)):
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
def generate_bulletin_pdf(bulletin):
    """Génère un bulletin scolaire PDF complet. Retourne les bytes du PDF."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from students.models import Note

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
          rightMargin=15*mm, leftMargin=15*mm,
          topMargin=10*mm, bottomMargin=10*mm)

    styles = getSampleStyleSheet()
    content = []

    # ── Styles ────────────────────────────────
    title_s = ParagraphStyle('T', parent=styles['Heading1'], fontSize=13,
               textColor=colors.HexColor('#1B4FD8'), alignment=TA_CENTER, spaceAfter=2*mm)
    sub_s   = ParagraphStyle('S', parent=styles['Normal'], fontSize=9,
               textColor=colors.HexColor('#64748B'), alignment=TA_CENTER, spaceAfter=2*mm)
    label_s = ParagraphStyle('L', parent=styles['Normal'], fontSize=8,
               textColor=colors.HexColor('#64748B'))
    value_s = ParagraphStyle('V', parent=styles['Normal'], fontSize=9, fontName='Helvetica-Bold')
    small_s = ParagraphStyle('Sm', parent=styles['Normal'], fontSize=7,
               textColor=colors.HexColor('#94A3B8'), alignment=TA_CENTER)

    school  = bulletin.school
    student = bulletin.student
    periode = bulletin.periode

    # ── En-tête ──────────────────────────────
    if school.logo:
        from reportlab.platypus import Image
        try:
            logo_img = Image(school.logo.path, width=20*mm, height=20*mm, kind='proportional')
            logo_img.hAlign = 'CENTER'
            content.append(logo_img)
            content.append(Spacer(1, 2*mm))
        except Exception:
            pass
    content.append(Paragraph(school.name.upper(), title_s))
    if school.city:
        content.append(Paragraph(f"{school.city} • {school.phone or ''}", sub_s))
    content.append(Spacer(1, 3*mm))
    content.append(Paragraph(f"BULLETIN DE NOTES — {periode.nom.upper()}",
        ParagraphStyle('BT', parent=styles['Heading2'], fontSize=11, alignment=TA_CENTER, spaceAfter=3*mm)))
    content.append(Paragraph(f"Année scolaire : {periode.annee_scolaire}", sub_s))
    content.append(Spacer(1, 3*mm))

    # ── Infos élève ──────────────────────────
    infos = [
        [Paragraph('Nom & Prénom', label_s), Paragraph(student.nom_complet, value_s),
         Paragraph('Matricule', label_s),    Paragraph(student.matricule, value_s)],
        [Paragraph('Classe', label_s),       Paragraph(str(bulletin.classe), value_s),
         Paragraph('Sexe', label_s),         Paragraph(student.get_sexe_display(), value_s)],
    ]
    infos_t = Table(infos, colWidths=['20%', '30%', '20%', '30%'])
    infos_t.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#E2E8F0')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#F8FAFC')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#F8FAFC')),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    content.append(infos_t)
    content.append(Spacer(1, 4*mm))

    # ── Tableau des notes ────────────────────
    notes = Note.objects.for_school(school).filter(
        student=student, periode=periode
    ).select_related('matiere').order_by('matiere__nom')

    header_row = [
        Paragraph('Matière', value_s), Paragraph('Coef', value_s),
        Paragraph('Note/20', value_s), Paragraph('Moy Pondérée', value_s),
        Paragraph('Appréciation', value_s),
    ]
    note_rows = [header_row]
    for n in notes:
        note_rows.append([
            Paragraph(n.matiere.nom, styles['Normal']),
            Paragraph(str(n.matiere.coefficient), styles['Normal']),
            Paragraph(f"{n.note_sur_20:.2f}", styles['Normal']),
            Paragraph(f"{n.note_ponderee:.2f}", styles['Normal']),
            Paragraph(n.appreciation or '', styles['Normal']),
        ])

    notes_t = Table(note_rows, colWidths=['35%', '10%', '15%', '15%', '25%'])
    notes_t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B4FD8')),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#E2E8F0')),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    content.append(notes_t)
    content.append(Spacer(1, 4*mm))

    # ── Résumé ────────────────────────────────
    moy = bulletin.moyenne_generale
    resume_data = [
        [Paragraph('Moyenne générale', value_s),
         Paragraph(f"{moy:.2f}/20" if moy else 'N/A', value_s),
         Paragraph('Mention', value_s),
         Paragraph(bulletin.mention or 'N/A', value_s)],
        [Paragraph('Rang', value_s),
         Paragraph(f"{bulletin.rang}/{bulletin.effectif_classe}" if bulletin.rang else 'N/A', value_s),
         Paragraph('Absences', value_s),
         Paragraph(f"{bulletin.absences_justifiees}J / {bulletin.absences_injustifiees}I", value_s)],
    ]
    resume_t = Table(resume_data, colWidths=['25%', '25%', '25%', '25%'])
    resume_t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EEF2FF')),
        ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#C7D2FE')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    content.append(resume_t)
    content.append(Spacer(1, 4*mm))

    # ── Appréciation ──────────────────────────
    if bulletin.appreciation_generale:
        content.append(Paragraph(f"Appréciation : {bulletin.appreciation_generale}", styles['Normal']))
        content.append(Spacer(1, 3*mm))

    # ── Signature ─────────────────────────────
    if bulletin.signe_par and bulletin.signature_date:
        sig_text = (
            f"Signé électroniquement par {bulletin.signe_par.get_full_name()} "
            f"le {bulletin.signature_date.strftime('%d/%m/%Y à %H:%M')} — "
            f"Hash : {bulletin.signature_hash[:32]}..."
        )
        content.append(Paragraph(sig_text, small_s))
    else:
        sig_data = [[
            Paragraph('Signature du Directeur', label_s),
            Paragraph('Signature du Parent/Tuteur', label_s),
        ]]
        sig_t = Table(sig_data, colWidths=['50%', '50%'])
        sig_t.setStyle(TableStyle([
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('PADDING', (0,0), (-1,-1), 20),
        ]))
        content.append(sig_t)

    doc.build(content)
    return buffer.getvalue()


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
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Import"

    headers = COLONNES_REQUISES + COLONNES_OPTIONNELLES
    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    sample = [
        '2026-001', 'DUPONT', 'Jean',
        'M', '15/03/2008', 'Yaoundé', 'Camerounaise',
        'Tle A', 'DUPONT Pierre', '699000001', 'parent@email.cm', 'Commerçant',
    ]
    for col, value in enumerate(sample, 1):
        ws.cell(row=2, column=col, value=value)

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
