"""
EduCore — Utilitaires communs import/export Excel (.xlsx / .xls).
Aligné sur docs/acteurs_excel_templates/07_TEMPLATES_EXCEL_TOUS_DOMAINES.txt

Reconnaissance souple des en-têtes : aliases FR/EN, accents, espaces, tirets.
"""
from __future__ import annotations

import io
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path

from core.security import sanitize_excel_value

MAX_EXCEL_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 Mo
SKIP_SHEET_NAMES = frozenset({
    'instructions', 'aide', 'help', 'readme', 'exemple', 'example', 'guide',
})


def clean_cell(value):
    """Normalise une cellule pandas/str : vide → ''."""
    if value is None:
        return ''
    s = str(value).strip()
    if s.lower() in ('nan', 'none', 'nat', ''):
        return ''
    return s


def normalize_header(name):
    """
    Normalise un en-tête Excel pour comparaison :
    accents retirés, minuscules, espaces/tirets → _, ponctuation ignorée.
    """
    s = str(name or '').strip().lower()
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.replace('%', 'pct')
    s = re.sub(r'[\s\-–—/\.]+', '_', s)
    s = re.sub(r'[^a-z0-9_]', '', s)
    s = re.sub(r'_+', '_', s).strip('_')
    return s


def parse_bool(value, default=None):
    """TRUE/FALSE, 1/0, oui/non → bool."""
    s = clean_cell(value).lower()
    if not s:
        return default
    if s in ('true', '1', 'oui', 'yes', 'vrai', 'y'):
        return True
    if s in ('false', '0', 'non', 'no', 'faux', 'n'):
        return False
    return default


def parse_decimal(value, default=None):
    s = clean_cell(value).replace(',', '.').replace(' ', '')
    if not s:
        return default
    try:
        return Decimal(s)
    except (InvalidOperation, ValueError):
        return default


def parse_int(value, default=None):
    s = clean_cell(value).replace(',', '.').split('.')[0]
    if not s:
        return default
    try:
        return int(s)
    except ValueError:
        return default


def build_alias_lookup(aliases):
    """
    aliases: {canonical: [alias1, alias2, ...]}
    Retourne {normalized_alias: canonical}.
    """
    lookup = {}
    for canonical, alts in aliases.items():
        for raw in [canonical, *(alts or [])]:
            key = normalize_header(raw)
            if key and key not in lookup:
                lookup[key] = canonical
    return lookup


def apply_column_aliases(df, aliases):
    """
    Renomme les colonnes du DataFrame vers les noms canoniques.
    Si plusieurs colonnes matchent le même champ, la première gagne.
    Colonnes non reconnues : conservées (normalisées).
    """
    lookup = build_alias_lookup(aliases)
    rename = {}
    used = set()
    for col in df.columns:
        key = normalize_header(col)
        canonical = lookup.get(key)
        if canonical and canonical not in used:
            rename[col] = canonical
            used.add(canonical)
        elif col != key and key not in used and key not in rename.values():
            rename[col] = key
    if rename:
        df = df.rename(columns=rename)
    return df


def _sheet_alias_score(columns, aliases):
    if not aliases:
        return len([c for c in columns if clean_cell(c)])
    lookup = build_alias_lookup(aliases)
    score = 0
    seen = set()
    for col in columns:
        key = normalize_header(col)
        canonical = lookup.get(key)
        if canonical and canonical not in seen:
            seen.add(canonical)
            score += 1
    return score


def read_excel_dataframe(fichier, aliases=None):
    """
    Lit un fichier uploadé en DataFrame pandas.
    Ignore les feuilles Instructions/Aide/Exemple et choisit la feuille
    dont les en-têtes matchent le mieux les aliases.
    Retourne (df, None) ou (None, error_dict).
    """
    import pandas as pd

    name = getattr(fichier, 'name', '') or ''
    if '..' in name.replace('\\', '/').split('/'):
        return None, {
            'success': False,
            'error': 'Nom de fichier invalide.',
        }
    ext = Path(name).suffix.lower().lstrip('.')
    if ext not in ('xlsx', 'xls'):
        return None, {
            'success': False,
            'error': 'Format non supporté. Utilisez un fichier Excel (.xlsx ou .xls).',
        }
    size = getattr(fichier, 'size', None)
    if size is not None and size > MAX_EXCEL_UPLOAD_BYTES:
        return None, {
            'success': False,
            'error': 'Le fichier Excel ne doit pas dépasser 10 Mo.',
        }

    try:
        if hasattr(fichier, 'seek'):
            try:
                fichier.seek(0)
            except Exception:
                pass
        book = pd.read_excel(fichier, dtype=str, sheet_name=None)
    except Exception as e:
        return None, {'success': False, 'error': f'Impossible de lire le fichier : {e}'}

    if not book:
        return None, {'success': False, 'error': 'Fichier Excel vide.'}

    best_df = None
    best_score = -1
    for sheet_name, df in book.items():
        if normalize_header(sheet_name) in SKIP_SHEET_NAMES:
            continue
        if df is None:
            continue
        cols = [c for c in df.columns if not str(c).startswith('Unnamed')]
        if not cols:
            continue
        score = _sheet_alias_score(cols, aliases)
        data_bonus = 0 if df.dropna(how='all').empty else 0.5
        total = score + data_bonus
        if total > best_score:
            best_score = total
            best_df = df

    if best_df is None:
        for sheet_name, df in book.items():
            if normalize_header(sheet_name) not in SKIP_SHEET_NAMES:
                best_df = df
                break
        if best_df is None:
            best_df = next(iter(book.values()))

    df = best_df.copy()
    df = df.loc[:, [c for c in df.columns if not str(c).startswith('Unnamed')]]
    df = df.dropna(how='all')
    df.columns = [normalize_header(c) for c in df.columns]
    if aliases:
        df = apply_column_aliases(df, aliases)
    return df, None


def validate_required_columns(df, required, optional=None):
    """Vérifie les colonnes requises. Retourne error_dict ou None."""
    manquantes = [c for c in required if c not in df.columns]
    if manquantes:
        return {
            'success': False,
            'error': (
                f"Colonnes manquantes : {', '.join(manquantes)}. "
                'Téléchargez le modèle Excel et conservez la ligne d’en-têtes (ligne 1).'
            ),
            'colonnes_requises': required,
            'colonnes_optionnelles': optional or [],
            'colonnes_detectees': list(df.columns),
        }
    return None


def empty_import_result(total=0):
    return {
        'success': True,
        'total': total,
        'created': 0,
        'updated': 0,
        'skipped': 0,
        'errors': [],
    }


def generate_excel_template(
    headers,
    sample_row=None,
    sheet_title='Donnees',
    instructions=None,
    filename_hint=None,
    empty_rows=20,
):
    """
    Modèle Excel prêt à remplir :
      • Feuille principale (ouverte en premier) : titres + lignes vides
      • Feuille « Exemple » : une ligne d’illustration (optionnelle)
      • Feuille « Aide » en dernier
    """
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    title = (sheet_title or 'Donnees')[:31]
    ws.title = title

    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True, size=11)
    thin = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1'),
    )
    empty_fill = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
    zebra = PatternFill(start_color='F8FAFC', end_color='F8FAFC', fill_type='solid')

    n_cols = len(headers)
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = thin

    rows_to_prep = max(int(empty_rows or 0), 0)
    for r in range(2, 2 + rows_to_prep):
        fill = zebra if r % 2 == 0 else empty_fill
        for col in range(1, n_cols + 1):
            cell = ws.cell(row=r, column=col, value=None)
            cell.fill = fill
            cell.border = thin

    ws.freeze_panes = 'A2'
    if n_cols:
        ws.auto_filter.ref = f'A1:{get_column_letter(n_cols)}{max(1 + rows_to_prep, 1)}'
    ws.row_dimensions[1].height = 22

    for col, header in enumerate(headers, 1):
        width = min(max(len(str(header)) + 4, 14), 28)
        ws.column_dimensions[get_column_letter(col)].width = width

    if sample_row:
        ex = wb.create_sheet('Exemple')
        for col, header in enumerate(headers, 1):
            cell = ex.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')
            cell.border = thin
        sample_fill = PatternFill(start_color='EEF2FF', end_color='EEF2FF', fill_type='solid')
        for col, value in enumerate(sample_row, 1):
            cell = ex.cell(row=2, column=col, value=sanitize_excel_value(value))
            cell.fill = sample_fill
            cell.border = thin
        ex['A4'] = (
            f'Exemple uniquement — saisissez vos données dans la feuille « {title} ».'
        )
        ex['A4'].font = Font(italic=True, color='64748B', size=10)
        for col, header in enumerate(headers, 1):
            ex.column_dimensions[get_column_letter(col)].width = min(
                max(len(str(header)) + 4, 14), 28,
            )

    help_ws = wb.create_sheet('Aide')
    help_ws['A1'] = 'EduCore — Aide rapide'
    help_ws['A1'].font = Font(bold=True, size=14, color='1B4FD8')
    lines = [
        f'1. Ouvrez la feuille « {title} » (affichée en premier).',
        '2. La ligne 1 = titres des colonnes (ne pas renommer).',
        '3. Remplissez une ligne par enregistrement à partir de la ligne 2.',
        '4. Enregistrez (.xlsx) puis importez dans EduCore.',
        '5. Dates : JJ/MM/AAAA — Booléens : TRUE/FALSE, oui/non.',
    ]
    if filename_hint:
        lines.insert(0, f'Modèle : {filename_hint}')
    if instructions:
        lines.append('')
        lines.append('Détail des colonnes :')
        lines.extend(instructions)
    for i, text in enumerate(lines, start=3):
        help_ws.cell(row=i, column=1, value=text)
    help_ws.column_dimensions['A'].width = 100

    # Feuille données en première position + active
    wb._sheets = [ws] + [s for s in wb._sheets if s is not ws]
    wb.active = ws

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
