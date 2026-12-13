#!/usr/bin/env python3
"""
High-definition printable flyer generator (A4 & A5, 300 DPI) for EduCore — English version.
Outputs:
  - marketing/EduCore_Flyer_EN_A4.pdf
  - marketing/EduCore_Flyer_EN_A5.pdf
  - marketing/EduCore_Flyer_EN_Preview.png
"""
from __future__ import annotations

import io
import shutil
import subprocess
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

# Register NotoSans fonts
FONT_DIR = Path('/usr/share/fonts/truetype/noto')
pdfmetrics.registerFont(TTFont('Noto', str(FONT_DIR / 'NotoSans-Regular.ttf')))
pdfmetrics.registerFont(TTFont('Noto-Bold', str(FONT_DIR / 'NotoSans-Bold.ttf')))
pdfmetrics.registerFont(TTFont('Noto-Italic', str(FONT_DIR / 'NotoSans-Italic.ttf')))
pdfmetrics.registerFont(TTFont('Noto-BoldItalic', str(FONT_DIR / 'NotoSans-BoldItalic.ttf')))


def _hex(h: str):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# EduCore brand palette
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
    Prepare the top hero background image: campus photo graded in deep blue
    with a smooth vertical fade into #07122B and a subtle diagonal accent.
    """
    base = Image.new('RGBA', (width_px, height_px), (7, 18, 43, 255))
    if HERO_PHOTO_PATH.exists():
        photo = Image.open(HERO_PHOTO_PATH).convert('RGBA')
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

    overlay = Image.new('RGBA', (width_px, height_px), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for y in range(height_px):
        t = y / max(1, height_px - 1)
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

    poly = [(0, 0), (int(width_px * 0.42), 0), (int(width_px * 0.28), height_px), (0, height_px)]
    draw.polygon(poly, fill=(27, 79, 216, 62))

    merged = Image.alpha_composite(base, overlay).convert('RGB')
    buf = io.BytesIO()
    merged.save(buf, format='PNG')
    buf.seek(0)
    return buf


def _trimmed_logo() -> io.BytesIO | None:
    """Trim transparent padding around the PNG logo to maximize visual presence."""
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
    Draw the English EduCore flyer on a ReportLab canvas of size (page_w, page_h).
    All coordinates scale proportionally from A4 so A4 and A5 outputs are identical.
    """
    s = page_w / A4[0]  # 1.0 for A4, ~0.705 for A5

    def u(val_mm: float) -> float:
        return val_mm * mm * s

    def fs(pt: float) -> float:
        return pt * s

    # ── 1. Deep Navy Background ─────────────────────────────────────
    c.setFillColorRGB(*NAVY_DEEP)
    c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    # ── 2. Top Hero Image with Smooth Fade ──────────────────────────
    hero_h = u(132)
    hero_buf = _build_hero_backdrop()
    c.drawImage(
        ImageReader(hero_buf),
        0, page_h - hero_h,
        width=page_w, height=hero_h,
        preserveAspectRatio=False,
    )

    # Subtle radial glow behind central content
    c.saveState()
    c.setFillColorRGB(*BLUE)
    c.setFillAlpha(0.16)
    c.circle(u(175), u(140), u(62), stroke=0, fill=1)
    c.setFillColorRGB(*EMERALD)
    c.setFillAlpha(0.11)
    c.circle(u(32), u(82), u(48), stroke=0, fill=1)
    c.restoreState()

    # ── 3. Header: Brand Cartouche + Bilingual Pill ─────────────────
    m = u(14)
    y_top = page_h - u(11)

    logo_box_w = u(92)
    logo_box_h = u(24.5)
    logo_y = y_top - logo_box_h

    # Soft drop shadow
    c.saveState()
    c.setFillColorRGB(0, 0, 0)
    c.setFillAlpha(0.28)
    c.roundRect(m + u(1.2), logo_y - u(1.6), logo_box_w, logo_box_h, u(5), stroke=0, fill=1)
    c.restoreState()

    # Pure white brand container + subtle border
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.setStrokeColorRGB(*BLUE_LIGHT)
    c.setStrokeAlpha(0.35)
    c.setLineWidth(1.0 * s)
    c.roundRect(m, logo_y, logo_box_w, logo_box_h, u(5), stroke=1, fill=1)

    # Two-tone left accent bar (blue -> emerald)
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

    # Right badge vertically centered with logo box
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
    c.drawCentredString(page_w - m - pill_w / 2, pill_y + u(3.6), 'FRANCOPHONE  •  ANGLOPHONE  •  BILINGUAL')

    # ── 4. Hero Headline ────────────────────────────────────────────
    y_hero = page_h - u(47)
    c.setFillColorRGB(*EMERALD_BRIGHT)
    c.setFont('Noto-BoldItalic', fs(15))
    c.drawString(m, y_hero, 'Digitize your school starting today')

    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(31))
    c.drawString(m, y_hero - u(14), '1 year of EduCore =')

    c.setFillColorRGB(*GOLD)
    c.setFont('Noto-Bold', fs(26))
    c.drawString(m, y_hero - u(25.5), 'less than ONE single')
    c.drawString(m, y_hero - u(36.5), "student's tuition!")

    # Punchy subtitle
    c.setFillColorRGB(*SLATE_LIGHT)
    c.setFont('Noto', fs(10.8))
    c.drawString(m, y_hero - u(45), 'Grades, report cards, QR receipts, attendance, finance & HR —')
    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(10.8))
    c.drawString(m, y_hero - u(51), 'for UNLIMITED students, even offline.')

    # ── 5. Central Section (2 columns: Pricing left | Features right) ─
    y_mid_top = page_h - u(104)

    col_l_w = u(92)
    col_r_x = m + col_l_w + u(6)
    col_r_w = page_w - m - col_r_x

    # Early Adopter Gold Card
    ea_h = u(24)
    c.saveState()
    c.setFillColorRGB(*GOLD)
    c.roundRect(m, y_mid_top - ea_h, col_l_w, ea_h, u(4), stroke=0, fill=1)
    c.restoreState()

    c.setFillColorRGB(*SLATE_DARK)
    c.setFont('Noto-Bold', fs(8.2))
    c.drawString(m + u(4.5), y_mid_top - u(6.2), 'LAUNCH OFFER — FIRST 20 SCHOOLS')
    c.setFont('Noto-Bold', fs(20))
    c.drawString(m + u(4.5), y_mid_top - u(15.2), '70,000 FCFA / year')
    c.setFont('Noto-Bold', fs(8.0))
    c.drawString(m + u(4.5), y_mid_top - u(20.8), 'Only 5,833 FCFA/mo for life  •  Same with 3 referrals')

    # Standard Pricing Grid (1, 3, 6, 12 months)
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
    c.drawString(m + u(4.5), grid_y_top - u(7.5), 'PRICING PLANS — UNLIMITED STUDENTS')

    rows = [
        ('1 month', '10,000 FCFA', 'Easy trial'),
        ('3 months', '27,000 FCFA', '9,000/mo (-10%)'),
        ('6 months', '48,000 FCFA', '8,000/mo (-20%)'),
        ('12 months', '84,000 FCFA', '7,000/mo (-30%)'),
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
        c.drawString(m + u(26), ry, price)
        c.setFillColorRGB(*SLATE_LIGHT)
        c.setFont('Noto', fs(7.8))
        c.drawRightString(m + col_l_w - u(4.5), ry, note)
        ry -= u(9.8)

    # +2 free months bonus
    c.setFillColorRGB(*GOLD)
    c.setFont('Noto-Bold', fs(8.0))
    c.drawString(m + u(4.5), grid_y_top - grid_h + u(3.5), '+2 FREE months on your 1st subscription!')

    # Right Column: Features Card
    card_y_top = y_mid_top
    card_h = ea_h + u(4.5) + grid_h
    c.saveState()
    c.setFillColorRGB(0.95, 0.98, 1.0)
    c.setFillAlpha(0.96)
    c.roundRect(col_r_x, card_y_top - card_h, col_r_w, card_h, u(4.5), stroke=0, fill=1)
    c.setFillColorRGB(*BLUE)
    c.roundRect(col_r_x, card_y_top - u(12), col_r_w, u(12), u(4.5), stroke=0, fill=1)
    c.rect(col_r_x, card_y_top - u(12), col_r_w, u(4.5), stroke=0, fill=1)
    c.restoreState()

    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(10.2))
    c.drawString(col_r_x + u(4.5), card_y_top - u(8.0), 'Everything Your School Needs')

    features = [
        ('Grades & PDF Report Cards', 'Averages, ranks & honor rolls'),
        ('Finance & QR Receipts', 'Anti-fraud, fees & installment tracking'),
        ('Subject Attendance', 'Auto-totals on student report cards'),
        ('Timetables & Exams', 'Conflict detection & exam slips'),
        ('HR, Payroll & Accounting', 'Payslips, general ledger & inventory'),
        ('Offline Mode (PWA)', 'Keep working even without internet'),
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

    # ── 6. Double QR Code Section (WhatsApp + Website) ──────────────
    qr_section_top = u(92)
    qr_box_h = u(54)
    gap = u(6)
    qr_card_w = (page_w - 2 * m - gap) / 2

    c.setFillColorRGB(*WHITE)
    c.setFont('Noto-Bold', fs(10.5))
    c.drawCentredString(page_w / 2, qr_section_top + u(5.2), 'SCAN TO TRY EDUCORE OR CHAT WITH OUR TEAM')

    # QR 1: WhatsApp Support & Demo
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
    c.drawCentredString(qr1_x + qr_card_w / 2, qr_y + qr_box_h - u(6.3), 'DIRECT WHATSAPP CHAT')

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
    c.drawString(tx1, qr_y + u(32), 'Free live demo')
    c.drawString(tx1, qr_y + u(27), 'in 10 minutes')
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto', fs(7.6))
    c.drawString(tx1, qr_y + u(20), 'Scan this code to')
    c.drawString(tx1, qr_y + u(16), 'start chatting directly')
    c.drawString(tx1, qr_y + u(12), 'with an advisor.')
    c.setFillColorRGB(*WHATSAPP_GREEN)
    c.setFont('Noto-Bold', fs(8))
    c.drawString(tx1, qr_y + u(6.2), 'Fast reply 7 days/wk')

    # QR 2: Official Website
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
    c.drawCentredString(qr2_x + qr_card_w / 2, qr_y + qr_box_h - u(6.3), 'ONLINE PLATFORM')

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
    c.drawString(tx2, qr_y + u(32), 'Visit our')
    c.drawString(tx2, qr_y + u(27), 'official website')
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto', fs(7.6))
    c.drawString(tx2, qr_y + u(20), 'Explore pricing, watch')
    c.drawString(tx2, qr_y + u(16), 'the video demo & set up')
    c.drawString(tx2, qr_y + u(12), 'your school online.')
    c.setFillColorRGB(*BLUE)
    c.setFont('Noto-Bold', fs(7.8))
    c.drawString(tx2, qr_y + u(6.2), 'myeducoreapp.com')

    # ── 7. White Contact Bar Footer ─────────────────────────────────
    bar_h = u(20)
    bar_y = u(13)
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.roundRect(m, bar_y, page_w - 2 * m, bar_h, u(4), stroke=0, fill=1)
    c.restoreState()

    bar_w = page_w - 2 * m
    c1 = m + bar_w * 0.175
    c2 = m + bar_w * 0.50
    c3 = m + bar_w * 0.825

    c.setStrokeColorRGB(*SLATE_LIGHT)
    c.setLineWidth(0.8 * s)
    c.line(m + bar_w * 0.345, bar_y + u(4), m + bar_w * 0.345, bar_y + bar_h - u(4))
    c.line(m + bar_w * 0.655, bar_y + u(4), m + bar_w * 0.655, bar_y + bar_h - u(4))

    # Col 1: Website
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto-Bold', fs(6.8))
    c.drawCentredString(c1, bar_y + u(13), 'OFFICIAL WEBSITE')
    c.setFillColorRGB(*BLUE)
    c.setFont('Noto-Bold', fs(8.8))
    c.drawCentredString(c1, bar_y + u(6.5), WEBSITE_URL)

    # Col 2: Phone
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto-Bold', fs(6.8))
    c.drawCentredString(c2, bar_y + u(13), 'CALL US (INFO & DEMO)')
    c.setFillColorRGB(*SLATE_DARK)
    c.setFont('Noto-Bold', fs(10.2))
    c.drawCentredString(c2, bar_y + u(6.2), PHONE_DISPLAY)

    # Col 3: Email
    c.setFillColorRGB(*SLATE_MUTED)
    c.setFont('Noto-Bold', fs(6.8))
    c.drawCentredString(c3, bar_y + u(13), 'BUSINESS E-MAIL')
    c.setFillColorRGB(*EMERALD)
    c.setFont('Noto-Bold', fs(8.5))
    c.drawCentredString(c3, bar_y + u(6.5), EMAIL_DISPLAY)

    # Bottom tagline
    c.setFillColorRGB(*SLATE_LIGHT)
    c.setFont('Noto', fs(7.2))
    c.drawCentredString(
        page_w / 2, u(6.2),
        'EduCore — Modern, reliable & affordable school management in Cameroon  •  Mobile Money (MTN / Orange)',
    )


def generate_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    a4_path = None
    for label, size in [('A4', A4), ('A5', A5)]:
        pdf_path = OUT_DIR / f'EduCore_Flyer_EN_{label}.pdf'
        c = canvas.Canvas(str(pdf_path), pagesize=size)
        c.setTitle(f'EduCore — Official Flyer ({label})')
        c.setAuthor('EduCore')
        _draw_flyer(c, size[0], size[1])
        c.showPage()
        c.save()
        print(f'Generated {pdf_path} ({pdf_path.stat().st_size} bytes)')
        if label == 'A4':
            a4_path = pdf_path

    if a4_path and shutil.which('pdftoppm'):
        preview_prefix = OUT_DIR / 'EduCore_Flyer_EN_Preview'
        subprocess.run(
            ['pdftoppm', '-png', '-r', '150', '-singlefile', str(a4_path), str(preview_prefix)],
            check=True,
        )
        preview_png = OUT_DIR / 'EduCore_Flyer_EN_Preview.png'
        print(f'Generated {preview_png} ({preview_png.stat().st_size} bytes)')


if __name__ == '__main__':
    generate_all()
