"""
EduCore – Reçu PDF de fiche de paie (preuve de paiement + signatures).
Format demi-A4 paysage (2 reçus par feuille A4 paysage), comme les reçus frais.
"""
from __future__ import annotations

import io
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.pdf_formats import (
    RECEIPT_CONTENT_WIDTH,
    RECEIPT_MARGINS,
    RECEIPT_PAGE,
    draw_receipt_cut_guide,
)
from schools.document_branding import append_school_header
from schools.document_i18n import is_document_english


def _money(value) -> str:
    try:
        n = Decimal(value or 0)
    except Exception:
        n = Decimal(0)
    return f'{n:,.0f}'.replace(',', ' ') + ' FCFA'


def generate_payslip_receipt_pdf(fiche) -> bytes:
    school = fiche.school
    en = is_document_english(school)
    personnel = fiche.personnel

    if en:
        title = 'PAYSLIP RECEIPT'
        labels = {
            'employee': 'Employee',
            'period': 'Period',
            'base': 'Base salary',
            'primes': 'Bonuses',
            'indemnites': 'Allowances',
            'heures_sup': 'Overtime',
            'retenues': 'Deductions',
            'cotisations': 'Social contributions',
            'net': 'Net paid',
            'paid_at': 'Paid on',
            'method': 'Payment method',
            'sig_finance': 'Finance / Cashier signature',
            'sig_employee': 'Employee signature',
            'ack': 'I acknowledge receipt of the amount indicated above.',
            'unpaid': 'This payslip is not marked as paid yet.',
            'hourly_detail': 'Hourly breakdown (class / subject)',
            'col_subject': 'Subject',
            'col_class': 'Class',
            'col_hours': 'Hours',
            'col_rate': 'Rate',
            'col_amount': 'Amount',
            'col_total': 'Total',
        }
        months = [
            '', 'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December',
        ]
    else:
        title = 'REÇU DE FICHE DE PAIE'
        labels = {
            'employee': 'Employé(e)',
            'period': 'Période',
            'base': 'Salaire de base',
            'primes': 'Primes',
            'indemnites': 'Indemnités',
            'heures_sup': 'Heures supplémentaires',
            'retenues': 'Retenues',
            'cotisations': 'Cotisations sociales',
            'net': 'Net payé',
            'paid_at': 'Payé le',
            'method': 'Mode de paiement',
            'sig_finance': 'Signature finances / caissier',
            'sig_employee': 'Signature de l’employé(e)',
            'ack': 'Je reconnais avoir reçu le montant indiqué ci-dessus.',
            'unpaid': 'Cette fiche n’est pas encore marquée comme payée.',
            'hourly_detail': 'Détail horaire (classe / matière)',
            'col_subject': 'Matière',
            'col_class': 'Classe',
            'col_hours': 'Heures',
            'col_rate': 'Taux',
            'col_amount': 'Montant',
            'col_total': 'Total',
        }
        months = [
            '', 'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
            'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre',
        ]

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=RECEIPT_PAGE,
        **RECEIPT_MARGINS,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'PayslipTitle', parent=styles['Heading1'], fontSize=12,
        alignment=TA_CENTER, spaceAfter=3, textColor=colors.HexColor('#111827'),
    )
    sub_style = ParagraphStyle(
        'PayslipSub', parent=styles['Normal'], fontSize=8,
        alignment=TA_CENTER, textColor=colors.grey, spaceAfter=6,
    )
    body = ParagraphStyle(
        'PayslipBody', parent=styles['Normal'], fontSize=8,
        alignment=TA_LEFT, leading=11, textColor=colors.HexColor('#111827'),
    )
    detail_style = ParagraphStyle(
        'PayslipDetail', parent=styles['Normal'], fontSize=7,
        alignment=TA_LEFT, leading=9, textColor=colors.HexColor('#374151'),
    )

    story = []
    append_school_header(story, school, title_style, sub_style, logo_mm=14)
    story.append(Paragraph(title, title_style))
    story.append(Spacer(1, 2 * mm))

    month_label = months[fiche.mois] if 1 <= fiche.mois <= 12 else str(fiche.mois)
    period = f'{month_label} {fiche.annee}'
    name = getattr(personnel, 'nom_complet', None) or f'{personnel.nom} {personnel.prenom}'

    info = [
        [labels['employee'], name],
        [labels['period'], period],
        [labels['base'], _money(fiche.salaire_base)],
        [labels['primes'], _money(fiche.primes)],
        [labels['indemnites'], _money(fiche.indemnites)],
        [labels['heures_sup'], _money(fiche.heures_sup)],
        [labels['retenues'], _money(fiche.retenues)],
        [labels['cotisations'], _money(fiche.cotisations)],
        [labels['net'], _money(fiche.net_a_payer)],
    ]
    if fiche.is_paid and fiche.paid_at:
        info.append([labels['paid_at'], fiche.paid_at.strftime('%d/%m/%Y %H:%M')])
    if fiche.payment_method:
        info.append([labels['method'], fiche.get_payment_method_display()])

    left_w = RECEIPT_CONTENT_WIDTH * 0.42
    right_w = RECEIPT_CONTENT_WIDTH * 0.58
    table = Table(info, colWidths=[left_w, right_w])
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#111827')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('LINEBELOW', (0, -1), (-1, -1), 1, colors.HexColor('#1B4FD8')),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#EFF6FF')),
    ]))
    story.append(table)

    lignes = list(fiche.lignes_horaires.select_related('matiere', 'classe').all())
    if lignes:
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(labels['hourly_detail'], body))
        story.append(Spacer(1, 1 * mm))
        detail_rows = [[
            labels['col_subject'],
            labels['col_class'],
            labels['col_hours'],
            labels['col_rate'],
            labels['col_amount'],
        ]]
        for ligne in lignes:
            matiere_nom = getattr(ligne.matiere, 'nom', '') or '—'
            classe_nom = getattr(ligne.classe, 'nom', '') if ligne.classe_id else '—'
            detail_rows.append([
                Paragraph(matiere_nom, detail_style),
                Paragraph(classe_nom, detail_style),
                f'{ligne.heures}',
                _money(ligne.taux_horaire),
                _money(ligne.montant),
            ])
        total_heures = sum((l.heures or Decimal(0)) for l in lignes)
        total_montant = sum((l.montant or Decimal(0)) for l in lignes)
        detail_rows.append([
            labels['col_total'],
            '',
            f'{total_heures}',
            '',
            _money(total_montant),
        ])
        col_w = RECEIPT_CONTENT_WIDTH
        detail_table = Table(
            detail_rows,
            colWidths=[col_w * 0.28, col_w * 0.18, col_w * 0.14, col_w * 0.2, col_w * 0.2],
        )
        detail_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F3F4F6')),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#EFF6FF')),
            ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#E5E7EB')),
        ]))
        story.append(detail_table)

    story.append(Spacer(1, 4 * mm))

    if not fiche.is_paid:
        story.append(Paragraph(labels['unpaid'], body))
        story.append(Spacer(1, 2 * mm))

    story.append(Paragraph(labels['ack'], body))
    story.append(Spacer(1, 8 * mm))

    half = RECEIPT_CONTENT_WIDTH / 2
    sig = Table(
        [
            [labels['sig_finance'], labels['sig_employee']],
            ['_________________________', '_________________________'],
            ['', ''],
        ],
        colWidths=[half, half],
    )
    sig.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTSIZE', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(sig)

    doc.build(story, onFirstPage=draw_receipt_cut_guide, onLaterPages=draw_receipt_cut_guide)
    return buffer.getvalue()
