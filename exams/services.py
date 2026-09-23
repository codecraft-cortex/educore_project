"""
EduCore – Services Examens & Emploi du temps
"""
import io
import logging
logger = logging.getLogger('educore')


def generate_convocation_pdf(epreuve, student):
    from reportlab.lib.pagesizes import A5
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from schools.document_i18n import convocation_labels, is_document_english

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A5, rightMargin=15*mm, leftMargin=15*mm, topMargin=10*mm, bottomMargin=10*mm)
    styles = getSampleStyleSheet()
    content = []

    title_s = ParagraphStyle('T', parent=styles['Heading1'], fontSize=13, textColor=colors.HexColor('#1B4FD8'), alignment=TA_CENTER, spaceAfter=2*mm)
    sub_s   = ParagraphStyle('S', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#64748B'), alignment=TA_CENTER, spaceAfter=3*mm)
    label_s = ParagraphStyle('L', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#64748B'))
    value_s = ParagraphStyle('V', parent=styles['Normal'], fontSize=9, fontName='Helvetica-Bold')

    school = epreuve.school
    L = convocation_labels(is_document_english(school, student))
    from schools.document_branding import append_school_header
    append_school_header(content, school, title_s, sub_s, logo_mm=20)
    content.append(Paragraph(L['title'], ParagraphStyle('CT', parent=styles['Heading2'], fontSize=12, alignment=TA_CENTER, spaceAfter=3*mm)))
    content.append(Paragraph(L['session'].format(name=epreuve.session.nom), sub_s))
    content.append(Spacer(1, 3*mm))

    infos_eleve = [
        [Paragraph(L['full_name'], label_s), Paragraph(student.nom_complet, value_s)],
        [Paragraph(L['matricule'], label_s),    Paragraph(student.matricule, value_s)],
        [Paragraph(L['class'], label_s),       Paragraph(str(student.classe or 'N/A'), value_s)],
    ]
    t_eleve = Table(infos_eleve, colWidths=['35%', '65%'])
    t_eleve.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.3,colors.HexColor('#E2E8F0')),('BACKGROUND',(0,0),(0,-1),colors.HexColor('#F8FAFC')),('PADDING',(0,0),(-1,-1),5)]))
    content.append(t_eleve)
    content.append(Spacer(1, 4*mm))

    salle_nom = epreuve.salle.nom if epreuve.salle else L['room_tba']
    infos_ep = [
        [Paragraph(L['subject'], label_s),  Paragraph(epreuve.matiere.nom, value_s)],
        [Paragraph(L['date'], label_s),     Paragraph(epreuve.date.strftime('%d/%m/%Y'), value_s)],
        [Paragraph(L['time'], label_s),    Paragraph(f"{epreuve.heure_debut.strftime('%H:%M')} → {epreuve.heure_fin.strftime('%H:%M')} ({epreuve.duree_minutes} min)", value_s)],
        [Paragraph(L['room'], label_s),    Paragraph(salle_nom, value_s)],
        [Paragraph(L['coef'], label_s), Paragraph(str(epreuve.coefficient), value_s)],
    ]
    t_ep = Table(infos_ep, colWidths=['35%', '65%'])
    t_ep.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.3,colors.HexColor('#E2E8F0')),('BACKGROUND',(0,0),(0,-1),colors.HexColor('#EEF2FF')),('PADDING',(0,0),(-1,-1),5)]))
    content.append(t_ep)
    content.append(Spacer(1, 5*mm))

    for c in L['rules']:
        content.append(Paragraph(c, ParagraphStyle('C', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#475569'), spaceAfter=1*mm)))

    doc.build(content)
    return buffer.getvalue()


def check_all_conflicts(school):
    from .models import EmploiDuTemps, Epreuve
    conflicts = {"emploi_du_temps": [], "examens": []}

    for edt in EmploiDuTemps.objects.for_school(school).filter(is_active=True):
        c = edt.check_conflicts()
        if c:
            conflicts["emploi_du_temps"].append({"creneau": str(edt), "conflicts": c})

    for ep in Epreuve.objects.for_school(school).filter(session__is_active=True):
        c = ep.check_conflicts()
        if c:
            conflicts["examens"].append({"epreuve": str(ep), "conflicts": c})

    total = len(conflicts["emploi_du_temps"]) + len(conflicts["examens"])
    return {"total_conflicts": total, "has_conflicts": total > 0, "conflicts": conflicts}


def _emploi_du_temps_classe(school, classe_id):
    if not classe_id:
        return None
    from students.models import Classe
    try:
        return (
            Classe.objects.for_school(school)
            .select_related('catalog_level', 'niveau', 'niveau__catalog_level')
            .get(pk=classe_id)
        )
    except Classe.DoesNotExist:
        return None


def _emploi_du_temps_grid(school, annee_scolaire, classe_id=None):
    """Construit la grille EDT : (jours, horaires, cells[row][col])."""
    from .models import EmploiDuTemps
    from schools.document_i18n import edt_labels, is_document_english

    classe = _emploi_du_temps_classe(school, classe_id)
    L = edt_labels(is_document_english(school, classe=classe))
    jours = L['days']
    qs = EmploiDuTemps.objects.for_school(school).filter(
        annee_scolaire=annee_scolaire, is_active=True,
    ).select_related('matiere', 'classe', 'salle')
    if classe_id:
        qs = qs.filter(classe_id=classe_id)

    slots = list(qs)
    horaires = sorted({
        (edt.heure_debut.strftime('%H:%M'), edt.heure_fin.strftime('%H:%M'))
        for edt in slots
    })

    by_key = {}
    for edt in slots:
        key = (
            edt.jour,
            edt.heure_debut.strftime('%H:%M'),
            edt.heure_fin.strftime('%H:%M'),
        )
        by_key[key] = edt

    cells = []
    for debut, fin in horaires:
        row = []
        for jour_idx in range(6):
            edt = by_key.get((jour_idx, debut, fin))
            if not edt:
                row.append('')
                continue
            parts = [edt.matiere.nom, edt.classe.nom]
            if edt.salle_id:
                parts.append(f"({edt.salle.nom})")
            row.append('\n'.join(parts))
        cells.append(((debut, fin), row))

    return jours, cells


def export_emploi_du_temps_excel(school, annee_scolaire, classe_id=None):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    jours, cells = _emploi_du_temps_grid(school, annee_scolaire, classe_id)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Emploi du temps"

    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)
    center = Alignment(horizontal='center', vertical='center', wrap_text=True)
    thin = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin'),
    )

    ws.column_dimensions['A'].width = 12
    for col, jour in enumerate(jours, 2):
        cell = ws.cell(row=1, column=col, value=jour)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center
        ws.column_dimensions[chr(64 + col)].width = 20

    for row_idx, ((debut, fin), values) in enumerate(cells, 2):
        ws.cell(row=row_idx, column=1, value=f"{debut} - {fin}").alignment = center
        ws.row_dimensions[row_idx].height = 40
        for col, contenu in enumerate(values, 2):
            cell = ws.cell(row=row_idx, column=col, value=contenu)
            cell.alignment = center
            cell.border = thin
            if contenu:
                cell.fill = PatternFill(start_color='EEF2FF', end_color='EEF2FF', fill_type='solid')

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def export_emploi_du_temps_pdf(school, annee_scolaire, classe_id=None):
    """PDF emploi du temps A4 paysage (moitié gauche + découpe, 2 / feuille)."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

    from core.pdf_formats import (
        RECEIPT_CONTENT_WIDTH,
        RECEIPT_MARGINS,
        RECEIPT_PAGE,
        draw_receipt_cut_guide,
    )

    jours, cells = _emploi_du_temps_grid(school, annee_scolaire, classe_id)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=RECEIPT_PAGE,
        **RECEIPT_MARGINS,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'EdtTitle', parent=styles['Heading1'], fontSize=11,
        alignment=TA_CENTER, spaceAfter=3,
    )
    sub_style = ParagraphStyle(
        'EdtSub', parent=styles['Normal'], fontSize=7,
        alignment=TA_CENTER, textColor=colors.grey, spaceAfter=4,
    )
    cell_style = ParagraphStyle(
        'EdtCell', parent=styles['Normal'], fontSize=5.5, alignment=TA_CENTER, leading=7,
    )

    from schools.document_i18n import edt_labels, is_document_english
    classe = _emploi_du_temps_classe(school, classe_id)
    L = edt_labels(is_document_english(school, classe=classe))

    data = [[L['time']] + jours]
    for (debut, fin), values in cells:
        data.append([
            f"{debut}-{fin}",
            *[Paragraph(v.replace('\n', '<br/>'), cell_style) if v else '' for v in values],
        ])

    if len(data) == 1:
        data.append(['—'] + [''] * 6)

    # 7 colonnes dans ~132 mm utiles
    time_w = 16 * mm
    day_w = (RECEIPT_CONTENT_WIDTH - time_w) / 6
    table = Table(data, repeatRows=1, colWidths=[time_w] + [day_w] * 6)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1B4FD8')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 6),
        ('FONTSIZE', (0, 1), (-1, -1), 5.5),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#CBD5E1')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('LEFTPADDING', (0, 0), (-1, -1), 1),
        ('RIGHTPADDING', (0, 0), (-1, -1), 1),
    ]))

    from schools.document_branding import append_school_header
    story = []
    append_school_header(story, school, title_style, sub_style, logo_mm=12)
    story.append(Paragraph(L['title'].format(year=annee_scolaire), sub_style))
    story.append(table)
    doc.build(story, onFirstPage=draw_receipt_cut_guide, onLaterPages=draw_receipt_cut_guide)
    return buffer.getvalue()


def export_emploi_du_temps_word(school, annee_scolaire, classe_id=None):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor
    from schools.document_i18n import edt_labels, is_document_english

    jours, cells = _emploi_du_temps_grid(school, annee_scolaire, classe_id)
    classe = _emploi_du_temps_classe(school, classe_id)
    L = edt_labels(is_document_english(school, classe=classe))

    document = Document()

    logo = getattr(school, 'logo', None)
    if logo:
        try:
            p = document.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run()
            run.add_picture(logo.path, width=Inches(0.85))
        except Exception:
            pass

    title = document.add_heading(school.name or 'EduCore', level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = document.add_paragraph(L['title'].format(year=annee_scolaire))
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    table = document.add_table(rows=1, cols=7)
    table.style = 'Table Grid'
    headers = [L['time']] + jours
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x1B, 0x4F, 0xD8)

    for (debut, fin), values in cells:
        row = table.add_row().cells
        row[0].text = f"{debut} - {fin}"
        for i, value in enumerate(values):
            row[i + 1].text = value.replace('\n', ' · ') if value else ''
            for paragraph in row[i + 1].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(8)

    if not cells:
        row = table.add_row().cells
        row[0].text = '—'

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
