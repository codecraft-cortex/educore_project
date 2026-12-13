"""
EduCore – Génération de reçus PDF (modèle type institut camerounais)
Layout inspiré du modèle officiel : logo, république, école, contact,
métadonnées reçu, fiche élève, opération financière, signature + QR.
"""
from __future__ import annotations

import io
from decimal import Decimal

from django.conf import settings
from django.db.models import Sum
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepInFrame,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from core.pdf_formats import (
    PAYMENT_RECEIPT_CONTENT_WIDTH,
    PAYMENT_RECEIPT_MARGINS,
    PAYMENT_RECEIPT_PAGE,
    draw_payment_receipt_cut_guide,
)
from core.qr_branding import branded_qr_reportlab_image
from schools.document_branding import school_logo_image
from schools.document_i18n import is_document_english, receipt_labels

INK = colors.HexColor('#111827')
MUTED = colors.HexColor('#374151')
RULE = colors.HexColor('#9CA3AF')
DASH = colors.HexColor('#6B7280')


# Rétrocompat tests / imports
def _is_english(school, student=None) -> bool:
    return is_document_english(school, student)


def _labels(en: bool) -> dict:
    return receipt_labels(en)


def _fmt_money(amount) -> str:
    try:
        value = Decimal(str(amount)).quantize(Decimal('0.01'))
    except Exception:
        value = Decimal('0.00')
    formatted = f'{value:,.2f}'.replace(',', ' ').replace('.', ',')
    return f'{formatted} FCFA'


def _payment_code(transaction) -> str:
    raw = str(transaction.uuid).replace('-', '')[:8].upper()
    return f'{raw[:4]}-{raw[4:]}'


def _dashed_rule(width=None):
    return HRFlowable(
        width=width or '100%',
        thickness=0.6,
        color=DASH,
        spaceBefore=1.5 * mm,
        spaceAfter=1.5 * mm,
        dash=(2, 2),
    )


def _student_meta(student, L: dict) -> list[tuple[str, str]]:
    """Fiche élève (colonne orange) — cycle / filière / option / classe."""
    rows: list[tuple[str, str]] = []
    classe = getattr(student, 'classe', None)

    sexe = (getattr(student, 'sexe', '') or '').upper()
    gender = L['female'] if sexe == 'F' else L['male'] if sexe == 'M' else '—'
    rows.append((L['gender'], gender))

    cycle_label = ''
    catalog_level = None
    if classe is not None:
        catalog_level = getattr(classe, 'catalog_level', None)
        if catalog_level is None and getattr(classe, 'niveau', None):
            catalog_level = getattr(classe.niveau, 'catalog_level', None)
    if catalog_level is not None:
        cycle = getattr(catalog_level, 'cycle', '') or ''
        if cycle == 'first':
            cycle_label = L['cycle_first']
        elif cycle == 'second':
            cycle_label = L['cycle_second']
        else:
            cycle_label = getattr(catalog_level, 'label', '') or ''
    if not cycle_label and classe is not None and getattr(classe, 'niveau', None):
        cycle_label = classe.niveau.nom
    if cycle_label:
        rows.append((L['cycle'], cycle_label))

    track = (getattr(student, 'track', '') or '').lower()
    if not track and catalog_level is not None:
        raw = (getattr(catalog_level, 'track', '') or '').lower()
        if raw.startswith('technical'):
            track = 'technical'
        elif raw == 'general':
            track = 'general'
    if track == 'technical':
        rows.append((L['track'], L['track_technical']))
    elif track == 'general':
        rows.append((L['track'], L['track_general']))
    elif classe is not None and getattr(classe, 'section', None):
        rows.append((L['track'], classe.section))

    option = ''
    if classe is not None:
        serie = getattr(classe, 'serie', None)
        if serie is not None:
            option = serie.nom
        variant = getattr(classe, 'catalog_variant', None)
        if not option and variant is not None:
            option = variant.label or variant.code
    if option:
        rows.append((L['option'], option))

    class_name = str(classe) if classe else '—'
    rows.append((L['class'], class_name))
    return rows


def _remaining_for_fee(transaction) -> Decimal:
    """Reste dû pour ce type de frais (après cette transaction confirmée)."""
    from finances.models import Transaction
    from finances.services.pension import resolve_fee_amount

    fee_due = resolve_fee_amount(
        transaction.fee_type,
        student=transaction.student,
    )
    qs = (
        Transaction.objects.for_school(transaction.school)
        .confirmed_payments()
        .filter(
            student=transaction.student,
            fee_type=transaction.fee_type,
        )
    )
    # Inclure la TX courante si elle n'est pas encore confirmée (reçu provisoire)
    if transaction.status != 'confirmed':
        net = qs.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        net = Decimal(str(net)) + Decimal(str(transaction.amount or 0))
    else:
        net = Decimal(str(qs.aggregate(total=Sum('amount'))['total'] or 0))
    remaining = fee_due - net
    return remaining if remaining > 0 else Decimal('0.00')


def _contact_block(school, style) -> list:
    """Pays, ville, puis email + téléphone du responsable."""
    country = (getattr(school, 'country', '') or '').strip()
    city = (getattr(school, 'city', '') or '').strip()
    email = (getattr(school, 'email', '') or '').strip()
    phone = (getattr(school, 'phone', '') or '').strip()

    lines = []
    loc = ', '.join(p for p in (country, city) if p)
    if loc:
        lines.append(loc)
    contact = '  ·  '.join(p for p in (email, phone) if p)
    if contact:
        lines.append(contact)
    return [Paragraph(line, style) for line in lines]


def generate_receipt_pdf(transaction) -> bytes:
    """
    Génère un reçu PDF A4 portrait (contenu dans la moitié haute + trait horizontal).
    Deux reçus tiennent sur une feuille A4 portrait.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=PAYMENT_RECEIPT_PAGE,
        **PAYMENT_RECEIPT_MARGINS,
    )

    styles = getSampleStyleSheet()
    content = []

    school = transaction.school
    student = transaction.student
    en = _is_english(school, student)
    L = _labels(en)
    is_provisional = transaction.signature.startswith(('NO_KEY:', 'PROVISIONAL:', 'ERROR:'))

    # ── Styles ────────────────────────────────────
    republic_style = ParagraphStyle(
        'Republic',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=INK,
        alignment=TA_CENTER,
        leading=11,
        spaceAfter=1 * mm,
    )
    school_style = ParagraphStyle(
        'SchoolName',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        textColor=INK,
        alignment=TA_CENTER,
        leading=15,
        spaceAfter=1.5 * mm,
    )
    contact_style = ParagraphStyle(
        'Contact',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        textColor=MUTED,
        alignment=TA_CENTER,
        leading=9,
    )
    title_style = ParagraphStyle(
        'ReceiptTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=INK,
        alignment=TA_CENTER,
        spaceBefore=1 * mm,
        spaceAfter=1 * mm,
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        textColor=INK,
        leading=10,
    )
    body_bold = ParagraphStyle(
        'BodyBold',
        parent=body_style,
        fontName='Helvetica-Bold',
    )
    small_style = ParagraphStyle(
        'Small',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7,
        textColor=MUTED,
        leading=9,
    )
    section_style = ParagraphStyle(
        'Section',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=INK,
        alignment=TA_LEFT,
        spaceBefore=2 * mm,
        spaceAfter=1 * mm,
    )
    th_style = ParagraphStyle(
        'Th',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7,
        textColor=INK,
        alignment=TA_CENTER,
    )
    td_style = ParagraphStyle(
        'Td',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        textColor=INK,
        alignment=TA_CENTER,
        leading=9,
    )
    td_left = ParagraphStyle('TdLeft', parent=td_style, alignment=TA_LEFT)
    foot_style = ParagraphStyle(
        'Foot',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=6.5,
        textColor=MUTED,
        leading=8,
    )
    mono_style = ParagraphStyle(
        'Mono',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=5.5,
        textColor=MUTED,
        alignment=TA_CENTER,
    )

    # ── En-tête : logo (rouge) + république + nom (vert) + contact (bleu) ──
    logo_img = school_logo_image(school, width_mm=22, height_mm=22)

    identity_flowables = [
        Paragraph(L['republic'], republic_style),
        Paragraph((school.name or 'EduCore').upper(), school_style),
        *_contact_block(school, contact_style),
    ]

    if logo_img is not None:
        header = Table(
            [[logo_img, identity_flowables]],
            colWidths=[24 * mm, PAYMENT_RECEIPT_CONTENT_WIDTH - 24 * mm],
        )
        header.setStyle(TableStyle([
            ('VALIGN', (0, 0), (0, 0), 'MIDDLE'),
            ('VALIGN', (1, 0), (1, 0), 'MIDDLE'),
            ('ALIGN', (0, 0), (0, 0), 'CENTER'),
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        content.append(header)
    else:
        for item in identity_flowables:
            content.append(item)

    content.append(_dashed_rule())
    content.append(Paragraph(L['receipt'], title_style))
    if is_provisional:
        content.append(Paragraph(f"[!] {L['provisional']}", ParagraphStyle(
            'Prov', parent=body_bold, alignment=TA_CENTER, textColor=colors.HexColor('#92400E'),
            fontSize=8, spaceAfter=1 * mm,
        )))
    content.append(_dashed_rule())

    # ── Métadonnées reçu (jaune) + élève (orange) ──
    when = transaction.signed_at or getattr(transaction, 'created_at', None)
    date_str = when.strftime('%d/%m/%Y') if when else '—'
    time_str = when.strftime('%H:%M:%S') if when else '—'
    cashier = (
        transaction.recorded_by.get_full_name()
        or transaction.recorded_by.username
        if transaction.recorded_by_id
        else '—'
    )
    session = transaction.academic_year or getattr(school, 'current_year', '') or '—'

    left_lines = [
        Paragraph(
            f"<b>{L['date']} :</b> {date_str}&nbsp;&nbsp;&nbsp;"
            f"<b>{L['time']} :</b> {time_str}",
            body_style,
        ),
        Spacer(1, 1.2 * mm),
        Paragraph(f"<b>{L['receipt_no']} :</b> {transaction.receipt_number}", body_style),
        Spacer(1, 0.8 * mm),
        Paragraph(f"<b>{L['payment_code']} :</b> {_payment_code(transaction)}", body_style),
        Spacer(1, 0.8 * mm),
        Paragraph(f"<b>{L['session']} :</b> {session}", body_style),
        Spacer(1, 0.8 * mm),
        Paragraph(f"<b>{L['cashier']} :</b> {cashier}", body_style),
    ]

    right_lines = [
        Paragraph(f"<b>{L['student']}</b>", body_bold),
        Spacer(1, 1 * mm),
        Paragraph(student.matricule or '—', body_style),
        Paragraph(student.nom_complet, body_bold),
        Spacer(1, 1 * mm),
    ]
    for label, value in _student_meta(student, L):
        right_lines.append(Paragraph(f"<b>{label} :</b> {value}", body_style))
        right_lines.append(Spacer(1, 0.5 * mm))

    meta = Table(
        [[left_lines, right_lines]],
        colWidths=[PAYMENT_RECEIPT_CONTENT_WIDTH * 0.55, PAYMENT_RECEIPT_CONTENT_WIDTH * 0.45],
    )
    meta.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (0, 0), 3 * mm),
        ('RIGHTPADDING', (1, 0), (1, 0), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    content.append(meta)
    content.append(Spacer(1, 3 * mm))

    # ── Opération (violet) ────────────────────────
    content.append(Paragraph(L['operation'], section_style))
    content.append(Paragraph(
        f"<b>{L['amount_paid']} :</b> {_fmt_money(transaction.amount)}",
        body_bold,
    ))
    content.append(Spacer(1, 2 * mm))

    remaining = _remaining_for_fee(transaction)
    motif = L['settled'] if remaining <= 0 else L['installment']
    fee_name = transaction.fee_type.display_name if transaction.fee_type_id else '—'

    op_header = [
        Paragraph(L['fee_type'], th_style),
        Paragraph(L['motif'], th_style),
        Paragraph(L['amount'], th_style),
        Paragraph(L['remaining'], th_style),
    ]
    op_row = [
        Paragraph(fee_name, td_left),
        Paragraph(motif, td_style),
        Paragraph(_fmt_money(transaction.amount), td_style),
        Paragraph(_fmt_money(remaining), td_style),
    ]
    w = PAYMENT_RECEIPT_CONTENT_WIDTH
    op_table = Table(
        [op_header, op_row],
        colWidths=[w * 0.32, w * 0.20, w * 0.24, w * 0.24],
    )
    op_table.setStyle(TableStyle([
        ('LINEBELOW', (0, 0), (-1, 0), 0.5, DASH),
        ('LINEBELOW', (0, 1), (-1, 1), 0.3, RULE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 1),
        ('RIGHTPADDING', (0, 0), (-1, -1), 1),
    ]))
    content.append(op_table)

    if transaction.notes:
        content.append(Spacer(1, 1.5 * mm))
        content.append(Paragraph(f"{transaction.notes}", small_style))

    content.append(Spacer(1, 4 * mm))

    # ── Pied : NB + Signature ─────────────────────
    nb_block = [
        Paragraph(L['nb1'], foot_style),
        Paragraph(L['nb2'], foot_style),
    ]
    sig_block = [
        Paragraph(f"<b>{L['signature']}</b>", ParagraphStyle(
            'Sig', parent=body_bold, alignment=TA_CENTER, fontSize=8,
        )),
        Spacer(1, 10 * mm),
    ]
    footer = Table(
        [[nb_block, sig_block]],
        colWidths=[PAYMENT_RECEIPT_CONTENT_WIDTH * 0.65, PAYMENT_RECEIPT_CONTENT_WIDTH * 0.35],
    )
    footer.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    content.append(footer)
    content.append(Spacer(1, 3 * mm))

    # ── QR brandé (coins arrondis + logo école) + traçabilité ───
    verify_url = f"{getattr(settings, 'FRONTEND_URL', 'https://educore.cm')}/verify/{transaction.uuid}"
    qr_img = branded_qr_reportlab_image(verify_url, school, size_mm=30)
    hash_short = (transaction.hash[:20] + '…') if transaction.hash else '—'
    crypto = [
        Paragraph(L['verify'], small_style),
        Spacer(1, 0.5 * mm),
        Paragraph(f"hash : {hash_short}", mono_style),
        Paragraph("SHA-256 · RSA-2048 · EduCore", mono_style),
    ]
    qr_w = 34 * mm
    qr_section = Table(
        [[qr_img, crypto]],
        colWidths=[qr_w, PAYMENT_RECEIPT_CONTENT_WIDTH - qr_w],
    )
    qr_section.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('BOX', (0, 0), (-1, -1), 0.3, RULE),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F9FAFB')),
    ]))
    content.append(qr_section)

    frame_h = (
        PAYMENT_RECEIPT_PAGE[1]
        - PAYMENT_RECEIPT_MARGINS['topMargin']
        - PAYMENT_RECEIPT_MARGINS['bottomMargin']
    )
    fitted = KeepInFrame(
        PAYMENT_RECEIPT_CONTENT_WIDTH,
        frame_h,
        content,
        mode='shrink',
        hAlign='CENTER',
        vAlign='TOP',
        fakeWidth=False,
    )
    doc.build(
        [fitted],
        onFirstPage=draw_payment_receipt_cut_guide,
        onLaterPages=draw_payment_receipt_cut_guide,
    )
    return buffer.getvalue()
