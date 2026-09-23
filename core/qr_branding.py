"""
QR codes brandés EduCore — modules ronds, œils arrondis, logo école (style WhatsApp).
"""
from __future__ import annotations

import io
import logging

import qrcode
from PIL import Image as PilImage, ImageDraw, ImageFont
from qrcode.constants import ERROR_CORRECT_H
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import CircleModuleDrawer, RoundedModuleDrawer
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage

logger = logging.getLogger('educore')


def _school_brand_rgb(school) -> tuple[int, int, int]:
    """Couleur thème école (#RRGGBB) ou bleu EduCore."""
    raw = (getattr(school, 'theme_color', None) or '#0d3ba0') if school else '#0d3ba0'
    raw = str(raw).strip().lstrip('#')
    if len(raw) == 3:
        raw = ''.join(c * 2 for c in raw)
    try:
        return tuple(int(raw[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return (13, 59, 160)


def _monogram_logo(school, size: int = 96) -> PilImage.Image:
    """Pastille arrondie avec initiale(s) si pas de logo fichier."""
    name = (getattr(school, 'name', None) or 'E') if school else 'E'
    parts = [p for p in str(name).split() if p]
    if len(parts) >= 2:
        text = (parts[0][0] + parts[1][0]).upper()
    else:
        text = str(name)[:2].upper()

    rgb = _school_brand_rgb(school)
    img = PilImage.new('RGBA', (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    pad = 2
    draw.rounded_rectangle(
        (pad, pad, size - 1 - pad, size - 1 - pad),
        radius=size // 5,
        fill=rgb + (255,),
    )
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size // 3)
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size - tw) / 2, (size - th) / 2 - 2), text, fill=(255, 255, 255, 255), font=font)
    return img


def _load_school_logo_pil(school, max_side: int = 96) -> PilImage.Image:
    logo = getattr(school, 'logo', None) if school is not None else None
    if logo:
        try:
            path = logo.path
            img = PilImage.open(path).convert('RGBA')
            w, h = img.size
            side = max(w, h)
            canvas = PilImage.new('RGBA', (side, side), (255, 255, 255, 255))
            canvas.paste(img, ((side - w) // 2, (side - h) // 2), img if img.mode == 'RGBA' else None)
            canvas = canvas.resize((max_side, max_side), PilImage.Resampling.LANCZOS)
            mask = PilImage.new('L', (max_side, max_side), 0)
            draw = ImageDraw.Draw(mask)
            radius = max(6, max_side // 6)
            draw.rounded_rectangle((0, 0, max_side - 1, max_side - 1), radius=radius, fill=255)
            out = PilImage.new('RGBA', (max_side, max_side), (255, 255, 255, 0))
            out.paste(canvas, (0, 0))
            out.putalpha(mask)
            return out
        except Exception as exc:
            logger.warning('Logo école illisible pour QR: %s', exc)
    return _monogram_logo(school, max_side)


def _round_image_corners(img: PilImage.Image, radius: int) -> PilImage.Image:
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    w, h = img.size
    mask = PilImage.new('L', (w, h), 0)
    draw = ImageDraw.Draw(mask)
    r = max(4, min(radius, w // 8, h // 8))
    draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    out = PilImage.new('RGBA', (w, h), (255, 255, 255, 0))
    out.paste(img, (0, 0))
    out.putalpha(mask)
    bg = PilImage.new('RGBA', (w, h), (255, 255, 255, 255))
    return PilImage.alpha_composite(bg, out).convert('RGB')


def _wrap_brand_frame(qr_img: PilImage.Image, school=None, label: str | None = None) -> PilImage.Image:
    """Cadre coloré arrondi sous le QR (esthétique type WhatsApp)."""
    rgb = _school_brand_rgb(school)
    pad = max(18, qr_img.size[0] // 16)
    label_h = max(28, qr_img.size[0] // 10)
    w = qr_img.size[0] + pad * 2
    h = qr_img.size[1] + pad * 2 + label_h
    frame = PilImage.new('RGB', (w, h), rgb)
    # Zone claire pour le QR
    inner = PilImage.new('RGB', (qr_img.size[0] + 8, qr_img.size[1] + 8), (255, 255, 255))
    ix = (w - inner.size[0]) // 2
    iy = pad - 4
    frame.paste(inner, (ix, iy))
    frame.paste(qr_img, (ix + 4, iy + 4))

    draw = ImageDraw.Draw(frame)
    text = (label or getattr(school, 'name', None) or 'EduCore')[:28]
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', max(14, pad // 2))
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((w - tw) / 2, h - label_h + 6), text, fill=(255, 255, 255), font=font)

    # Coins du cadre
    return _round_image_corners(frame.convert('RGBA'), radius=max(20, w // 10))


def generate_branded_qr_pil(
    data: str,
    school=None,
    *,
    box_size: int = 10,
    border: int = 2,
    with_frame: bool = True,
) -> PilImage.Image:
    """
    QR stylisé : points circulaires, finders arrondis, logo/monogramme au centre.
    """
    logo = _load_school_logo_pil(school, max_side=110)
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    kwargs = {
        'image_factory': StyledPilImage,
        'module_drawer': CircleModuleDrawer(),
        'eye_drawer': RoundedModuleDrawer(),
    }

    try:
        img = qr.make_image(**kwargs)
    except TypeError:
        kwargs.pop('eye_drawer', None)
        img = qr.make_image(**kwargs)

    if not isinstance(img, PilImage.Image):
        img = img.get_image() if hasattr(img, 'get_image') else PilImage.open(io.BytesIO())

    img = img.convert('RGBA')
    # Pastille centrale manuelle (plus fiable que embedded_image selon versions qrcode)
    if logo is not None:
        qw, qh = img.size
        # Zone blanche derrière le logo (~28 % du QR)
        pad_ratio = 0.30
        side = int(min(qw, qh) * pad_ratio)
        lx = (qw - side) // 2
        ly = (qh - side) // 2
        clear = PilImage.new('RGBA', (side, side), (255, 255, 255, 255))
        mask_clear = PilImage.new('L', (side, side), 0)
        ImageDraw.Draw(mask_clear).rounded_rectangle(
            (0, 0, side - 1, side - 1), radius=side // 6, fill=255,
        )
        clear.putalpha(mask_clear)
        img.paste(clear, (lx, ly), clear)
        logo_resized = logo.resize((side - 8, side - 8), PilImage.Resampling.LANCZOS)
        img.paste(logo_resized, (lx + 4, ly + 4), logo_resized)

    img = _round_image_corners(img, radius=max(12, img.size[0] // 12))
    if with_frame:
        return _wrap_brand_frame(img, school)
    return img


def branded_qr_reportlab_image(
    data: str,
    school=None,
    *,
    size_mm: float = 28,
) -> RLImage:
    """Retourne un flowable ReportLab Image du QR brandé (avec cadre)."""
    pil = generate_branded_qr_pil(data, school, with_frame=True)
    buf = io.BytesIO()
    pil.save(buf, format='PNG')
    buf.seek(0)
    # Cadre un peu plus haut que large → conserver le ratio
    w, h = pil.size
    width = size_mm * mm
    height = width * (h / float(w))
    return RLImage(buf, width=width, height=height)
