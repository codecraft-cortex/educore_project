"""
EduCore – En-tête école (logo + identité) pour documents officiels PDF.
"""
from __future__ import annotations

import logging
import os

from django.conf import settings
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, Spacer

logger = logging.getLogger('educore')


def get_school_logo_path(school) -> str | None:
    """
    Retourne le chemin absolu sur disque vers le logo de l'école.
    Si aucun logo n'a été téléversé, recherche un fallback institutionnel
    afin de garantir la présence du logo sur tous les documents imprimés.
    """
    logo = getattr(school, 'logo', None)
    if logo:
        try:
            if hasattr(logo, 'path') and os.path.isfile(logo.path):
                return logo.path
            if hasattr(logo, 'name') and logo.name:
                cand = os.path.join(settings.MEDIA_ROOT, logo.name)
                if os.path.isfile(cand):
                    return cand
        except Exception as exc:
            logger.debug("Erreur lecture logo école: %s", exc)

    # Fallbacks institutionnels (logo officiel EduCore / école par défaut)
    fallbacks = [
        os.path.join(settings.MEDIA_ROOT, 'logos', '2026', '11', 'logo.png'),
        os.path.join(settings.BASE_DIR, 'media', 'logos', '2026', '11', 'logo.png'),
        os.path.join(settings.BASE_DIR, 'media', 'Assets_Images', 'EduCore_Tab_Logo.png'),
        os.path.join(settings.BASE_DIR, 'media', 'Assets_Images', 'EduCore_Logo.png'),
        os.path.join(settings.BASE_DIR, 'frontend', 'src', 'assets', 'EduCore_Logo_Transparent.png'),
    ]
    for cand in fallbacks:
        if os.path.isfile(cand):
            return cand

    return None


def school_logo_image(school, width_mm: float = 22, height_mm: float = 22):
    """
    Retourne un flowable ReportLab Image pour le logo école, ou None.
    Le logo est stocké en PNG (fond transparent) — se marie au fond blanc PDF.
    """
    path = get_school_logo_path(school)
    if not path:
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
