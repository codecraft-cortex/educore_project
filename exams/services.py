"""
Gescole – Services Examens & Emploi du temps
"""
import io
import logging
logger = logging.getLogger('gescole')


def generate_convocation_pdf(epreuve, student):
    from reportlab.lib.pagesizes import A5
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A5, rightMargin=15*mm, leftMargin=15*mm, topMargin=10*mm, bottomMargin=10*mm)
    styles = getSampleStyleSheet()
    content = []

    title_s = ParagraphStyle('T', parent=styles['Heading1'], fontSize=13, textColor=colors.HexColor('#1B4FD8'), alignment=TA_CENTER, spaceAfter=2*mm)
    sub_s   = ParagraphStyle('S', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#64748B'), alignment=TA_CENTER, spaceAfter=3*mm)
    label_s = ParagraphStyle('L', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#64748B'))
    value_s = ParagraphStyle('V', parent=styles['Normal'], fontSize=9, fontName='Helvetica-Bold')

    school = epreuve.school
    content.append(Paragraph(school.name.upper(), title_s))
    if school.city:
        content.append(Paragraph(f"{school.city} • {school.phone or ''}", sub_s))
    content.append(Spacer(1, 3*mm))
    content.append(Paragraph("CONVOCATION AUX EXAMENS", ParagraphStyle('CT', parent=styles['Heading2'], fontSize=12, alignment=TA_CENTER, spaceAfter=3*mm)))
    content.append(Paragraph(f"Session : {epreuve.session.nom}", sub_s))
    content.append(Spacer(1, 3*mm))

    infos_eleve = [
        [Paragraph('Nom & Prénom', label_s), Paragraph(student.nom_complet, value_s)],
        [Paragraph('Matricule', label_s),    Paragraph(student.matricule, value_s)],
        [Paragraph('Classe', label_s),       Paragraph(str(student.classe or 'N/A'), value_s)],
    ]
    t_eleve = Table(infos_eleve, colWidths=['35%', '65%'])
    t_eleve.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.3,colors.HexColor('#E2E8F0')),('BACKGROUND',(0,0),(0,-1),colors.HexColor('#F8FAFC')),('PADDING',(0,0),(-1,-1),5)]))
    content.append(t_eleve)
    content.append(Spacer(1, 4*mm))

    salle_nom = epreuve.salle.nom if epreuve.salle else 'À définir'
    infos_ep = [
        [Paragraph('Matière', label_s),  Paragraph(epreuve.matiere.nom, value_s)],
        [Paragraph('Date', label_s),     Paragraph(epreuve.date.strftime('%d/%m/%Y'), value_s)],
        [Paragraph('Heure', label_s),    Paragraph(f"{epreuve.heure_debut.strftime('%H:%M')} → {epreuve.heure_fin.strftime('%H:%M')} ({epreuve.duree_minutes} min)", value_s)],
        [Paragraph('Salle', label_s),    Paragraph(salle_nom, value_s)],
        [Paragraph('Coefficient', label_s), Paragraph(str(epreuve.coefficient), value_s)],
    ]
    t_ep = Table(infos_ep, colWidths=['35%', '65%'])
    t_ep.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.3,colors.HexColor('#E2E8F0')),('BACKGROUND',(0,0),(0,-1),colors.HexColor('#EEF2FF')),('PADDING',(0,0),(-1,-1),5)]))
    content.append(t_ep)
    content.append(Spacer(1, 5*mm))

    for c in ["• Se présenter 15 minutes avant le début de l'épreuve",
              "• Apporter cette convocation et votre carte d'élève",
              "• Les retards ne seront pas tolérés après 30 minutes",
              "• Téléphones portables interdits en salle d'examen"]:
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


def export_emploi_du_temps_excel(school, annee_scolaire, classe_id=None):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from .models import EmploiDuTemps

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Emploi du temps"
    JOURS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi']

    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)
    center = Alignment(horizontal='center', vertical='center', wrap_text=True)
    thin = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

    ws.column_dimensions['A'].width = 12
    for col, jour in enumerate(JOURS, 2):
        cell = ws.cell(row=1, column=col, value=jour)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center
        ws.column_dimensions[chr(64+col)].width = 20

    qs = EmploiDuTemps.objects.for_school(school).filter(annee_scolaire=annee_scolaire, is_active=True)
    if classe_id:
        qs = qs.filter(classe_id=classe_id)

    horaires = sorted(set((edt.heure_debut.strftime('%H:%M'), edt.heure_fin.strftime('%H:%M')) for edt in qs))

    for row, (debut, fin) in enumerate(horaires, 2):
        ws.cell(row=row, column=1, value=f"{debut} - {fin}").alignment = center
        ws.row_dimensions[row].height = 40
        for col, jour_idx in enumerate(range(6), 2):
            edt = qs.filter(jour=jour_idx, heure_debut__hour=int(debut.split(':')[0]), heure_debut__minute=int(debut.split(':')[1])).first()
            contenu = f"{edt.matiere.nom}\n{edt.classe.nom}" + (f"\n({edt.salle.nom})" if edt and edt.salle else '') if edt else ''
            cell = ws.cell(row=row, column=col, value=contenu)
            cell.alignment = center
            cell.border = thin
            if edt:
                cell.fill = PatternFill(start_color='EEF2FF', end_color='EEF2FF', fill_type='solid')

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
