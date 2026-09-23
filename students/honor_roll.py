"""
EduCore – Tableau d'honneur
Éligibilité (top N / moyenne mini) + PDF certificat ReportLab sur fond PNG.
Localisation FR/EN selon education_system (école / élève bilingue).
"""
from __future__ import annotations

import io
import logging
from decimal import Decimal
from pathlib import Path

from django.db import transaction

from schools.document_i18n import (
    default_honor_reason,
    honor_roll_labels,
    is_document_english,
    translate_mention,
)

logger = logging.getLogger('educore')

BACKGROUND_PATH = Path(__file__).resolve().parent / 'assets' / 'tableau-honneur-fond.png'


def default_reason(*, school, student, periode_nom: str, moyenne, rang=None, effectif=None) -> str:
    return default_honor_reason(
        school=school,
        student=student,
        periode_nom=periode_nom,
        moyenne=moyenne,
        rang=rang,
        effectif=effectif,
    )


def list_eligible_bulletins(
    school,
    classe,
    periode,
    *,
    criterion: str = 'top_n',
    top_n: int = 5,
    min_average: Decimal | float = Decimal('12.00'),
):
    """
    Retourne les bulletins éligibles pour la classe/période selon le critère.
    Prérequis : bulletins déjà générés (avec moyenne / rang).
    """
    from students.models import Bulletin, HonorRollAward

    qs = (
        Bulletin.objects.for_school(school)
        .filter(classe=classe, periode=periode, moyenne_generale__isnull=False)
        .select_related('student', 'classe', 'periode')
        .order_by('rang', '-moyenne_generale')
    )

    if criterion == HonorRollAward.CRITERION_TOP_N:
        n = max(1, int(top_n or 5))
        with_rang = [b for b in qs if b.rang]
        if with_rang:
            return sorted(with_rang, key=lambda b: (b.rang or 9999, -float(b.moyenne_generale or 0)))[:n]
        ordered = sorted(qs, key=lambda b: -float(b.moyenne_generale or 0))
        return ordered[:n]

    if criterion == HonorRollAward.CRITERION_MIN_AVERAGE:
        threshold = Decimal(str(min_average))
        return [
            b for b in qs
            if b.moyenne_generale is not None and Decimal(b.moyenne_generale) >= threshold
        ]

    raise ValueError(f"Critère inconnu : {criterion}")


@transaction.atomic
def issue_honor_roll_awards(
    *,
    school,
    classe,
    periode,
    criterion: str,
    reason: str,
    issued_by,
    top_n: int = 5,
    min_average=Decimal('12.00'),
    student_ids=None,
    use_default_reason_if_blank: bool = True,
    shared_reason: bool = False,
):
    """
    Crée (ou met à jour) les certificats pour les élèves éligibles.
    Par défaut : motif auto localisé **par élève** (moyenne / rang).
    Si shared_reason=True et reason non vide : même motif pour tous.
    """
    from students.models import HonorRollAward
    from schools.document_i18n import honor_roll_api_messages

    eligible = list_eligible_bulletins(
        school, classe, periode,
        criterion=criterion, top_n=top_n, min_average=min_average,
    )
    if student_ids is not None:
        wanted = {int(x) for x in student_ids}
        eligible = [b for b in eligible if b.student_id in wanted]

    if not eligible:
        return []

    reason_common = (reason or '').strip()
    # Motif personnalisé par élève sauf demande explicite d'un motif partagé
    use_shared = bool(shared_reason) and bool(reason_common)
    awards = []
    msgs = honor_roll_api_messages(is_document_english(school))
    for bulletin in eligible:
        if use_shared:
            per_reason = reason_common
        elif use_default_reason_if_blank:
            per_reason = default_reason(
                school=school,
                student=bulletin.student,
                periode_nom=periode.nom,
                moyenne=bulletin.moyenne_generale,
                rang=bulletin.rang,
                effectif=bulletin.effectif_classe,
            )
        else:
            per_reason = reason_common
        if not per_reason:
            raise ValueError(msgs['reason_required'])

        award, _ = HonorRollAward.objects.update_or_create(
            school=school,
            student=bulletin.student,
            periode=periode,
            defaults={
                'classe': classe,
                'bulletin': bulletin,
                'criterion': criterion,
                'criterion_top_n': int(top_n or 5),
                'criterion_min_average': Decimal(str(min_average)),
                'reason': per_reason,
                'moyenne': bulletin.moyenne_generale,
                'rang': bulletin.rang,
                'effectif_classe': bulletin.effectif_classe,
                'mention': bulletin.mention or '',
                'issued_by': issued_by,
            },
        )
        awards.append(award)
    return awards


def generate_honor_roll_pdf(award) -> bytes:
    """Certificat A4 paysage pour un élève."""
    return generate_honor_rolls_pdf([award])


def generate_honor_rolls_pdf(awards) -> bytes:
    """Un ou plusieurs certificats (1 page paysage par élève), ordre conservé."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfgen import canvas

    awards = list(awards)
    if not awards:
        raise ValueError('No honor roll awards')

    page_w, page_h = landscape(A4)
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    for award in awards:
        _draw_honor_roll_page(c, award, page_w, page_h)
        c.showPage()
    c.save()
    return buffer.getvalue()


def _draw_honor_roll_page(c, award, page_w, page_h):
    """Dessine une page de certificat sur le canvas (sans showPage/save)."""
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader

    school = award.school
    student = award.student
    periode = award.periode
    classe = getattr(award, 'classe', None) or getattr(student, 'classe', None)
    en = is_document_english(school, student, classe=classe)
    L = honor_roll_labels(en)

    if BACKGROUND_PATH.exists():
        c.drawImage(
            str(BACKGROUND_PATH),
            0, 0, width=page_w, height=page_h,
            preserveAspectRatio=False, mask='auto',
        )
    else:
        logger.warning("Fond tableau d'honneur introuvable : %s", BACKGROUND_PATH)

    navy = (0.06, 0.16, 0.35)
    gold = (0.77, 0.63, 0.35)
    grey = (0.35, 0.40, 0.48)

    logo = getattr(school, 'logo', None)
    if logo:
        try:
            c.drawImage(
                ImageReader(logo.path),
                page_w / 2 - 12 * mm, page_h - 38 * mm,
                width=24 * mm, height=24 * mm,
                preserveAspectRatio=True, mask='auto',
            )
        except Exception as exc:
            logger.warning("Logo école illisible (honneur): %s", exc)

    c.setFillColorRGB(*navy)
    c.setFont('Helvetica-Bold', 14)
    c.drawCentredString(
        page_w / 2, page_h - 48 * mm,
        (school.name or L['school_fallback']).upper(),
    )

    city_phone = ' • '.join(p for p in (school.city or '', school.phone or '') if p)
    if city_phone:
        c.setFillColorRGB(*grey)
        c.setFont('Helvetica', 8)
        c.drawCentredString(page_w / 2, page_h - 54 * mm, city_phone)

    c.setFillColorRGB(*navy)
    c.setFont('Helvetica-Bold', 28)
    c.drawCentredString(page_w / 2, page_h - 72 * mm, L['title'])

    c.setFillColorRGB(*gold)
    c.setFont('Helvetica', 11)
    c.drawCentredString(page_w / 2, page_h - 80 * mm, L['subtitle'])

    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 10)
    c.drawCentredString(page_w / 2, page_h - 95 * mm, L['presented_to'])

    c.setFillColorRGB(*navy)
    c.setFont('Helvetica-BoldOblique', 22)
    c.drawCentredString(page_w / 2, page_h - 108 * mm, student.nom_complet)

    c.setStrokeColorRGB(*gold)
    c.setLineWidth(1.2)
    c.line(page_w / 2 - 70 * mm, page_h - 112 * mm, page_w / 2 + 70 * mm, page_h - 112 * mm)

    from schools.document_i18n import localize_periode_nom, translate_mention

    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 9)
    info_bits = [
        f"{L['class']} : {award.classe.nom}",
        f"{L['period']} : {localize_periode_nom(periode.nom, en=en)}",
        f"{L['year']} : {periode.annee_scolaire}",
    ]
    if award.moyenne is not None:
        info_bits.append(f"{L['average']} : {Decimal(award.moyenne):.2f}/20")
    if award.rang:
        eff = f"/{award.effectif_classe}" if award.effectif_classe else ''
        info_bits.append(f"{L['rank']} : {award.rang}{eff}")
    if award.mention:
        info_bits.append(f"{L['mention']} : {translate_mention(award.mention, en=en)}")
    c.drawCentredString(page_w / 2, page_h - 122 * mm, "  ·  ".join(info_bits))

    c.setFillColorRGB(*navy)
    c.setFont('Helvetica', 11)
    from schools.document_i18n import resolve_honor_reason
    reason = resolve_honor_reason(award)
    _draw_wrapped_centered(
        c, reason, page_w / 2, page_h - 138 * mm,
        max_width=140 * mm, font='Helvetica', size=11, leading=14,
    )

    c.setStrokeColorRGB(*gold)
    c.setLineWidth(0.8)
    y_sig = 32 * mm
    c.line(45 * mm, y_sig + 12 * mm, 100 * mm, y_sig + 12 * mm)
    c.line(page_w - 100 * mm, y_sig + 12 * mm, page_w - 45 * mm, y_sig + 12 * mm)

    c.setFillColorRGB(*navy)
    c.setFont('Helvetica-Bold', 9)
    issued = award.issued_at.strftime('%d/%m/%Y') if award.issued_at else ''
    c.drawCentredString(72.5 * mm, y_sig, f"{L['date']} — {issued}")
    c.drawCentredString(page_w - 72.5 * mm, y_sig, L['signature'])

    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 7)
    c.drawCentredString(
        page_w / 2, 14 * mm,
        L['footer'].format(
            school=school.name or L['school_fallback'],
            ref=str(award.uuid)[:8].upper(),
        ),
    )


def _draw_wrapped_centered(c, text, x, y, *, max_width, font, size, leading):
    if not text:
        return
    c.setFont(font, size)
    words = text.split()
    lines = []
    current = ''
    for word in words:
        trial = f"{current} {word}".strip()
        if c.stringWidth(trial, font, size) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    lines = lines[:6]
    for i, line in enumerate(lines):
        c.drawCentredString(x, y - i * leading, line)
