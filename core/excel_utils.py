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


def read_excel_dataframe(fichier, aliases=None):
    """
    Lit un fichier uploadé en DataFrame pandas.
    Retourne (df, None) ou (None, error_dict).
    Si aliases fourni, applique la reconnaissance souple des colonnes.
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
        df = pd.read_excel(fichier, dtype=str)
    except Exception as e:
        return None, {'success': False, 'error': f'Impossible de lire le fichier : {e}'}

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
                'Téléchargez le modèle Excel et conservez (ou adaptez) les en-têtes.'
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
    sheet_title='Import',
    instructions=None,
    filename_hint=None,
):
    """
    Génère un fichier Excel template avec en-têtes stylés + feuille Instructions.
    """
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]

    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)
    sample_fill = PatternFill(start_color='EEF2FF', end_color='EEF2FF', fill_type='solid')
    thin = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1'),
    )

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
        cell.border = thin

    if sample_row:
        for col, value in enumerate(sample_row, 1):
            cell = ws.cell(row=2, column=col, value=sanitize_excel_value(value))
            cell.fill = sample_fill
            cell.border = thin

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 40)

    # Feuille d'aide
    help_ws = wb.create_sheet('Instructions', 0)
    help_ws['A1'] = 'EduCore — Guide d’import Excel'
    help_ws['A1'].font = Font(bold=True, size=14, color='1B4FD8')
    help_ws.merge_cells('A1:B1')

    lines = [
        '',
        '1. Remplissez la feuille de données (ne renommez pas les colonnes si possible).',
        '2. La ligne 2 est un exemple : remplacez-la ou ajoutez vos lignes en dessous.',
        '3. Formats dates acceptés : JJ/MM/AAAA, AAAA-MM-JJ, JJ-MM-AAAA.',
        '4. Booléens : TRUE/FALSE, 1/0, oui/non.',
        '5. Les en-têtes proches (FR/EN, accents, espaces) sont reconnus automatiquement.',
        '6. Ne mettez jamais l’identifiant technique (id) de la base : utilisez les clés métier'
        ' (matricule, nom de classe, code matière, etc.).',
    ]
    if filename_hint:
        lines.insert(1, f'Fichier modèle : {filename_hint}')
    if instructions:
        lines.append('')
        lines.append('Colonnes :')
        lines.extend(instructions)

    for i, text in enumerate(lines, start=2):
        help_ws.cell(row=i, column=1, value=text)

    help_ws.column_dimensions['A'].width = 100

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
