"""
EduCore – Traitement du logo école pour documents officiels.

Convertit tout format supporté (JPEG, WebP, HEIC, PNG, GIF, BMP, TIFF…)
en PNG RGBA, retire l'arrière-plan, pour un rendu propre sur fond blanc PDF.
"""
from __future__ import annotations

import io
import logging
from typing import BinaryIO

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, ImageFilter

logger = logging.getLogger('educore')

# Formats acceptés côté upload (extensions)
ALLOWED_LOGO_EXTENSIONS = frozenset({
    'jpg', 'jpeg', 'png', 'webp', 'gif', 'bmp', 'tif', 'tiff',
    'heic', 'heif', 'avif',
})

MAX_LOGO_BYTES = 10 * 1024 * 1024  # 10 Mo
MAX_LOGO_SIDE = 1024              # px — assez pour PDF, léger en stockage


class LogoProcessingError(ValueError):
    """Erreur métier lors du traitement du logo."""


def _register_optional_openers():
    """Enregistre les decodeurs optionnels (HEIC/AVIF) si disponibles."""
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()
    except Exception:
        pass
    try:
        from pillow_heif import register_avif_opener
        register_avif_opener()
    except Exception:
        pass


def _open_image(source: BinaryIO | bytes) -> Image.Image:
    _register_optional_openers()
    if isinstance(source, (bytes, bytearray)):
        bio = io.BytesIO(source)
    else:
        if hasattr(source, 'seek'):
            source.seek(0)
        bio = source
    try:
        img = Image.open(bio)
        img.load()
        return img
    except Exception as exc:
        raise LogoProcessingError(
            "Impossible de lire l'image. "
            "Formats acceptés : JPG, PNG, WebP, HEIC, GIF, BMP, TIFF."
        ) from exc


def _sample_corner_colors(img: Image.Image, margin: int = 4) -> list[tuple[int, int, int]]:
    """Échantillonne les coins pour estimer la couleur de fond."""
    rgba = img.convert('RGBA')
    w, h = rgba.size
    points = [
        (margin, margin),
        (w - 1 - margin, margin),
        (margin, h - 1 - margin),
        (w - 1 - margin, h - 1 - margin),
        (w // 2, margin),
        (margin, h // 2),
    ]
    colors = []
    for x, y in points:
        if 0 <= x < w and 0 <= y < h:
            r, g, b, a = rgba.getpixel((x, y))
            if a > 200:
                colors.append((r, g, b))
    return colors


def _color_distance(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
    return (
        (c1[0] - c2[0]) ** 2
        + (c1[1] - c2[1]) ** 2
        + (c1[2] - c2[2]) ** 2
    ) ** 0.5


def _remove_background_heuristic(img: Image.Image, tolerance: float = 38.0) -> Image.Image:
    """
    Retire un fond uni (blanc, gris clair, couleur coin) via chromakey soft.
    Adapté aux logos scolaires typiques (fond blanc / uni).
    """
    rgba = img.convert('RGBA')
    corners = _sample_corner_colors(rgba)
    if not corners:
        return rgba

    bg = corners[0]
    close = [c for c in corners if _color_distance(c, bg) < tolerance]
    if len(close) >= 2:
        bg = tuple(sum(c[i] for c in close) // len(close) for i in range(3))

    pixels = rgba.load()
    w, h = rgba.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a < 10:
                continue
            near_bg = _color_distance((r, g, b), bg) <= tolerance
            near_white = r >= 245 and g >= 245 and b >= 245
            if near_bg or near_white:
                dist = min(
                    _color_distance((r, g, b), bg),
                    _color_distance((r, g, b), (255, 255, 255)),
                )
                if dist <= tolerance * 0.45 or near_white:
                    pixels[x, y] = (r, g, b, 0)
                else:
                    alpha = int(255 * (dist / tolerance))
                    pixels[x, y] = (r, g, b, min(a, alpha))

    alpha = rgba.getchannel('A').filter(ImageFilter.SMOOTH)
    rgba.putalpha(alpha)
    return rgba


def _remove_background_rembg(img: Image.Image) -> Image.Image | None:
    """Tente rembg (IA) si installé ; sinon None."""
    try:
        from rembg import remove
    except Exception:
        return None
    try:
        buf = io.BytesIO()
        img.convert('RGBA').save(buf, format='PNG')
        out = remove(buf.getvalue())
        result = Image.open(io.BytesIO(out))
        result.load()
        return result.convert('RGBA')
    except Exception as exc:
        logger.warning("rembg a échoué, repli heuristique : %s", exc)
        return None


def _downscale(img: Image.Image) -> Image.Image:
    w, h = img.size
    longest = max(w, h)
    if longest <= MAX_LOGO_SIDE:
        return img
    ratio = MAX_LOGO_SIDE / longest
    new_size = (max(1, int(w * ratio)), max(1, int(h * ratio)))
    return img.resize(new_size, Image.Resampling.LANCZOS)


def process_school_logo(uploaded: UploadedFile | BinaryIO | bytes, *, filename: str = '') -> ContentFile:
    """
    Convertit une image uploadée en PNG RGBA sans fond, prête pour les PDF.

    Returns:
        ContentFile nommé ``logo.png``
    """
    name = filename or getattr(uploaded, 'name', '') or 'logo'
    ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
    if ext and ext not in ALLOWED_LOGO_EXTENSIONS:
        raise LogoProcessingError(
            f"Extension « .{ext} » non supportée. "
            f"Utilisez : {', '.join(sorted(ALLOWED_LOGO_EXTENSIONS))}."
        )

    size = getattr(uploaded, 'size', None)
    if size is not None and size > MAX_LOGO_BYTES:
        raise LogoProcessingError("Le logo ne doit pas dépasser 10 Mo.")

    if hasattr(uploaded, 'read'):
        raw = uploaded.read()
        if hasattr(uploaded, 'seek'):
            uploaded.seek(0)
    else:
        raw = uploaded

    if not raw:
        raise LogoProcessingError("Fichier logo vide.")
    if len(raw) > MAX_LOGO_BYTES:
        raise LogoProcessingError("Le logo ne doit pas dépasser 10 Mo.")

    img = _open_image(raw)
    img = _downscale(img)

    processed = _remove_background_rembg(img)
    if processed is None:
        processed = _remove_background_heuristic(img)

    processed = processed.convert('RGBA')

    out = io.BytesIO()
    processed.save(out, format='PNG', optimize=True)
    out.seek(0)
    return ContentFile(out.read(), name='logo.png')


def school_logo_upload_to(instance, filename):
    """Chemin de stockage normalisé — toujours logo.png après traitement."""
    school_id = instance.pk or 'tmp'
    return f'logos/{school_id}/logo.png'
