"""Export Excel / PDF / Word des résumés comptables."""
from __future__ import annotations

import io
from decimal import Decimal


def _money(v) -> str:
    try:
        n = Decimal(v or 0)
    except Exception:
        n = Decimal(0)
    return f'{n:,.0f}'.replace(',', ' ')


def _breakdown_rows(summary: dict) -> list[tuple[str, str]]:
    br = summary.get('breakdown') or {}
    rows = []
    mapping = [
        ('fees_and_sales', 'Frais & ventes'),
        ('payroll', 'Paie'),
        ('subscriptions', 'Abonnements'),
        ('manual_income', 'Saisies manuelles (entrées)'),
        ('manual_expense', 'Saisies manuelles (sorties)'),
    ]
    for key, label in mapping:
        if key in br:
            rows.append((label, f"{_money(br[key])} FCFA"))
    return rows


def export_accounting_excel(summary: dict, entries, *, title: str) -> bytes:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Comptabilité'
    header_fill = PatternFill('solid', fgColor='1B4FD8')
    header_font = Font(color='FFFFFF', bold=True)

    ws['A1'] = title
    ws['A1'].font = Font(bold=True, size=14)
    ws['A3'] = 'Entrées'
    ws['B3'] = _money(summary.get('income'))
    ws['A4'] = 'Sorties'
    ws['B4'] = _money(summary.get('expense'))
    ws['A5'] = 'Bénéfice'
    ws['B5'] = _money(summary.get('profit'))

    row = 7
    br_rows = _breakdown_rows(summary)
    if br_rows:
        ws.cell(row, 1, 'Détail').font = Font(bold=True)
        row += 1
        for label, value in br_rows:
            ws.cell(row, 1, label)
            ws.cell(row, 2, value)
            row += 1
        row += 1

    headers = ['Date', 'Type', 'Libellé', 'Catégorie', 'Montant', 'Notes']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row, col, h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
    row += 1

    for e in entries:
        ws.cell(row, 1, e.entry_date.isoformat() if e.entry_date else '')
        ws.cell(row, 2, e.get_kind_display())
        ws.cell(row, 3, e.label)
        ws.cell(row, 4, e.category or '')
        ws.cell(row, 5, float(e.amount))
        ws.cell(row, 6, e.notes or '')
        row += 1

    for col in ws.columns:
        letter = col[0].column_letter
        ws.column_dimensions[letter].width = 18

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_accounting_pdf(summary: dict, entries, *, title: str, school=None) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from schools.document_branding import append_school_header

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('AccTitle', parent=styles['Heading1'], fontSize=14, alignment=TA_CENTER)
    sub_style = ParagraphStyle('AccSub', parent=styles['Normal'], fontSize=9, alignment=TA_CENTER, textColor=colors.grey)

    story = []
    if school is not None:
        append_school_header(story, school, title_style, sub_style, logo_mm=18)
    story.append(Paragraph(title, title_style))
    story.append(Spacer(1, 6 * mm))

    summary_data = [
        ['Entrées', f"{_money(summary.get('income'))} FCFA"],
        ['Sorties', f"{_money(summary.get('expense'))} FCFA"],
        ['Bénéfice', f"{_money(summary.get('profit'))} FCFA"],
    ]
    for label, value in _breakdown_rows(summary):
        summary_data.append([label, value])

    t = Table(summary_data, colWidths=[70 * mm, 70 * mm])
    t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.grey),
        ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#EFF6FF')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph('Écritures manuelles', sub_style))
    story.append(Spacer(1, 3 * mm))

    rows = [['Date', 'Type', 'Libellé', 'Montant']]
    for e in entries[:200]:
        rows.append([
            e.entry_date.isoformat() if e.entry_date else '',
            e.get_kind_display(),
            (e.label or '')[:40],
            f"{_money(e.amount)} FCFA",
        ])
    if len(rows) == 1:
        rows.append(['—', '—', 'Aucune saisie manuelle', '—'])
    table = Table(rows, repeatRows=1, colWidths=[28 * mm, 28 * mm, 70 * mm, 40 * mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1B4FD8')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#CBD5E1')),
    ]))
    story.append(table)
    doc.build(story)
    return buffer.getvalue()


def export_accounting_word(summary: dict, entries, *, title: str, school=None) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt

    document = Document()
    if school is not None and getattr(school, 'logo', None):
        try:
            p = document.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(school.logo.path, width=Inches(0.8))
        except Exception:
            pass
    h = document.add_heading(title, level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_paragraph(f"Entrées : {_money(summary.get('income'))} FCFA")
    document.add_paragraph(f"Sorties : {_money(summary.get('expense'))} FCFA")
    document.add_paragraph(f"Bénéfice : {_money(summary.get('profit'))} FCFA")
    for label, value in _breakdown_rows(summary):
        document.add_paragraph(f"{label} : {value}")

    document.add_heading('Écritures manuelles', level=2)
    table = document.add_table(rows=1, cols=5)
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    for i, name in enumerate(['Date', 'Type', 'Libellé', 'Catégorie', 'Montant']):
        hdr[i].text = name
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(9)

    for e in entries[:300]:
        row = table.add_row().cells
        row[0].text = e.entry_date.isoformat() if e.entry_date else ''
        row[1].text = e.get_kind_display()
        row[2].text = e.label or ''
        row[3].text = e.category or ''
        row[4].text = f"{_money(e.amount)} FCFA"

    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()
