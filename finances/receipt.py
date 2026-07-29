"""
Gescole – Génération de reçus PDF avec QR code
"""
import io
import logging

import qrcode
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from django.conf import settings

logger = logging.getLogger('gescole')


def generate_receipt_pdf(transaction) -> bytes:
    """
    Génère un reçu PDF A5 pour une transaction.
    Retourne les bytes du PDF.
    """
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A5,
        rightMargin=15*mm,
        leftMargin=15*mm,
        topMargin=10*mm,
        bottomMargin=10*mm,
    )

    styles  = getSampleStyleSheet()
    content = []

    # ── Styles personnalisés ──────────────────────
    title_style = ParagraphStyle(
        'GescoleTitle',
        parent=styles['Heading1'],
        fontSize=14,
        textColor=colors.HexColor('#1B4FD8'),
        alignment=TA_CENTER,
        spaceAfter=2*mm,
    )
    subtitle_style = ParagraphStyle(
        'GescoleSubtitle',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#64748B'),
        alignment=TA_CENTER,
        spaceAfter=4*mm,
    )
    label_style = ParagraphStyle(
        'Label',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.HexColor('#64748B'),
    )
    value_style = ParagraphStyle(
        'Value',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#1E293B'),
        fontName='Helvetica-Bold',
    )
    amount_style = ParagraphStyle(
        'Amount',
        parent=styles['Normal'],
        fontSize=16,
        textColor=colors.HexColor('#059669'),
        fontName='Helvetica-Bold',
        alignment=TA_CENTER,
    )
    status_style = ParagraphStyle(
        'Status',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.white,
        fontName='Helvetica-Bold',
        alignment=TA_CENTER,
    )
    small_style = ParagraphStyle(
        'Small',
        parent=styles['Normal'],
        fontSize=7,
        textColor=colors.HexColor('#64748B'),
        alignment=TA_CENTER,
    )
    mono_style = ParagraphStyle(
        'Mono',
        parent=styles['Normal'],
        fontSize=6,
        textColor=colors.HexColor('#94A3B8'),
        fontName='Courier',
        alignment=TA_CENTER,
    )

    school = transaction.school
    is_provisional = transaction.signature.startswith(('NO_KEY:', 'PROVISIONAL:', 'ERROR:'))

    # ── En-tête école ────────────────────────────
    if school.logo:
        try:
            # We scale the image to fit in a 20x20mm bounding box
            logo_img = Image(school.logo.path, width=20*mm, height=20*mm, kind='proportional')
            logo_img.hAlign = 'CENTER'
            content.append(logo_img)
            content.append(Spacer(1, 2*mm))
        except Exception:
            # Le reçu reste généré sans logo, mais l'erreur doit être visible.
            logger.warning(
                f"[Recu] Logo illisible pour {school.name} ({school.logo}) — reçu généré sans logo",
                exc_info=True,
            )
    content.append(Paragraph(school.name.upper(), title_style))
    if school.city:
        content.append(Paragraph(f"{school.city} • {school.phone or ''}", subtitle_style))
    content.append(Spacer(1, 3*mm))

    # ── Bandeau reçu ─────────────────────────────
    receipt_color = colors.HexColor('#FEF3C7') if is_provisional else colors.HexColor('#D1FAE5')
    text_color    = colors.HexColor('#92400E') if is_provisional else colors.HexColor('#065F46')
    status_label  = '⚠ REÇU PROVISOIRE' if is_provisional else '✓ REÇU OFFICIEL'

    receipt_table = Table(
        [[Paragraph(f"REÇU N° {transaction.receipt_number}", value_style),
          Paragraph(status_label, status_style)]],
        colWidths=['70%', '30%'],
    )
    receipt_table.setStyle(TableStyle([
        ('BACKGROUND',  (0, 0), (0, 0), colors.HexColor('#EEF2FF')),
        ('BACKGROUND',  (1, 0), (1, 0), text_color),
        ('ALIGN',       (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN',      (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING',     (0, 0), (-1, -1), 4),
        ('ROUNDEDCORNERS', [3]),
    ]))
    content.append(receipt_table)
    content.append(Spacer(1, 4*mm))

    # ── Montant central ──────────────────────────
    content.append(Paragraph(
        f"{int(transaction.amount):,} FCFA".replace(',', ' '),
        amount_style
    ))
    content.append(Paragraph(transaction.fee_type.name, subtitle_style))
    content.append(Spacer(1, 4*mm))

    # ── Infos principales ─────────────────────────
    date_str = transaction.signed_at.strftime('%d/%m/%Y à %H:%M') if transaction.signed_at else 'N/A'

    data = [
        [Paragraph('Élève', label_style),        Paragraph(transaction.student.nom_complet, value_style)],
        [Paragraph('Matricule', label_style),     Paragraph(transaction.student.matricule, value_style)],
        [Paragraph('Classe', label_style),        Paragraph(str(transaction.student.classe or 'N/A'), value_style)],
        [Paragraph('Mode de paiement', label_style), Paragraph(transaction.get_payment_method_display(), value_style)],
        [Paragraph('Date', label_style),          Paragraph(date_str, value_style)],
        [Paragraph('Caissier', label_style),      Paragraph(
            transaction.recorded_by.get_full_name() or transaction.recorded_by.username,
            value_style
        )],
        [Paragraph('Année scolaire', label_style), Paragraph(transaction.academic_year, value_style)],
    ]

    info_table = Table(data, colWidths=['35%', '65%'])
    info_table.setStyle(TableStyle([
        ('GRID',       (0, 0), (-1, -1), 0.3, colors.HexColor('#E2E8F0')),
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F8FAFC')),
        ('PADDING',    (0, 0), (-1, -1), 4),
        ('VALIGN',     (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    content.append(info_table)
    content.append(Spacer(1, 5*mm))

    # ── QR Code + infos cryptographiques ─────────
    verify_url = f"{getattr(settings, 'FRONTEND_URL', 'https://gescole.cm')}/verify/{transaction.uuid}"
    qr_img     = _generate_qr(verify_url)

    hash_short = f"{transaction.hash[:24]}..."
    sig_label  = "Signature provisoire (dev)" if is_provisional else "Signé RSA-2048"

    qr_section = Table(
        [[qr_img,
          [
            Paragraph("Scanner pour vérifier", label_style),
            Spacer(1, 1*mm),
            Paragraph(f"Hash : {hash_short}", mono_style),
            Spacer(1, 1*mm),
            Paragraph(sig_label, label_style),
            Spacer(1, 1*mm),
            Paragraph(f"UUID : {str(transaction.uuid)[:18]}...", mono_style),
          ]
        ]],
        colWidths=['30%', '70%'],
    )
    qr_section.setStyle(TableStyle([
        ('VALIGN',  (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 3),
    ]))
    content.append(qr_section)
    content.append(Spacer(1, 4*mm))

    # ── Pied de page ──────────────────────────────
    if is_provisional:
        content.append(Paragraph(
            "⚠ Ce reçu est provisoire — Il sera remplacé par un reçu officiel signé à la synchronisation.",
            ParagraphStyle('Warning', parent=styles['Normal'], fontSize=7,
                           textColor=colors.HexColor('#92400E'), alignment=TA_CENTER)
        ))
    else:
        content.append(Paragraph(
            f"Reçu généré par Gescole • gescole.cm • Vérifiable sur : {verify_url}",
            small_style
        ))

    doc.build(content)
    return buffer.getvalue()


def _generate_qr(data: str) -> Image:
    """Génère un QR code et retourne un objet Image ReportLab."""
    qr = qrcode.QRCode(version=1, box_size=4, border=2)
    qr.add_data(data)
    qr.make(fit=True)

    img_buffer = io.BytesIO()
    qr.make_image(fill_color='black', back_color='white').save(img_buffer, format='PNG')
    img_buffer.seek(0)

    return Image(img_buffer, width=25*mm, height=25*mm)
