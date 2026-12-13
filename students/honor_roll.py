"""
EduCore – Tableau d'honneur
Éligibilité (top N / moyenne mini) + PDF certificat ReportLab haute qualité.
4 modèles graphiques réellement distincts (prestige_royal, moderne_geometrique,
academique_classique, excellence_or), détourage automatique du fond du logo,
sceau officiel bilingue et charte aux couleurs de l'école.
Localisation FR/EN selon education_system (école / élève bilingue).
"""
from __future__ import annotations

import io
import logging
import math
from collections import deque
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
        if student_ids is not None:
            HonorRollAward.objects.filter(
                school=school,
                classe=classe,
                periode=periode,
            ).delete()
        return []

    HonorRollAward.objects.filter(
        school=school,
        classe=classe,
        periode=periode,
    ).exclude(student_id__in=[b.student_id for b in eligible]).delete()

    reason_common = (reason or '').strip()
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


# ─────────────────────────────────────────────────────────────────
# Utilitaires couleur & détourage automatique du logo
# ─────────────────────────────────────────────────────────────────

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

def _draw_honor_roll_page(c, award, page_w, page_h):
    """Dessine une page de certificat selon le modèle choisi par l'école."""
    from reportlab.lib.utils import ImageReader
    from schools.document_branding import get_school_logo_path
    from schools.document_i18n import (
        localize_periode_nom,
        resolve_honor_reason,
    )

    school = award.school
    student = award.student
    periode = award.periode
    classe = getattr(award, 'classe', None) or getattr(student, 'classe', None)
    en = is_document_english(school, student, classe=classe)
    L = honor_roll_labels(en)

    template = (getattr(school, 'honor_roll_template', 'prestige_royal') or 'prestige_royal').strip()

    # Palette personnalisée dérivée des couleurs de l'école
    default_primary = (0.07, 0.15, 0.30)   # #12264D
    default_accent = (0.76, 0.60, 0.24)    # #C2993D
    primary = _readable(
        _hex_rgb(getattr(school, 'theme_color', None), default_primary),
        target=0.32,
    )
    accent = _readable(
        _hex_rgb(getattr(school, 'theme_color_secondary', None), default_accent),
        target=0.46,
    )

    # Détourage automatique du logo pour qu'il épouse la charte du certificat
    logo_reader = None
    logo_file_path = get_school_logo_path(school)
    if logo_file_path:
        stripped = _prepare_transparent_logo(logo_file_path)
        if stripped is not None:
            logo_reader = ImageReader(stripped)
        else:
            try:
                logo_reader = ImageReader(logo_file_path)
            except Exception:
                logo_reader = None

    # Données communes préparées
    chips = []
    if award.moyenne is not None:
        chips.append((L['average'], f"{Decimal(award.moyenne):.2f}/20"))
    if award.rang:
        eff = f"/{award.effectif_classe}" if award.effectif_classe else ''
        chips.append((L['rank'], f"{award.rang}{eff}"))
    if award.mention:
        chips.append((L['mention'], translate_mention(award.mention, en=en)))

    ctx = {
        'c': c,
        'page_w': page_w,
        'page_h': page_h,
        'award': award,
        'school': school,
        'student': student,
        'periode': periode,
        'en': en,
        'L': L,
        'primary': primary,
        'accent': accent,
        'primary_soft': _mix(primary, (0.38, 0.42, 0.49), 0.35),
        'accent_soft': _mix(accent, (1, 1, 1), 0.86),
        'ivory': _mix(accent, (1, 1, 1), 0.96),
        'grey': (0.40, 0.44, 0.50),
        'logo_reader': logo_reader,
        'school_name': (school.name or L['school_fallback']).upper(),
        'city_phone': ' • '.join(p for p in (school.city or '', school.phone or '') if p),
        'motto': (getattr(school, 'motto', '') or '').strip(),
        'chips': chips,
        'info_line': '   •   '.join([
            f"{L['class']} : {award.classe.nom}",
            f"{L['period']} : {localize_periode_nom(periode.nom, en=en)}",
            f"{L['year']} : {periode.annee_scolaire}",
        ]),
        'reason': resolve_honor_reason(award),
        'issued': award.issued_at.strftime('%d/%m/%Y') if award.issued_at else '',
        'head_title': "The Principal / Head of School" if en else "Le Chef d'Établissement",
        'footer_text': L['footer'].format(
            school=school.name or L['school_fallback'],
            ref=str(award.uuid)[:8].upper(),
        ),
    }

    if template == 'moderne_geometrique':
        _render_moderne_geometrique(ctx)
    elif template == 'academique_classique':
        _render_academique_classique(ctx)
    elif template == 'excellence_or':
        _render_excellence_or(ctx)
    else:
        _render_prestige_royal(ctx)


# ── MODÈLE 1 : PRESTIGE ROYAL ────────────────────────────────────
def _render_prestige_royal(ctx):
    """
    Certificat Royal classique :
    - Fond parchemin ivoire + filigrane discret
    - Double cadre arrondi noble + arabesques d'angle dégagées
    - Logo transparent centré au sommet (sans boîte blanche)
    - Typographie Serif noble (Times-Bold / Times-BoldItalic)
    - Cartouches de mérite bordés or + sceau rosette classique
    """
    from reportlab.lib.units import mm

    c = ctx['c']
    page_w, page_h = ctx['page_w'], ctx['page_h']
    primary, accent = ctx['primary'], ctx['accent']
    ivory, grey = ctx['ivory'], ctx['grey']
    L = ctx['L']
    cx = page_w / 2
    m_out, m_in = 8 * mm, 12.5 * mm

    # Fond ivoire
    c.setFillColorRGB(*ivory)
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # Filigrane central subtil
    wm = _mix(accent, ivory, 0.90)
    c.saveState()
    c.setStrokeColorRGB(*wm)
    c.setLineWidth(1.0)
    c.circle(cx, page_h / 2, 42 * mm, stroke=1, fill=0)
    _draw_star(c, cx, page_h / 2, 22 * mm, 11 * mm, points=12, fill=wm)
    c.restoreState()

    # Double cadre royal + arabesques aux 4 coins
    c.setStrokeColorRGB(*primary)
    c.setLineWidth(2.6)
    c.roundRect(m_out, m_out, page_w - 2 * m_out, page_h - 2 * m_out, 7, stroke=1, fill=0)
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.1)
    c.roundRect(m_in, m_in, page_w - 2 * m_in, page_h - 2 * m_in, 4, stroke=1, fill=0)

    arm = 15 * mm
    for ox, oy, dx, dy in [
        (m_in, m_in, 1, 1),
        (page_w - m_in, m_in, -1, 1),
        (m_in, page_h - m_in, 1, -1),
        (page_w - m_in, page_h - m_in, -1, -1),
    ]:
        c.setStrokeColorRGB(*accent)
        c.setLineWidth(1.3)
        p = c.beginPath()
        p.moveTo(ox, oy + dy * arm)
        p.curveTo(ox + dx * (arm * 0.4), oy + dy * (arm * 0.4), ox + dx * (arm * 0.4), oy + dy * (arm * 0.4), ox + dx * arm, oy)
        c.drawPath(p, stroke=1, fill=0)
        _diamond(c, ox, oy, 2.4 * mm, fill=accent)

    # Logo transparent centré au sommet (sans fond blanc)
    y_logo = page_h - m_in - 14.5 * mm
    _draw_logo_centered(c, ctx['logo_reader'], cx, y_logo, 20 * mm, 20 * mm, primary, accent)

    # En-tête école sous le logo
    y_school = y_logo - 14.5 * mm
    c.setFillColorRGB(*primary)
    c.setFont('Times-Bold', 15)
    c.drawCentredString(cx, y_school, ctx['school_name'])

    y_meta = y_school - 4.8 * mm
    if ctx['city_phone']:
        c.setFillColorRGB(*grey)
        c.setFont('Helvetica', 8)
        c.drawCentredString(cx, y_meta, ctx['city_phone'])
        y_meta -= 4.0 * mm
    if ctx['motto']:
        c.setFillColorRGB(*ctx['primary_soft'])
        c.setFont('Times-Italic', 9.5)
        c.drawCentredString(cx, y_meta, f"« {ctx['motto']} »")
        y_meta -= 4.0 * mm

    # Filet ornemental
    y_sep = y_meta - 1.5 * mm
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(0.9)
    c.line(cx - 72 * mm, y_sep, cx - 10 * mm, y_sep)
    c.line(cx + 10 * mm, y_sep, cx + 72 * mm, y_sep)
    _diamond(c, cx, y_sep, 2.0 * mm, fill=accent)
    _diamond(c, cx - 10 * mm, y_sep, 1.1 * mm, fill=accent)
    _diamond(c, cx + 10 * mm, y_sep, 1.1 * mm, fill=accent)

    # Titre & nom de l'élève (Serif noble)
    c.setFillColorRGB(*primary)
    c.setFont('Times-Bold', 31)
    c.drawCentredString(cx, y_sep - 11.5 * mm, L['title'])

    c.setFillColorRGB(*accent)
    c.setFont('Times-Italic', 11.5)
    c.drawCentredString(cx, y_sep - 18.0 * mm, L['subtitle'])

    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 9)
    c.drawCentredString(cx, y_sep - 25.0 * mm, L['presented_to'])

    c.setFillColorRGB(*primary)
    c.setFont('Times-BoldItalic', 26)
    c.drawCentredString(cx, y_sep - 36.0 * mm, ctx['student'].nom_complet)

    y_line = y_sep - 41.0 * mm
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.0)
    c.line(cx - 78 * mm, y_line, cx + 78 * mm, y_line)

    # Pastilles de mérite
    chips = ctx['chips']
    chip_h, chip_w, chip_gap = 14 * mm, 48 * mm, 8 * mm
    y_chip = y_line - 6.5 * mm - chip_h
    if chips:
        total_w = len(chips) * chip_w + (len(chips) - 1) * chip_gap
        x = cx - total_w / 2
        for label, value in chips:
            c.setFillColorRGB(*ctx['accent_soft'])
            c.setStrokeColorRGB(*accent)
            c.setLineWidth(0.9)
            c.roundRect(x, y_chip, chip_w, chip_h, 3 * mm, stroke=1, fill=1)
            c.setFillColorRGB(*grey)
            c.setFont('Helvetica-Bold', 7)
            c.drawCentredString(x + chip_w / 2, y_chip + chip_h - 4.6 * mm, label.upper())
            c.setFillColorRGB(*primary)
            c.setFont('Times-Bold', 13)
            c.drawCentredString(x + chip_w / 2, y_chip + 3.6 * mm, value)
            x += chip_w + chip_gap

    # Classe · Période · Année + Motif
    y_info = y_chip - 6.5 * mm if chips else y_line - 9 * mm
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 9)
    c.drawCentredString(cx, y_info, ctx['info_line'])

    c.setFillColorRGB(*ctx['primary_soft'])
    _draw_wrapped_centered(
        c, ctx['reason'], cx, y_info - 7.5 * mm,
        max_width=165 * mm, font='Times-Italic', size=10.5, leading=13.5, max_lines=3,
    )

    # Sceau officiel (bas gauche, bien au-dessus de la bordure)
    _draw_ceremonial_seal(
        c, m_in + 26 * mm, m_in + 24 * mm,
        primary=primary, accent=accent, bg_color=ivory, en=ctx['en'], style='classic',
    )

    # Date & Signature
    y_sig = m_in + 21 * mm
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(0.8)
    c.line(cx - 28 * mm, y_sig, cx + 28 * mm, y_sig)
    c.line(page_w - m_in - 68 * mm, y_sig, page_w - m_in - 14 * mm, y_sig)

    c.setFillColorRGB(*primary)
    c.setFont('Helvetica-Bold', 8.5)
    c.drawCentredString(cx, y_sig - 4.5 * mm, f"{L['date']} — {ctx['issued']}")
    c.drawCentredString(page_w - m_in - 41 * mm, y_sig - 4.5 * mm, L['signature'])
    c.setFillColorRGB(*grey)
    c.setFont('Times-Italic', 8)
    c.drawCentredString(page_w - m_in - 41 * mm, y_sig - 8.5 * mm, ctx['head_title'])

    # Pied de page
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 6.8)
    c.drawCentredString(cx, m_in - 3.8 * mm, ctx['footer_text'])


# ── MODÈLE 2 : MODERNE ÉPURE (GÉOMÉTRIQUE / ART DÉCO) ────────────
def _render_moderne_geometrique(ctx):
    """
    Mise en page éditoriale moderne radicalement différente :
    - Fond blanc pur + large colonne verticale latérale gauche en `primary` + liseré `accent`
    - Contenu structuré aligné à gauche dans la zone principale
    - Logo transparent intégré dans la colonne latérale ou en-tête épuré
    - Barre de statistiques moderne à 3 colonnes séparées par filets verticaux
    - Sceau octogonal géométrique bicolore
    """
    from reportlab.lib.units import mm

    c = ctx['c']
    page_w, page_h = ctx['page_w'], ctx['page_h']
    primary, accent = ctx['primary'], ctx['accent']
    grey = ctx['grey']
    L = ctx['L']

    # Fond blanc pur
    c.setFillColorRGB(1, 1, 1)
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # Colonne latérale gauche architecturale
    band_w = 34 * mm
    c.setFillColorRGB(*primary)
    c.rect(0, 0, band_w, page_h, stroke=0, fill=1)
    # Liseré vertical d'accent
    c.setFillColorRGB(*accent)
    c.rect(band_w, 0, 2.2 * mm, page_h, stroke=0, fill=1)

    # Motifs géométriques subtils dans la bande latérale
    band_decor = _mix(primary, (1, 1, 1), 0.14)
    c.saveState()
    c.setStrokeColorRGB(*band_decor)
    c.setLineWidth(0.8)
    for k in range(5):
        y_g = 18 * mm + k * 42 * mm
        c.rect(5 * mm, y_g, band_w - 10 * mm, 28 * mm, stroke=1, fill=0)
    c.restoreState()

    # Sceau géométrique moderne centré dans le bas de la bande latérale
    _draw_ceremonial_seal(
        c, band_w / 2, 34 * mm,
        primary=_mix(primary, (0, 0, 0), 0.25),
        accent=accent, bg_color=primary, en=ctx['en'], style='modern',
    )

    # Cadre fin minimaliste sur la zone contenu droite
    left_x = band_w + 18 * mm
    right_x = page_w - 16 * mm
    content_w = right_x - left_x
    c.setStrokeColorRGB(*_mix(primary, (1, 1, 1), 0.82))
    c.setLineWidth(0.8)
    c.rect(band_w + 9 * mm, 10 * mm, page_w - band_w - 18 * mm, page_h - 20 * mm, stroke=1, fill=0)

    # En-tête moderne : Logo transparent à gauche + nom de l'école aligné à droite du logo
    y_top = page_h - 25 * mm
    has_logo = ctx['logo_reader'] is not None
    if has_logo:
        _draw_logo_centered(c, ctx['logo_reader'], left_x + 11 * mm, y_top, 20 * mm, 20 * mm, primary, accent)
        tx = left_x + 25 * mm
    else:
        tx = left_x

    c.setFillColorRGB(*primary)
    c.setFont('Helvetica-Bold', 14)
    c.drawString(tx, y_top + 4 * mm, ctx['school_name'])
    if ctx['city_phone']:
        c.setFillColorRGB(*grey)
        c.setFont('Helvetica', 8.5)
        c.drawString(tx, y_top - 1.5 * mm, ctx['city_phone'])
    if ctx['motto']:
        c.setFillColorRGB(*accent)
        c.setFont('Helvetica-Oblique', 8.5)
        c.drawString(tx, y_top - 6.5 * mm, f"« {ctx['motto']} »")

    # Trait d'accent horizontal fin
    y_rule = y_top - 14 * mm
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.8)
    c.line(left_x, y_rule, left_x + 42 * mm, y_rule)
    c.setStrokeColorRGB(*_mix(primary, (1, 1, 1), 0.85))
    c.setLineWidth(0.6)
    c.line(left_x + 44 * mm, y_rule, right_x, y_rule)

    # Étiquette catégorie + Titre majeur aligné à gauche
    c.setFillColorRGB(*accent)
    c.setFont('Helvetica-Bold', 9.5)
    c.drawString(left_x, y_rule - 10 * mm, L['subtitle'].upper())

    c.setFillColorRGB(*primary)
    c.setFont('Helvetica-Bold', 32)
    c.drawString(left_x, y_rule - 23 * mm, L['title'])

    # Bloc nom de l'élève
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 9.5)
    c.drawString(left_x, y_rule - 34 * mm, L['presented_to'])

    c.setFillColorRGB(*primary)
    c.setFont('Helvetica-Bold', 26)
    c.drawString(left_x, y_rule - 46 * mm, ctx['student'].nom_complet)

    # Ligne info classe / période / année
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica-Bold', 9.5)
    c.drawString(left_x, y_rule - 54 * mm, ctx['info_line'])

    # Barre de statistiques moderne (bande teintée + séparateurs verticaux)
    chips = ctx['chips']
    bar_h = 20 * mm
    y_bar = y_rule - 62 * mm - bar_h
    if chips:
        c.setFillColorRGB(*_mix(primary, (1, 1, 1), 0.94))
        c.roundRect(left_x, y_bar, content_w, bar_h, 3 * mm, stroke=0, fill=1)
        # Barre d'accent gauche sur le bloc stats
        c.setFillColorRGB(*accent)
        c.rect(left_x, y_bar, 1.8 * mm, bar_h, stroke=0, fill=1)

        col_w = content_w / len(chips)
        for idx, (label, value) in enumerate(chips):
            bx = left_x + idx * col_w
            if idx > 0:
                c.setStrokeColorRGB(*_mix(primary, (1, 1, 1), 0.82))
                c.setLineWidth(0.7)
                c.line(bx, y_bar + 3.5 * mm, bx, y_bar + bar_h - 3.5 * mm)
            c.setFillColorRGB(*grey)
            c.setFont('Helvetica-Bold', 7.5)
            c.drawString(bx + 7 * mm, y_bar + bar_h - 6.8 * mm, label.upper())
            c.setFillColorRGB(*primary)
            c.setFont('Helvetica-Bold', 14.5)
            c.drawString(bx + 7 * mm, y_bar + 4.8 * mm, value)

    # Motif / citation aligné à gauche
    y_reason = y_bar - 9 * mm if chips else y_rule - 66 * mm
    c.setFillColorRGB(*ctx['primary_soft'])
    _draw_wrapped_left(
        c, ctx['reason'], left_x, y_reason,
        max_width=content_w - 6 * mm, font='Helvetica-Oblique', size=10.5, leading=14.5, max_lines=3,
    )

    # Date & Signature en bas de la zone droite
    y_sig = 27 * mm
    c.setStrokeColorRGB(*_mix(primary, (1, 1, 1), 0.72))
    c.setLineWidth(0.9)
    c.line(left_x, y_sig, left_x + 62 * mm, y_sig)
    c.line(right_x - 68 * mm, y_sig, right_x, y_sig)

    c.setFillColorRGB(*primary)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(left_x, y_sig - 5 * mm, f"{L['date']} — {ctx['issued']}")
    c.drawRightString(right_x, y_sig - 5 * mm, L['signature'])
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica-Oblique', 8)
    c.drawRightString(right_x, y_sig - 9.5 * mm, ctx['head_title'])

    # Pied de page discret
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 6.8)
    c.drawString(left_x, 12.5 * mm, ctx['footer_text'])


# ── MODÈLE 3 : ACADÉMIQUE CLASSIQUE (DIPLÔME UNIVERSITAIRE) ──────
def _render_academique_classique(ctx):
    """
    Diplôme universitaire traditionnel :
    - Bandeau d'en-tête solennel plein `primary` en haut du cadre intérieur
    - Double logo transparent symétrique (gauche & droite) parfaitement centré dans le bandeau
    - Triple cadre concentrique + rosaces aux 4 coins inférieurs
    - Sceau universitaire double anneau perlé + rubans
    """
    from reportlab.lib.units import mm

    c = ctx['c']
    page_w, page_h = ctx['page_w'], ctx['page_h']
    primary, accent = ctx['primary'], ctx['accent']
    ivory, grey = ctx['ivory'], ctx['grey']
    accent_light = _mix(accent, (1, 1, 1), 0.55)
    L = ctx['L']
    cx = page_w / 2
    m_out, m_mid, m_in = 7 * mm, 9.5 * mm, 12 * mm

    # Fond parchemin très clair
    bg = _mix(primary, (1, 1, 1), 0.975)
    c.setFillColorRGB(*bg)
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # Triple cadre concentrique académique
    c.setStrokeColorRGB(*primary)
    c.setLineWidth(2.8)
    c.rect(m_out, m_out, page_w - 2 * m_out, page_h - 2 * m_out, stroke=1, fill=0)
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(0.9)
    c.rect(m_mid, m_mid, page_w - 2 * m_mid, page_h - 2 * m_mid, stroke=1, fill=0)
    c.setStrokeColorRGB(*primary)
    c.setLineWidth(0.6)
    c.rect(m_in, m_in, page_w - 2 * m_in, page_h - 2 * m_in, stroke=1, fill=0)

    # Bandeau d'en-tête solennel `primary` à l'intérieur du cadre
    header_h = 30 * mm
    header_y = page_h - m_in - header_h
    c.setFillColorRGB(*primary)
    c.rect(m_in, header_y, page_w - 2 * m_in, header_h, stroke=0, fill=1)
    # Filet doré sous le bandeau
    c.setFillColorRGB(*accent)
    c.rect(m_in, header_y - 1.4 * mm, page_w - 2 * m_in, 1.4 * mm, stroke=0, fill=1)

    # Double logo transparent symétrique dans le bandeau (parfaitement alignés verticalement)
    cy_hdr = header_y + header_h / 2
    _draw_logo_centered(c, ctx['logo_reader'], m_in + 18 * mm, cy_hdr, 19 * mm, 19 * mm, (1, 1, 1), accent_light)
    _draw_logo_centered(c, ctx['logo_reader'], page_w - m_in - 18 * mm, cy_hdr, 19 * mm, 19 * mm, (1, 1, 1), accent_light)

    # Nom de l'école & métadonnées en blanc / or dans le bandeau
    c.setFillColorRGB(1, 1, 1)
    c.setFont('Times-Bold', 16)
    c.drawCentredString(cx, cy_hdr + 3.5 * mm, ctx['school_name'])
    if ctx['city_phone']:
        c.setFillColorRGB(*_mix(primary, (1, 1, 1), 0.78))
        c.setFont('Helvetica', 8)
        c.drawCentredString(cx, cy_hdr - 2.5 * mm, ctx['city_phone'])
    if ctx['motto']:
        c.setFillColorRGB(*accent_light)
        c.setFont('Times-Italic', 9.2)
        c.drawCentredString(cx, cy_hdr - 8.2 * mm, f"« {ctx['motto']} »")

    # Rosaces aux 2 coins inférieurs du cadre
    for ox, oy in [(m_in, m_in), (page_w - m_in, m_in)]:
        c.setFillColorRGB(*bg)
        c.circle(ox, oy, 3.6 * mm, stroke=0, fill=1)
        c.setStrokeColorRGB(*accent)
        c.setLineWidth(1.0)
        c.circle(ox, oy, 3.6 * mm, stroke=1, fill=0)
        _draw_star(c, ox, oy, 2.7 * mm, 1.3 * mm, points=8, fill=accent)

    # Corps du diplôme
    y_title = header_y - 15 * mm
    c.setFillColorRGB(*primary)
    c.setFont('Times-Bold', 30)
    c.drawCentredString(cx, y_title, L['title'])

    c.setFillColorRGB(*accent)
    c.setFont('Helvetica-Bold', 9.5)
    c.drawCentredString(cx, y_title - 6.8 * mm, L['subtitle'].upper())

    c.setFillColorRGB(*grey)
    c.setFont('Times-Italic', 10.5)
    c.drawCentredString(cx, y_title - 14.5 * mm, L['presented_to'])

    # Cartouche solennel pour le nom de l'élève
    name_y = y_title - 26.5 * mm
    c.setFillColorRGB(*primary)
    c.setFont('Times-Bold', 25)
    c.drawCentredString(cx, name_y, ctx['student'].nom_complet)

    c.setStrokeColorRGB(*primary)
    c.setLineWidth(0.7)
    c.line(cx - 85 * mm, name_y - 4 * mm, cx + 85 * mm, name_y - 4 * mm)
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.2)
    c.line(cx - 50 * mm, name_y - 5.5 * mm, cx + 50 * mm, name_y - 5.5 * mm)

    # Classe · Période · Année
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica-Bold', 9)
    c.drawCentredString(cx, name_y - 12.5 * mm, ctx['info_line'])

    # 3 pastilles académiques à double bordure
    chips = ctx['chips']
    chip_h, chip_w, chip_gap = 14.5 * mm, 50 * mm, 8 * mm
    y_chip = name_y - 17.5 * mm - chip_h
    if chips:
        total_w = len(chips) * chip_w + (len(chips) - 1) * chip_gap
        x = cx - total_w / 2
        for label, value in chips:
            c.setFillColorRGB(1, 1, 1)
            c.setStrokeColorRGB(*primary)
            c.setLineWidth(1.0)
            c.rect(x, y_chip, chip_w, chip_h, stroke=1, fill=1)
            c.setStrokeColorRGB(*accent)
            c.setLineWidth(0.6)
            c.rect(x + 1.2 * mm, y_chip + 1.2 * mm, chip_w - 2.4 * mm, chip_h - 2.4 * mm, stroke=1, fill=0)
            c.setFillColorRGB(*grey)
            c.setFont('Helvetica-Bold', 6.8)
            c.drawCentredString(x + chip_w / 2, y_chip + chip_h - 5.0 * mm, label.upper())
            c.setFillColorRGB(*primary)
            c.setFont('Times-Bold', 13)
            c.drawCentredString(x + chip_w / 2, y_chip + 3.4 * mm, value)
            x += chip_w + chip_gap

    # Motif
    y_reason = y_chip - 7 * mm if chips else name_y - 22 * mm
    c.setFillColorRGB(*ctx['primary_soft'])
    _draw_wrapped_centered(
        c, ctx['reason'], cx, y_reason,
        max_width=165 * mm, font='Times-Italic', size=10.5, leading=13.5, max_lines=3,
    )

    # Sceau universitaire double anneau (bas gauche)
    _draw_ceremonial_seal(
        c, m_in + 26 * mm, m_in + 24 * mm,
        primary=primary, accent=accent, bg_color=bg, en=ctx['en'], style='academic',
    )

    # Date & Signature
    y_sig = m_in + 21 * mm
    c.setStrokeColorRGB(*primary)
    c.setLineWidth(0.8)
    c.line(cx - 28 * mm, y_sig, cx + 28 * mm, y_sig)
    c.line(page_w - m_in - 68 * mm, y_sig, page_w - m_in - 14 * mm, y_sig)

    c.setFillColorRGB(*primary)
    c.setFont('Times-Bold', 9.5)
    c.drawCentredString(cx, y_sig - 4.5 * mm, f"{L['date']} — {ctx['issued']}")
    c.drawCentredString(page_w - m_in - 41 * mm, y_sig - 4.5 * mm, L['signature'])
    c.setFillColorRGB(*grey)
    c.setFont('Times-Italic', 8)
    c.drawCentredString(page_w - m_in - 41 * mm, y_sig - 8.5 * mm, ctx['head_title'])

    # Pied de page
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 6.8)
    c.drawCentredString(cx, m_in - 4.2 * mm, ctx['footer_text'])


# ── MODÈLE 4 : EXCELLENCE OR (GALA & LAURIERS) ───────────────────
def _render_excellence_or(ctx):
    """
    Certificat de Gala / Distinction Or :
    - Fond crème doré chaleureux + coins diagonaux prestigieux `primary` bordés or
    - Triple cadre doré lumineux
    - Logo transparent centré flanqué de filets dorés + lauriers vectoriels
    - Pastilles bicolores (bandeau supérieur `primary` texte blanc + valeur sur fond clair)
    - Médaille d'or rayonnante avec lauriers (bas gauche)
    """
    from reportlab.lib.units import mm

    c = ctx['c']
    page_w, page_h = ctx['page_w'], ctx['page_h']
    primary, accent = ctx['primary'], ctx['accent']
    grey = ctx['grey']
    L = ctx['L']
    cx = page_w / 2
    m_out, m_in = 8 * mm, 12.5 * mm

    # Fond crème doré subtil
    cream = _mix(accent, (1.0, 0.99, 0.96), 0.93)
    c.setFillColorRGB(*cream)
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # Coins diagonaux prestigieux en `primary` + bordure or
    tri = 28 * mm
    for ox, oy, sx, sy in [
        (0, 0, 1, 1),
        (page_w, 0, -1, 1),
        (0, page_h, 1, -1),
        (page_w, page_h, -1, -1),
    ]:
        p = c.beginPath()
        p.moveTo(ox, oy)
        p.lineTo(ox + sx * tri, oy)
        p.lineTo(ox, oy + sy * tri)
        p.close()
        c.setFillColorRGB(*primary)
        c.drawPath(p, stroke=0, fill=1)

        c.setStrokeColorRGB(*accent)
        c.setLineWidth(2.0)
        c.line(ox + sx * (tri + 2.5 * mm), oy, ox, oy + sy * (tri + 2.5 * mm))

    # Triple cadre doré lumineux
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(2.6)
    c.rect(m_out, m_out, page_w - 2 * m_out, page_h - 2 * m_out, stroke=1, fill=0)
    c.setStrokeColorRGB(*primary)
    c.setLineWidth(0.7)
    c.rect(m_out + 2.2 * mm, m_out + 2.2 * mm, page_w - 2 * (m_out + 2.2 * mm), page_h - 2 * (m_out + 2.2 * mm), stroke=1, fill=0)
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.0)
    c.rect(m_in, m_in, page_w - 2 * m_in, page_h - 2 * m_in, stroke=1, fill=0)

    # Logo transparent centré au sommet flanqué de branches / étoiles dorées
    y_logo = page_h - m_in - 13.5 * mm
    _draw_logo_centered(c, ctx['logo_reader'], cx, y_logo, 19 * mm, 19 * mm, primary, accent)
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.0)
    c.line(cx - 64 * mm, y_logo, cx - 16 * mm, y_logo)
    c.line(cx + 16 * mm, y_logo, cx + 64 * mm, y_logo)
    _draw_star(c, cx - 67 * mm, y_logo, 2.4 * mm, 1.1 * mm, points=5, fill=accent)
    _draw_star(c, cx + 67 * mm, y_logo, 2.4 * mm, 1.1 * mm, points=5, fill=accent)

    # Nom école + devise
    y_school = y_logo - 13.5 * mm
    c.setFillColorRGB(*primary)
    c.setFont('Helvetica-Bold', 14.5)
    c.drawCentredString(cx, y_school, ctx['school_name'])

    y_meta = y_school - 4.5 * mm
    if ctx['city_phone']:
        c.setFillColorRGB(*grey)
        c.setFont('Helvetica', 8)
        c.drawCentredString(cx, y_meta, ctx['city_phone'])
        y_meta -= 3.8 * mm
    if ctx['motto']:
        c.setFillColorRGB(*accent)
        c.setFont('Times-Italic', 9.2)
        c.drawCentredString(cx, y_meta, f"« {ctx['motto']} »")
        y_meta -= 3.8 * mm

    # Ruban titre central doré
    y_title = y_meta - 11.5 * mm
    c.setFillColorRGB(*accent)
    c.setFont('Times-Bold', 31)
    c.drawCentredString(cx, y_title, L['title'])

    # Pilule sous-titre
    sub_w = max(86 * mm, c.stringWidth(L['subtitle'].upper(), 'Helvetica-Bold', 8.5) + 18 * mm)
    sub_h = 6.5 * mm
    c.setFillColorRGB(*primary)
    c.roundRect(cx - sub_w / 2, y_title - 9.2 * mm, sub_w, sub_h, 3.2 * mm, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont('Helvetica-Bold', 8.2)
    c.drawCentredString(cx, y_title - 7.0 * mm, L['subtitle'].upper())

    # Nom de l'élève entouré de lauriers dorés
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 9)
    c.drawCentredString(cx, y_title - 16.5 * mm, L['presented_to'])

    name_y = y_title - 28.5 * mm
    c.setFillColorRGB(*primary)
    c.setFont('Times-BoldItalic', 27)
    c.drawCentredString(cx, name_y, ctx['student'].nom_complet)

    # Ligne d'honneur sous le nom
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.4)
    c.line(cx - 82 * mm, name_y - 4.5 * mm, cx + 82 * mm, name_y - 4.5 * mm)
    _draw_star(c, cx, name_y - 4.5 * mm, 2.2 * mm, 1.0 * mm, points=5, fill=accent)

    # Pastilles bicolores (tête `primary` + corps clair)
    chips = ctx['chips']
    chip_h, chip_w, chip_gap = 15.5 * mm, 50 * mm, 8 * mm
    y_chip = name_y - 10 * mm - chip_h
    if chips:
        total_w = len(chips) * chip_w + (len(chips) - 1) * chip_gap
        x = cx - total_w / 2
        head_h = 5.6 * mm
        for label, value in chips:
            c.setFillColorRGB(1, 1, 1)
            c.setStrokeColorRGB(*accent)
            c.setLineWidth(1.0)
            c.roundRect(x, y_chip, chip_w, chip_h, 2.5 * mm, stroke=1, fill=1)
            # En-tête bicolore
            c.setFillColorRGB(*primary)
            c.roundRect(x, y_chip + chip_h - head_h, chip_w, head_h, 2.5 * mm, stroke=0, fill=1)
            c.rect(x, y_chip + chip_h - head_h, chip_w, 2.5 * mm, stroke=0, fill=1)
            c.setFillColorRGB(1, 1, 1)
            c.setFont('Helvetica-Bold', 6.8)
            c.drawCentredString(x + chip_w / 2, y_chip + chip_h - 4.0 * mm, label.upper())
            c.setFillColorRGB(*primary)
            c.setFont('Helvetica-Bold', 13)
            c.drawCentredString(x + chip_w / 2, y_chip + 3.2 * mm, value)
            x += chip_w + chip_gap

    # Classe · Période · Année + Motif
    y_info = y_chip - 6.5 * mm if chips else name_y - 14 * mm
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica-Bold', 9)
    c.drawCentredString(cx, y_info, ctx['info_line'])

    c.setFillColorRGB(*ctx['primary_soft'])
    _draw_wrapped_centered(
        c, ctx['reason'], cx, y_info - 7 * mm,
        max_width=165 * mm, font='Times-Italic', size=10.5, leading=13.5, max_lines=3,
    )

    # Médaille d'or avec lauriers (bas gauche)
    _draw_ceremonial_seal(
        c, m_in + 26 * mm, m_in + 24 * mm,
        primary=primary, accent=accent, bg_color=cream, en=ctx['en'], style='gold_medal',
    )

    # Date & Signature
    y_sig = m_in + 21 * mm
    c.setStrokeColorRGB(*accent)
    c.setLineWidth(1.0)
    c.line(cx - 28 * mm, y_sig, cx + 28 * mm, y_sig)
    c.line(page_w - m_in - 68 * mm, y_sig, page_w - m_in - 14 * mm, y_sig)

    c.setFillColorRGB(*primary)
    c.setFont('Helvetica-Bold', 8.8)
    c.drawCentredString(cx, y_sig - 4.5 * mm, f"{L['date']} — {ctx['issued']}")
    c.drawCentredString(page_w - m_in - 41 * mm, y_sig - 4.5 * mm, L['signature'])
    c.setFillColorRGB(*grey)
    c.setFont('Times-Italic', 8)
    c.drawCentredString(page_w - m_in - 41 * mm, y_sig - 8.5 * mm, ctx['head_title'])

    # Pied de page
    c.setFillColorRGB(*grey)
    c.setFont('Helvetica', 6.8)
    c.drawCentredString(cx, m_in - 3.8 * mm, ctx['footer_text'])
