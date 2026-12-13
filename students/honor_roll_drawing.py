"""Primitives de dessin PDF ReportLab pour les tableaux d'honneur bilingues.

Inclut la gestion des couleurs, le détourage automatique de logo sur fond uni,
les sceaux cérémoniels, lauriers, étoiles et le rendu typographique multi-lignes.
"""
from __future__ import annotations

from collections import deque
import io
import logging
import math
from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth

logger = logging.getLogger('educore')


def _hex_rgb(value, default):
    """#RRGGBB (ou #RGB) → tuple float 0..1 ; retourne `default` si invalide."""
    if not isinstance(value, str):
        return default
    v = value.strip().lstrip('#')
    if len(v) == 3:
        v = ''.join(ch * 2 for ch in v)
    if len(v) != 6:
        return default
    try:
        return tuple(int(v[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return default


def _luminance(rgb):
    r, g, b = rgb
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _readable(rgb, target=0.32):
    """Assombrit une couleur trop claire pour rester lisible en texte/traits."""
    lum = _luminance(rgb)
    if lum <= target:
        return rgb
    factor = target / lum
    return tuple(min(1.0, c * factor) for c in rgb)


def _tint(rgb, amount):
    """Mélange avec le blanc : amount=0 → blanc pur, 1 → couleur d'origine."""
    return tuple(c * amount + (1 - amount) for c in rgb)


def _mix(a, b, amount):
    """Mélange a→b : amount=0 → a, 1 → b."""
    return tuple(a[i] * (1 - amount) + b[i] * amount for i in range(3))


def _prepare_transparent_logo(logo_path: str | Path) -> io.BytesIO | None:
    """
    Charge le logo de l'école et supprime automatiquement son arrière-plan uni
    (blanc, gris clair ou couleur uniforme détectée sur les bords) via un
    flood-fill depuis le périmètre avec lissage progressif des contours.

    - Préserve l'intérieur du blason (les zones blanches internes ne sont pas effacées).
    - Si le logo possède déjà un canal alpha transparent sur les bords, il est conservé tel quel.
    - Recadre les marges transparentes inutiles pour un centrage optique parfait.
    """
    if not logo_path:
        return None
    try:
        from PIL import Image
    except ImportError:
        return None

    try:
        img = Image.open(logo_path).convert('RGBA')
        # Redimensionner si très grand pour garder un PDF léger et rapide
        max_dim = 512
        if max(img.size) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        w, h = img.size
        if w < 4 or h < 4:
            return None

        px = img.load()

        # Vérifier si les bords sont déjà majoritairement transparents
        border_coords = (
            [(x, 0) for x in range(w)]
            + [(x, h - 1) for x in range(w)]
            + [(0, y) for y in range(1, h - 1)]
            + [(w - 1, y) for y in range(1, h - 1)]
        )
        transparent_border = sum(1 for x, y in border_coords if px[x, y][3] < 200)
        already_transparent = transparent_border > len(border_coords) * 0.20

        if not already_transparent:
            # Échantillonner la couleur dominante des 4 coins
            corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
            bg_r = sum(p[0] for p in corners) / 4.0
            bg_g = sum(p[1] for p in corners) / 4.0
            bg_b = sum(p[2] for p in corners) / 4.0

            def color_dist(p):
                dr = p[0] - bg_r
                dg = p[1] - bg_g
                db = p[2] - bg_b
                return math.sqrt(dr * dr + dg * dg + db * db)

            # Vérifier que les coins sont cohérents (fond uniforme ou quasi-blanc)
            is_near_white = (bg_r > 215 and bg_g > 215 and bg_b > 215)
            corners_coherent = sum(1 for p in corners if color_dist(p) < 48) >= 3

            if is_near_white or corners_coherent:
                hard_tol = 36.0
                soft_tol = 64.0
                visited = bytearray(w * h)
                queue = deque()

                for x, y in border_coords:
                    idx = y * w + x
                    if not visited[idx] and color_dist(px[x, y]) <= soft_tol:
                        visited[idx] = 1
                        queue.append((x, y))

                while queue:
                    cx_p, cy_p = queue.popleft()
                    r, g, b, a = px[cx_p, cy_p]
                    d = color_dist((r, g, b, a))
                    if d <= hard_tol:
                        px[cx_p, cy_p] = (r, g, b, 0)
                        for nx, ny in ((cx_p - 1, cy_p), (cx_p + 1, cy_p), (cx_p, cy_p - 1), (cx_p, cy_p + 1)):
                            if 0 <= nx < w and 0 <= ny < h:
                                nidx = ny * w + nx
                                if not visited[nidx]:
                                    nd = color_dist(px[nx, ny])
                                    if nd <= soft_tol:
                                        visited[nidx] = 1
                                        queue.append((nx, ny))
                    else:
                        # Contour anti-aliasé progressif
                        ratio = (d - hard_tol) / max(1.0, (soft_tol - hard_tol))
                        new_a = int(a * max(0.0, min(1.0, ratio)))
                        px[cx_p, cy_p] = (r, g, b, new_a)

        # Recadrer sur le contenu visible
        bbox = img.getbbox()
        if bbox:
            pad = 2
            x0 = max(0, bbox[0] - pad)
            y0 = max(0, bbox[1] - pad)
            x1 = min(w, bbox[2] + pad)
            y1 = min(h, bbox[3] + pad)
            img = img.crop((x0, y0, x1, y1))

        out = io.BytesIO()
        img.save(out, format='PNG')
        out.seek(0)
        return out
    except Exception as exc:
        logger.warning("Détourage logo tableau d'honneur échoué : %s", exc)
        return None


# ─────────────────────────────────────────────────────────────────
# Primitives graphiques vectorielles partagées
# ─────────────────────────────────────────────────────────────────

def _diamond(c, x, y, r, fill):
    c.setFillColorRGB(*fill)
    p = c.beginPath()
    p.moveTo(x, y + r)
    p.lineTo(x + r, y)
    p.lineTo(x, y - r)
    p.lineTo(x - r, y)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def _draw_star(c, x, y, r_out, r_in, points=8, fill=(0.8, 0.65, 0.25)):
    c.setFillColorRGB(*fill)
    p = c.beginPath()
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        angle = i * math.pi / points
        px = x + r * math.sin(angle)
        py = y + r * math.cos(angle)
        if i == 0:
            p.moveTo(px, py)
        else:
            p.lineTo(px, py)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def _draw_laurel_arc(c, cx, cy, radius, color, side=1):
    """Dessine une branche de laurier minimaliste (side=-1 gauche, +1 droite)."""
    c.saveState()
    c.setStrokeColorRGB(*color)
    c.setFillColorRGB(*color)
    c.setLineWidth(0.9)
    # Tige courbe
    steps = 7
    pts = []
    for i in range(steps + 1):
        # Angle de -55° à +55°
        ang = math.radians(-52 + (104 * i / steps))
        px = cx + side * radius * math.cos(ang)
        py = cy + radius * math.sin(ang)
        pts.append((px, py, ang))
    p = c.beginPath()
    p.moveTo(pts[0][0], pts[0][1])
    for px, py, _ in pts[1:]:
        p.lineTo(px, py)
    c.drawPath(p, stroke=1, fill=0)
    # Petites feuilles le long de la tige
    for px, py, ang in pts[1:-1]:
        leaf_len = 2.6
        lx = px + side * leaf_len * math.cos(ang + side * 0.55)
        ly = py + leaf_len * math.sin(ang + side * 0.55)
        c.line(px, py, lx, ly)
        c.circle(lx, ly, 0.9, stroke=0, fill=1)
    c.restoreState()


def _draw_logo_centered(c, logo_reader, cx, cy, max_w, max_h, fallback_primary, fallback_accent):
    """Dessine le logo transparent centré en (cx, cy) sans aucun fond blanc."""
    if logo_reader is not None:
        try:
            c.drawImage(
                logo_reader,
                cx - max_w / 2,
                cy - max_h / 2,
                width=max_w,
                height=max_h,
                preserveAspectRatio=True,
                anchor='c',
                mask='auto',
            )
            return True
        except Exception as exc:
            logger.warning("Rendu logo tableau d'honneur échoué : %s", exc)

    # Emblème vectoriel discret si l'école n'a pas encore téléversé de logo
    r = min(max_w, max_h) * 0.42
    c.saveState()
    c.setStrokeColorRGB(*fallback_accent)
    c.setLineWidth(1.3)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.setStrokeColorRGB(*fallback_primary)
    c.setLineWidth(0.6)
    c.circle(cx, cy, r * 0.80, stroke=1, fill=0)
    _draw_star(c, cx, cy, r * 0.58, r * 0.28, points=8, fill=fallback_accent)
    c.restoreState()
    return False


def _draw_ceremonial_seal(c, x, y, *, primary, accent, bg_color, en=False, style='classic'):
    """
    Sceau officiel d'excellence net, lisible et bien proportionné.
    Ne déborde jamais sur le cadre inférieur.
    Styles : 'classic' (rosette + rubans), 'modern' (octogone géométrique),
             'academic' (double anneau universitaire), 'gold_medal' (médaille lauriers).
    """
    from reportlab.lib.units import mm

    line1 = "ACADEMIC" if en else "EXCELLENCE"
    line2 = "EXCELLENCE" if en else "ACADÉMIQUE"
    line3 = "OFFICIAL" if en else "OFFICIEL"
    accent_dark = _mix(accent, primary, 0.35)
    accent_light = _mix(accent, (1.0, 0.92, 0.60), 0.45)

    c.saveState()

    if style == 'modern':
        # Sceau octogonal géométrique Art Déco (sans rubans chargés)
        r_out = 12.5 * mm
        r_in = 10.2 * mm
        for r, stroke_c, lw, fill_c in [
            (r_out, accent, 1.5, primary),
            (r_in, accent_light, 0.7, None),
        ]:
            p = c.beginPath()
            for i in range(8):
                ang = math.radians(22.5 + i * 45)
                px = x + r * math.cos(ang)
                py = y + r * math.sin(ang)
                if i == 0:
                    p.moveTo(px, py)
                else:
                    p.lineTo(px, py)
            p.close()
            if fill_c:
                c.setFillColorRGB(*fill_c)
            c.setStrokeColorRGB(*stroke_c)
            c.setLineWidth(lw)
            c.drawPath(p, stroke=1, fill=1 if fill_c else 0)

        _draw_star(c, x, y + 5.6 * mm, 2.0 * mm, 0.9 * mm, points=5, fill=accent_light)
        c.setFillColorRGB(1, 1, 1)
        c.setFont('Helvetica-Bold', 5.8)
        c.drawCentredString(x, y + 1.0 * mm, line1)
        c.setFillColorRGB(*accent_light)
        c.setFont('Helvetica-Bold', 5.8)
        c.drawCentredString(x, y - 2.2 * mm, line2)
        c.setFillColorRGB(1, 1, 1)
        c.setFont('Helvetica', 4.6)
        c.drawCentredString(x, y - 5.8 * mm, f"• {line3} •")
        c.restoreState()
        return

    # Rubans élégants bicolores (pour classic, academic, gold_medal)
    # Restent dans un rayon de 15mm sous y (ne touchent jamais le cadre)
    rib_top = y - 6.5 * mm
    rib_bot = y - 16.5 * mm
    rib_notch = y - 13.8 * mm
    for side, col in [(-1, accent_dark), (1, accent)]:
        p = c.beginPath()
        p.moveTo(x + side * 1.2 * mm, rib_top)
        p.lineTo(x + side * 5.8 * mm, rib_top)
        p.lineTo(x + side * 8.2 * mm, rib_bot)
        p.lineTo(x + side * 4.5 * mm, rib_notch)
        p.lineTo(x + side * 1.0 * mm, rib_bot)
        p.close()
        c.setFillColorRGB(*col)
        c.drawPath(p, stroke=0, fill=1)

    if style == 'academic':
        # Sceau universitaire double anneau + couronne de perles
        c.setFillColorRGB(*primary)
        c.circle(x, y, 11.8 * mm, stroke=0, fill=1)
        c.setStrokeColorRGB(*accent_light)
        c.setLineWidth(1.2)
        c.circle(x, y, 11.2 * mm, stroke=1, fill=0)
        # Couronne de 24 perles dorées
        c.setFillColorRGB(*accent_light)
        for i in range(24):
            ang = i * (2 * math.pi / 24)
            c.circle(x + 9.6 * mm * math.cos(ang), y + 9.6 * mm * math.sin(ang), 0.45 * mm, stroke=0, fill=1)
        c.setStrokeColorRGB(*accent)
        c.setLineWidth(0.7)
        c.circle(x, y, 8.2 * mm, stroke=1, fill=0)

        _draw_star(c, x, y + 5.0 * mm, 1.7 * mm, 0.8 * mm, points=5, fill=accent_light)
        c.setFillColorRGB(1, 1, 1)
        c.setFont('Times-Bold', 5.8)
        c.drawCentredString(x, y + 0.8 * mm, line1)
        c.setFillColorRGB(*accent_light)
        c.setFont('Times-Bold', 5.6)
        c.drawCentredString(x, y - 2.2 * mm, line2)
        c.setFillColorRGB(1, 1, 1)
        c.setFont('Helvetica-Bold', 4.4)
        c.drawCentredString(x, y - 5.5 * mm, line3)

    elif style == 'gold_medal':
        # Médaille d'or rayonnante + lauriers
        _draw_star(c, x, y, 12.6 * mm, 11.0 * mm, points=28, fill=accent)
        c.setFillColorRGB(*accent_light)
        c.circle(x, y, 10.6 * mm, stroke=0, fill=1)
        c.setFillColorRGB(*accent)
        c.circle(x, y, 9.6 * mm, stroke=0, fill=1)
        c.setStrokeColorRGB(*bg_color)
        c.setLineWidth(0.8)
        c.circle(x, y, 8.4 * mm, stroke=1, fill=0)

        _draw_laurel_arc(c, x, y, 6.9 * mm, primary, side=-1)
        _draw_laurel_arc(c, x, y, 6.9 * mm, primary, side=1)

        _draw_star(c, x, y + 4.8 * mm, 1.7 * mm, 0.8 * mm, points=5, fill=primary)
        c.setFillColorRGB(*primary)
        c.setFont('Helvetica-Bold', 5.5)
        c.drawCentredString(x, y + 0.8 * mm, line1)
        c.drawCentredString(x, y - 2.0 * mm, line2)
        c.setFillColorRGB(1, 1, 1)
        c.setFont('Helvetica-Bold', 4.4)
        c.drawCentredString(x, y - 5.2 * mm, line3)

    else:
        # 'classic' (Prestige Royal) : rosette dorée + cœur bicolore gravé
        _draw_star(c, x, y, 12.2 * mm, 10.8 * mm, points=24, fill=accent_dark)
        c.setFillColorRGB(*accent)
        c.circle(x, y, 10.4 * mm, stroke=0, fill=1)
        c.setFillColorRGB(*primary)
        c.circle(x, y, 8.8 * mm, stroke=0, fill=1)
        c.setStrokeColorRGB(*accent_light)
        c.setLineWidth(0.75)
        c.circle(x, y, 7.8 * mm, stroke=1, fill=0)

        _draw_star(c, x, y + 4.6 * mm, 1.7 * mm, 0.8 * mm, points=5, fill=accent_light)
        c.setFillColorRGB(1, 1, 1)
        c.setFont('Helvetica-Bold', 5.4)
        c.drawCentredString(x, y + 0.8 * mm, line1)
        c.setFillColorRGB(*accent_light)
        c.setFont('Helvetica-Bold', 5.4)
        c.drawCentredString(x, y - 2.1 * mm, line2)
        c.setFillColorRGB(1, 1, 1)
        c.setFont('Helvetica', 4.3)
        c.drawCentredString(x, y - 5.1 * mm, line3)

    c.restoreState()


def _draw_wrapped_centered(c, text, x, y, *, max_width, font, size, leading, max_lines=4):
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
    lines = lines[:max_lines]
    for i, line in enumerate(lines):
        c.drawCentredString(x, y - i * leading, line)


def _draw_wrapped_left(c, text, x, y, *, max_width, font, size, leading, max_lines=4):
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
    lines = lines[:max_lines]
    for i, line in enumerate(lines):
        c.drawString(x, y - i * leading, line)


# ─────────────────────────────────────────────────────────────────
# Orchestrateur & 4 modèles graphiques distincts
# ─────────────────────────────────────────────────────────────────

