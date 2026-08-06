"""
EduCore – En-tête école (logo + identité) pour documents officiels PDF.
"""
from __future__ import annotations

import logging

from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, Spacer

logger = logging.getLogger('educore')


def school_logo_image(school, width_mm: float = 22, height_mm: float = 22):
    """
    Retourne un flowable ReportLab Image pour le logo école, ou None.
    Le logo est stocké en PNG (fond transparent) — se marie au fond blanc PDF.
    """
    logo = getattr(school, 'logo', None)
    if not logo:
        return None
    try:
        path = logo.path
    except Exception:
        return None
    try:
        img = Image(path, width=width_mm * mm, height=height_mm * mm, kind='proportional')
        img.hAlign = 'CENTER'
        return img
    except Exception as exc:
        logger.warning("Logo école illisible pour PDF (school=%s): %s", getattr(school, 'pk', '?'), exc)
        return None


def append_school_header(content, school, title_style, subtitle_style, *, logo_mm: float = 22):
    """
    Ajoute logo + nom + ville/téléphone en tête d'un document PDF.
    """
    logo_img = school_logo_image(school, width_mm=logo_mm, height_mm=logo_mm)
    if logo_img is not None:
        content.append(logo_img)
        content.append(Spacer(1, 2 * mm))

    name = (getattr(school, 'name', None) or 'EduCore').upper()
    content.append(Paragraph(name, title_style))
    city = getattr(school, 'city', '') or ''
    phone = getattr(school, 'phone', '') or ''
    if city or phone:
        line = ' • '.join(p for p in (city, phone) if p)
        content.append(Paragraph(line, subtitle_style))
    content.append(Spacer(1, 3 * mm))
    return content
