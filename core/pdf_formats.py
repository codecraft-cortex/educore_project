"""
Formats PDF officiels EduCore.

Reçus (frais, stock, paie) et EDT :
  A4 paysage avec contenu sur la moitié gauche + trait de découpe.
  → 2 reçus imprimables côte à côte (découper au milieu).

Bulletins / tableaux d'honneur : A4 (inchangé, hors de ce module).
"""
from __future__ import annotations

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as pdfcanvas

# Feuille A4 paysage entière (le contenu tient dans la moitié gauche)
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
