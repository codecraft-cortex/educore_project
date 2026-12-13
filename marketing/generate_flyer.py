#!/usr/bin/env python3
"""
Générateur de flyer imprimable haute définition (A4 & A5, 300 DPI) pour EduCore.
Produit :
  - marketing/EduCore_Flyer_A4.pdf
  - marketing/EduCore_Flyer_A5.pdf
  - marketing/EduCore_Flyer_Preview.png
"""
from __future__ import annotations

import io
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from reportlab.lib.pagesizes import A4, A5
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / 'marketing'
LOGO_PATH = ROOT / 'frontend' / 'src' / 'assets' / 'EduCore_Logo_Transparent.png'
HERO_PHOTO_PATH = ROOT / 'frontend' / 'src' / 'assets' / 'highschool-hero.jpg'

WHATSAPP_URL = 'https://wa.me/message/JHAVLCBOVFXGI1'
WEBSITE_URL = 'https://myeducoreapp.com'
PHONE_DISPLAY = '+237 671 48 57 18'
EMAIL_DISPLAY = 'contact@myeducoreapp.com'

# Enregistrement polices NotoSans (accents FR parfaits)
FONT_DIR = Path('/usr/share/fonts/truetype/noto')
pdfmetrics.registerFont(TTFont('Noto', str(FONT_DIR / 'NotoSans-Regular.ttf')))
pdfmetrics.registerFont(TTFont('Noto-Bold', str(FONT_DIR / 'NotoSans-Bold.ttf')))
pdfmetrics.registerFont(TTFont('Noto-Italic', str(FONT_DIR / 'NotoSans-Italic.ttf')))
pdfmetrics.registerFont(TTFont('Noto-BoldItalic', str(FONT_DIR / 'NotoSans-BoldItalic.ttf')))


def _hex(h: str):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# Charte graphique EduCore
NAVY_DEEP = _hex('#07122B')
NAVY = _hex('#0F214D')
BLUE = _hex('#1B4FD8')
BLUE_LIGHT = _hex('#3B82F6')
EMERALD = _hex('#10B981')
EMERALD_BRIGHT = _hex('#34D399')
WHATSAPP_GREEN = _hex('#16A34A')
GOLD = _hex('#F59E0B')
GOLD_SOFT = _hex('#FEF3C7')
WHITE = (1.0, 1.0, 1.0)
SLATE_LIGHT = _hex('#CBD5E1')
SLATE_DARK = _hex('#0F172A')
SLATE_MUTED = _hex('#475569')


def _build_hero_backdrop(width_px=1654, height_px=1120) -> io.BytesIO:
    """
    Prépare l'image d'arrière-plan supérieure façon affiche moderne (style IMG_8493) :
    photo du campus traitée bleu/nuit avec fondu progressif parfait vers #07122B en bas
    et diagonale graphique subtile (style IMG_8492).
    """
    base = Image.new('RGBA', (width_px, height_px), (7, 18, 43, 255))
    if HERO_PHOTO_PATH.exists():
        photo = Image.open(HERO_PHOTO_PATH).convert('RGBA')
        # Recadrage cover
        target_ratio = width_px / height_px
        src_ratio = photo.width / photo.height
        if src_ratio > target_ratio:
            new_w = int(photo.height * target_ratio)
            left = (photo.width - new_w) // 2
            photo = photo.crop((left, 0, left + new_w, photo.height))
        else:
            new_h = int(photo.width / target_ratio)
            top = (photo.height - new_h) // 2
            photo = photo.crop((0, top, photo.width, top + new_h))
        photo = photo.resize((width_px, height_px), Image.Resampling.LANCZOS)
        photo = ImageEnhance.Color(photo).enhance(0.85)
        photo = ImageEnhance.Brightness(photo).enhance(0.72)
        photo = photo.filter(ImageFilter.GaussianBlur(radius=1.2))
        base = Image.alpha_composite(base, photo)

    # Voile bleu EduCore + fondu vertical vers NAVY_DEEP (#07122B)
    overlay = Image.new('RGBA', (width_px, height_px), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for y in range(height_px):
        t = y / max(1, height_px - 1)
        # Haut : bleu nuit semi-transparent ; Bas : opaque #07122B
        if t < 0.35:
            alpha = int(135 + t * 140)
            r, g, b = 15, 39, 98
        else:
            k = (t - 0.35) / 0.65
            alpha = int(184 + k * 71)
            r = int(15 * (1 - k) + 7 * k)
            g = int(39 * (1 - k) + 18 * k)
            b = int(98 * (1 - k) + 43 * k)
        draw.line([(0, y), (width_px, y)], fill=(r, g, b, min(255, alpha)))

    # Bande diagonale émeraude/bleu subtile en haut à gauche (clin d'œil IMG_8492)
    poly = [(0, 0), (int(width_px * 0.42), 0), (int(width_px * 0.28), height_px), (0, height_px)]
    draw.polygon(poly, fill=(27, 79, 216, 62))

    merged = Image.alpha_composite(base, overlay).convert('RGB')
    buf = io.BytesIO()
    merged.save(buf, format='PNG')
    buf.seek(0)
    return buf


def _trimmed_logo() -> io.BytesIO | None:
    """Recadre les marges transparentes inutiles du logo PNG pour maximiser sa présence visuelle."""
    if not LOGO_PATH.exists():
        return None
    img = Image.open(LOGO_PATH).convert('RGBA')
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf


def _make_qr(url: str, fill_color='#0F214D', back_color='#FFFFFF') -> io.BytesIO:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=14,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color=fill_color, back_color=back_color).convert('RGB')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf


def _draw_flyer(c: canvas.Canvas, page_w: float, page_h: float):
    """
    Dessine le flyer EduCore sur un canvas ReportLab de dimensions (page_w, page_h).
    Toutes les coordonnées sont calculées proportionnellement à A4 (scale = page_w / A4[0])
    afin que les versions A4 et A5 soient strictement identiques et nettes.
    """
    s = page_w / A4[0]  # 1.0 pour A4, ~0.705 pour A5

    def u(val_mm: float) -> float:
        return val_mm * mm * s

    def fs(pt: float) -> float:
        return pt * s

    # ── 1. Fond principal Navy profond ──────────────────────────────
    c.setFillColorRGB(*NAVY_DEEP)
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # ── 2. Image Hero supérieure avec fondu fluide ──────────────────
    hero_h = u(132)
    hero_buf = _build_hero_backdrop()
    c.drawImage(
        ImageReader(hero_buf),
        0, page_h - hero_h,
        width=page_w, height=hero_h,
        preserveAspectRatio=False,
    )

    # Lueur radiale subtile émeraude/bleu derrière le bloc central
    c.saveState()
    c.setFillColorRGB(*BLUE)
    c.setFillAlpha(0.16)
    c.circle(u(175), u(140), u(62), stroke=0, fill=1)
    c.setFillColorRGB(*EMERALD)
    c.setFillAlpha(0.11)
    c.circle(u(32), u(82), u(48), stroke=0, fill=1)
    c.restoreState()

    # ── 3. En-tête : Bloc Marque EduCore Premium (Grand format graphiste) ──
    m = u(14)
    y_top = page_h - u(11)

    # Cartouche marque ancré à gauche façon ruban architectural (ombre portée + filet émeraude/bleu)
    logo_box_w = u(92)
    logo_box_h = u(24.5)
    logo_y = y_top - logo_box_h

    # Ombre portée douce sous le cartouche
    c.saveState()
    c.setFillColorRGB(0, 0, 0)
    c.setFillAlpha(0.28)
    c.roundRect(m + u(1.2), logo_y - u(1.6), logo_box_w, logo_box_h, u(5), stroke=0, fill=1)
    c.restoreState()

    # Cartouche blanc pur + bordure fine lumineuse
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.setStrokeColorRGB(*BLUE_LIGHT)
    c.setStrokeAlpha(0.35)
    c.setLineWidth(1.0 * s)
    c.roundRect(m, logo_y, logo_box_w, logo_box_h, u(5), stroke=1, fill=1)

    # Liseré d'accent bicolore (bleu -> émeraude) sur le bord gauche intérieur
    c.setFillColorRGB(*BLUE)
    c.roundRect(m + u(2.2), logo_y + u(11.5), u(1.8), u(9.8), u(0.9), stroke=0, fill=1)
    c.setFillColorRGB(*EMERALD)
    c.roundRect(m + u(2.2), logo_y + u(3.2), u(1.8), u(7.6), u(0.9), stroke=0, fill=1)
    c.restoreState()

    logo_buf = _trimmed_logo()
    if logo_buf is not None:
        c.drawImage(
            ImageReader(logo_buf),
            m + u(7.5), logo_y + u(3.4),
            width=logo_box_w - u(12), height=logo_box_h - u(6.8),
            preserveAspectRatio=True, anchor='c', mask='auto',
        )

    # Badge droit : aligné au centre vertical du bloc logo
    pill_w = u(76)
    pill_h = u(10)
    pill_y = logo_y + (logo_box_h - pill_h) / 2
    c.saveState()
    c.setFillColorRGB(*NAVY_DEEP)
    c.setFillAlpha(0.55)
    c.setStrokeColorRGB(*EMERALD_BRIGHT)
    c.setLineWidth(1.0 * s)
    c.roundRect(page_w - m - pill_w, pill_y, pill_w, pill_h, u(5), stroke=1, fill=1)
    c.restoreState()
    c.setFillColorRGB(*EMERALD_BRIGHT)
    c.setFont('Noto-Bold', fs(8.0))
    c.drawCentredString(page_w - m - pill_w / 2, pill_y + u(3.6), 'FRANCOPHONE  •  ANGLOPHONE  •  BILINGUE')

    # ── 4. Bloc Héroïne : Accroche Choc ─────────────────────────────
    y_hero = page_h - u(47)
    c.setFillColorRGB(*EMERALD_BRIGHT)
    c.setFont('Noto-BoldItalic', fs(15))
    c.drawString(m, y_hero, 'Digitalisez votre établissement dès aujourd’hui')

    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(31))
    c.drawString(m, y_hero - u(14), "1 an d'EduCore =")

    c.setFillColorRGB(*GOLD)
    c.setFont('Noto-Bold', fs(26))
    c.drawString(m, y_hero - u(25.5), "moins que la pension")
    c.drawString(m, y_hero - u(36.5), "d'UN seul élève !")

    # Sous-titre punchy
    c.setFillColorRGB(*SLATE_LIGHT)
    c.setFont('Noto', fs(10.8))
    c.drawString(m, y_hero - u(45), "Notes, bulletins, reçus QR, présences, finances & RH —")
    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(10.8))
    c.drawString(m, y_hero - u(51), "pour un nombre ILLIMITÉ d'élèves, même hors connexion.")

    # ── 5. Section Centrale (2 colonnes : Tarifs à gauche | Carte fonctionnalités à droite) ──
    y_mid_top = page_h - u(104)

    # Colonne GAUCHE : Nouvelle Grille Tarifaire Officielle
    col_l_w = u(92)
    col_r_x = m + col_l_w + u(6)
    col_r_w = page_w - m - col_r_x

    # Carte Offre Early Adopter (Gold / Highlight)
    ea_h = u(24)
    c.saveState()
    c.setFillColorRGB(*GOLD)
    c.roundRect(m, y_mid_top - ea_h, col_l_w, ea_h, u(4), stroke=0, fill=1)
    c.restoreState()

    c.setFillColorRGB(*SLATE_DARK)
    c.setFont('Noto-Bold', fs(8.2))
    c.drawString(m + u(4.5), y_mid_top - u(6.2), 'OFFRE DE LANCEMENT — 20 PREMIÈRES ÉCOLES')
    c.setFont('Noto-Bold', fs(20))
    c.drawString(m + u(4.5), y_mid_top - u(15.2), '70 000 FCFA / an')
    c.setFont('Noto-Bold', fs(8.2))
    c.drawString(m + u(4.5), y_mid_top - u(20.8), 'Soit 5 833 FCFA/mois à vie  •  Idem dès 3 parrainages')

    # Carte Grille Standard (1, 3, 6, 12 mois)
    grid_y_top = y_mid_top - ea_h - u(4.5)
    grid_h = u(55)
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.setFillAlpha(0.08)
    c.setStrokeColorRGB(1, 1, 1)
    c.setStrokeAlpha(0.22)
    c.setLineWidth(0.8 * s)
    c.roundRect(m, grid_y_top - grid_h, col_l_w, grid_h, u(4), stroke=1, fill=1)
    c.restoreState()

    c.setFillColorRGB(*EMERALD_BRIGHT)
    c.setFont('Noto-Bold', fs(9.2))
    c.drawString(m + u(4.5), grid_y_top - u(7.5), 'GRILLE TARIFAIRE — ÉLÈVES ILLIMITÉS')

    rows = [
        ('1 mois', '10 000 FCFA', 'Essai facile'),
        ('3 mois', '27 000 FCFA', '9 000/mois (-10%)'),
        ('6 mois', '48 000 FCFA', '8 000/mois (-20%)'),
        ('12 mois', '84 000 FCFA', '7 000/mois (-30%)'),
    ]
    ry = grid_y_top - u(16)
    for idx, (dur, price, note) in enumerate(rows):
        is_best = idx == 3
        if is_best:
            c.saveState()
            c.setFillColorRGB(*EMERALD)
            c.setFillAlpha(0.24)
            c.roundRect(m + u(2.5), ry - u(2.5), col_l_w - u(5), u(9.2), u(2), stroke=0, fill=1)
            c.restoreState()
        c.setFillColorRGB(*WHITE)
        c.setFont('Noto-Bold', fs(9.8))
        c.drawString(m + u(4.5), ry, dur)
        c.setFillColorRGB(*(EMERALD_BRIGHT if is_best else WHITE))
        c.setFont('Noto-Bold', fs(10.2))
        c.drawString(m + u(24), ry, price)
        c.setFillColorRGB(*SLATE_LIGHT)
        c.setFont('Noto', fs(7.8))
        c.drawRightString(m + col_l_w - u(4.5), ry, note)
        ry -= u(9.8)

    # Mention bonus 2 mois offerts
    c.setFillColorRGB(*GOLD)
    c.setFont('Noto-Bold', fs(8.0))
    c.drawString(m + u(4.5), grid_y_top - grid_h + u(3.5), '+2 mois OFFERTS à la 1ère souscription !')

    # Colonne DROITE : Carte fonctionnalités alignée parfaitement avec la colonne gauche
    card_y_top = y_mid_top
    card_h = ea_h + u(4.5) + grid_h
    c.saveState()
    c.setFillColorRGB(0.95, 0.98, 1.0)
    c.setFillAlpha(0.96)
    c.roundRect(col_r_x, card_y_top - card_h, col_r_w, card_h, u(4.5), stroke=0, fill=1)
    # Bande d'accent supérieure bleue
    c.setFillColorRGB(*BLUE)
    c.roundRect(col_r_x, card_y_top - u(12), col_r_w, u(12), u(4.5), stroke=0, fill=1)
    c.rect(col_r_x, card_y_top - u(12), col_r_w, u(4.5), stroke=0, fill=1)
    c.restoreState()

    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(10.2))
    c.drawString(col_r_x + u(4.5), card_y_top - u(8.0), 'EduCore vous accompagne')

    features = [
        ('Notes & Bulletins PDF', 'Calculs, rangs & tableaux d’honneur'),
        ('Finances & Reçus QR', 'Anti-fraude, suivi créances & tranches'),
        ('Présences par matière', 'Cumul automatique sur les bulletins'),
        ('Emplois du temps & Examens', 'Détection de conflits & convocations'),
        ('RH, Paie & Comptabilité', 'Fiches de paie, livre-journal & stocks'),
        ('Mode Hors-Ligne (PWA)', 'Continuez même sans internet'),
    ]
    fy = card_y_top - u(20)
    for title, sub in features:
        c.setFillColorRGB(*EMERALD)
        c.circle(col_r_x + u(6.2), fy + u(1.4), u(1.5), stroke=0, fill=1)
        c.setFillColorRGB(*SLATE_DARK)
        c.setFont('Noto-Bold', fs(9.1))
        c.drawString(col_r_x + u(9.8), fy, title)
        c.setFillColorRGB(*SLATE_MUTED)
        c.setFont('Noto', fs(7.5))
        c.drawString(col_r_x + u(9.8), fy - u(3.9), sub)
        fy -= u(10.8)

    # ── 6. Zone Double QR Code (WhatsApp + Site Web) ────────────────
    qr_section_top = u(92)
    qr_box_h = u(54)
    gap = u(6)
    qr_card_w = (page_w - 2 * m - gap) / 2

    # Bandeau titre QR
    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(10.5))
    c.drawCentredString(page_w / 2, qr_section_top + u(5.2), 'SCANNEZ POUR TESTER OU DISCUTER AVEC NOTRE ÉQUIPE')

    # QR 1 : WhatsApp Support & Démo
    qr1_x = m
    qr_y = qr_section_top - qr_box_h
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.roundRect(qr1_x, qr_y, qr_card_w, qr_box_h, u(4.5), stroke=0, fill=1)
    c.setFillColorRGB(*WHATSAPP_GREEN)
    c.roundRect(qr1_x, qr_y + qr_box_h - u(9.5), qr_card_w, u(9.5), u(4.5), stroke=0, fill=1)
    c.rect(qr1_x, qr_y + qr_box_h - u(9.5), qr_card_w, u(4), stroke=0, fill=1)
    c.restoreState()

    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(9.5))
    c.drawCentredString(qr1_x + qr_card_w / 2, qr_y + qr_box_h - u(6.3), 'DISCUSSION WHATSAPP DIRECTE')

    qr_size = u(34)
    qr_wa = _make_qr(WHATSAPP_URL, fill_color='#0B3B1F')
    c.drawImage(
        ImageReader(qr_wa),
        qr1_x + u(5), qr_y + u(5.5),
        width=qr_size, height=qr_size,
        preserveAspectRatio=True,
    )
    tx1 = qr1_x + u(42)
    c.setFillColorRGB(*SLATE_DARK)
    c.setFont('Noto-Bold', fs(9.5))
    c.drawString(tx1, qr_y + u(32), 'Démo gratuite')
    c.drawString(tx1, qr_y + u(27), 'en 10 minutes')
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto', fs(7.6))
    c.drawString(tx1, qr_y + u(20), 'Scannez ce code pour')
    c.drawString(tx1, qr_y + u(16), 'lancer la discussion')
    c.drawString(tx1, qr_y + u(12), 'avec un conseiller.')
    c.setFillColorRGB(*WHATSAPP_GREEN)
    c.setFont('Noto-Bold', fs(8))
    c.drawString(tx1, qr_y + u(6.2), 'Réponse rapide 7j/7')

    # QR 2 : Site Web Officiel
    qr2_x = m + qr_card_w + gap
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.roundRect(qr2_x, qr_y, qr_card_w, qr_box_h, u(4.5), stroke=0, fill=1)
    c.setFillColorRGB(*BLUE)
    c.roundRect(qr2_x, qr_y + qr_box_h - u(9.5), qr_card_w, u(9.5), u(4.5), stroke=0, fill=1)
    c.rect(qr2_x, qr_y + qr_box_h - u(9.5), qr_card_w, u(4), stroke=0, fill=1)
    c.restoreState()

    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(9.5))
    c.drawCentredString(qr2_x + qr_card_w / 2, qr_y + qr_box_h - u(6.3), 'PLATEFORME EN LIGNE')

    qr_web = _make_qr(WEBSITE_URL, fill_color='#0F214D')
    c.drawImage(
        ImageReader(qr_web),
        qr2_x + u(5), qr_y + u(5.5),
        width=qr_size, height=qr_size,
        preserveAspectRatio=True,
    )
    tx2 = qr2_x + u(42)
    c.setFillColorRGB(*SLATE_DARK)
    c.setFont('Noto-Bold', fs(9.5))
    c.drawString(tx2, qr_y + u(32), 'Visitez notre')
    c.drawString(tx2, qr_y + u(27), 'site officiel')
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto', fs(7.6))
    c.drawString(tx2, qr_y + u(20), 'Découvrez les tarifs,')
    c.drawString(tx2, qr_y + u(16), 'la démo vidéo et créez')
    c.drawString(tx2, qr_y + u(12), 'votre école en ligne.')
    c.setFillColorRGB(*BLUE)
    c.setFont('Noto-Bold', fs(7.8))
    c.drawString(tx2, qr_y + u(6.2), 'myeducoreapp.com')

    # ── 7. Barre de contact blanche en pied de page (style IMG_8493) ─
    bar_h = u(20)
    bar_y = u(13)
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.roundRect(m, bar_y, page_w - 2 * m, bar_h, u(4), stroke=0, fill=1)
    c.restoreState()

    # 3 colonnes propres : Site web | Téléphone | Email
    bar_w = page_w - 2 * m
    c1 = m + bar_w * 0.175
    c2 = m + bar_w * 0.50
    c3 = m + bar_w * 0.825

    # Séparateurs verticaux fins
    c.setStrokeColorRGB(*SLATE_LIGHT)
    c.setLineWidth(0.8 * s)
    c.line(m + bar_w * 0.345, bar_y + u(4), m + bar_w * 0.345, bar_y + bar_h - u(4))
    c.line(m + bar_w * 0.655, bar_y + u(4), m + bar_w * 0.655, bar_y + bar_h - u(4))

    # Col 1 : Site web
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto-Bold', fs(6.8))
    c.drawCentredString(c1, bar_y + u(13), 'SITE WEB OFFICIEL')
    c.setFillColorRGB(*BLUE)
    c.setFont('Noto-Bold', fs(8.8))
    c.drawCentredString(c1, bar_y + u(6.5), WEBSITE_URL)

    # Col 2 : Téléphone
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto-Bold', fs(6.8))
    c.drawCentredString(c2, bar_y + u(13), 'APPELEZ-NOUS (INFOS & DÉMO)')
    c.setFillColorRGB(*SLATE_DARK)
    c.setFont('Noto-Bold', fs(10.2))
    c.drawCentredString(c2, bar_y + u(6.2), PHONE_DISPLAY)

    # Col 3 : Email
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto-Bold', fs(6.8))
    c.drawCentredString(c3, bar_y + u(13), 'E-MAIL PROFESSIONNEL')
    c.setFillColorRGB(*EMERALD)
    c.setFont('Noto-Bold', fs(8.5))
    c.drawCentredString(c3, bar_y + u(6.5), EMAIL_DISPLAY)

    # Ligne légale / slogan tout en bas
    c.setFillColorRGB(*SLATE_LIGHT)
    c.setFont('Noto', fs(7.2))
    c.drawCentredString(
        page_w / 2, u(6.2),
        'EduCore — La gestion scolaire moderne, fiable et abordable au Cameroun  •  Paiement Mobile Money (MTN / Orange)',
    )


def generate_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for label, size in [('A4', A4), ('A5', A5)]:
        pdf_path = OUT_DIR / f'EduCore_Flyer_{label}.pdf'
        c = canvas.Canvas(str(pdf_path), pagesize=size)
        c.setTitle(f'EduCore — Flyer Officiel ({label})')
        c.setAuthor('EduCore')
        _draw_flyer(c, size[0], size[1])
        c.showPage()
        c.save()
        print(f'Generated {pdf_path} ({pdf_path.stat().st_size} bytes)')


if __name__ == '__main__':
    generate_all()
