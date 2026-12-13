"""
Formats PDF officiels EduCore.

Reçu de paiement :
  A4 portrait, contenu dans la moitié haute + trait de découpe horizontal.
  → 2 reçus par feuille (découper au milieu).

Paie et emploi du temps :
  A4 paysage, contenu sur la moitié gauche + trait vertical.

Bulletins / tableaux d'honneur : A4 (inchangé, hors de ce module).
"""
from __future__ import annotations

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as pdfcanvas

# Reçu de frais : A4 portrait, contenu dans la moitié haute
PAYMENT_RECEIPT_PAGE = A4
_PAYMENT_HALF_H = PAYMENT_RECEIPT_PAGE[1] / 2.0

# Feuille A4 paysage (paie, EDT) — contenu dans la moitié gauche
RECEIPT_PAGE = landscape(A4)
_HALF_W = RECEIPT_PAGE[0] / 2.0

# Marges : contenu forcé dans la moitié gauche (~148 mm utiles)
RECEIPT_MARGINS = {
    'leftMargin': 10 * mm,
    'rightMargin': _HALF_W + 4 * mm,  # réserve la moitié droite
    'topMargin': 9 * mm,
    'bottomMargin': 9 * mm,
}

RECEIPT_CONTENT_WIDTH = (
    RECEIPT_PAGE[0]
    - RECEIPT_MARGINS['leftMargin']
    - RECEIPT_MARGINS['rightMargin']
)

# Alias rétrocompat
HALF_A4_LANDSCAPE = (_HALF_W, RECEIPT_PAGE[1])

PAYMENT_RECEIPT_MARGINS = {
    'leftMargin': 10 * mm,
    'rightMargin': 10 * mm,
    'topMargin': 8 * mm,
    # Réserve la moitié basse : le flux reste au-dessus du trait.
    'bottomMargin': _PAYMENT_HALF_H + 5 * mm,
}

PAYMENT_RECEIPT_CONTENT_WIDTH = (
    PAYMENT_RECEIPT_PAGE[0]
    - PAYMENT_RECEIPT_MARGINS['leftMargin']
    - PAYMENT_RECEIPT_MARGINS['rightMargin']
)


def draw_payment_receipt_cut_guide(canvas: pdfcanvas.Canvas, doc) -> None:
    """Trait horizontal pointillé au milieu d'une feuille A4 portrait."""
    canvas.saveState()
    page_w, page_h = PAYMENT_RECEIPT_PAGE
    y = page_h / 2.0
    x0, x1 = 12 * mm, page_w - 12 * mm
    canvas.setStrokeColorRGB(0.55, 0.58, 0.64)
    canvas.setDash(3, 3)
    canvas.setLineWidth(0.6)
    canvas.line(x0, y, x1, y)
    canvas.setDash()
    canvas.setFillColorRGB(0.55, 0.58, 0.64)
    canvas.setFont('Helvetica', 7)
    canvas.drawCentredString(page_w / 2.0, y - 4 * mm, 'Decouper ici  ·  Cut here  ·  2 / A4 portrait')
    canvas.restoreState()


def draw_receipt_cut_guide(canvas: pdfcanvas.Canvas, doc) -> None:
    """Trait vertical pointillé au milieu + mention « découper ici »."""
    canvas.saveState()
    x = _HALF_W
    y0, y1 = 12 * mm, RECEIPT_PAGE[1] - 12 * mm
    canvas.setStrokeColorRGB(0.55, 0.58, 0.64)
    canvas.setDash(3, 3)
    canvas.setLineWidth(0.6)
    canvas.line(x, y0, x, y1)
    canvas.setDash()
    canvas.setFillColorRGB(0.55, 0.58, 0.64)
    canvas.setFont('Helvetica', 7)
    canvas.saveState()
    canvas.translate(x + 3 * mm, RECEIPT_PAGE[1] / 2)
    canvas.rotate(90)
    canvas.drawCentredString(0, 0, 'Decouper ici  ·  Cut here  ·  2 / A4 paysage')
    canvas.restoreState()
    canvas.restoreState()
