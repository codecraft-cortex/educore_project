"""
Gescole – Services étape 5b
Import CSV/Excel, Export Excel, Génération Bulletins PDF, Signature électronique
"""
import io
import logging
import hashlib
from datetime import datetime

logger = logging.getLogger('gescole')

# ─────────────────────────────────────────────
# Colonnes CSV
# ─────────────────────────────────────────────
COLONNES_REQUISES    = ['matricule', 'nom', 'prenom']
COLONNES_OPTIONNELLES = [
    'sexe', 'date_naissance', 'lieu_naissance', 'nationalite',
    'classe', 'nom_parent', 'phone_parent', 'email_parent', 'profession_parent',
]


# ─────────────────────────────────────────────
# Import CSV / Excel
# ─────────────────────────────────────────────
def import_students_from_file(fichier, school, classe=None,
                               annee_scolaire='2025-2026', maj_existants=False):
    """
    Importe des élèves depuis un fichier CSV ou Excel.
    Retourne un dict de résultats détaillés.
    """
    import pandas as pd
    from students.models import Student, Classe

    ext = fichier.name.split('.')[-1].lower()
    try:
        if ext == 'csv':
            df = pd.read_csv(fichier, encoding='utf-8', dtype=str)
        else:
            df = pd.read_excel(fichier, dtype=str)
    except Exception as e:
        return {"success": False, "error": f"Impossible de lire le fichier : {e}"}

    # Normaliser les colonnes
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]

    # Vérifier les colonnes requises
    manquantes = [c for c in COLONNES_REQUISES if c not in df.columns]
    if manquantes:
        return {
            "success": False,
            "error": f"Colonnes manquantes : {', '.join(manquantes)}",
            "colonnes_requises":  COLONNES_REQUISES,
            "colonnes_detectees": list(df.columns),
        }

    results = {
        "success": True, "total": len(df),
        "created": 0, "updated": 0, "skipped": 0,
        "errors": [], "warnings": [],
    }

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            matricule = str(row.get('matricule', '')).strip()
            nom       = str(row.get('nom', '')).strip().upper()
            prenom    = str(row.get('prenom', '')).strip().title()

            # Nettoyer les valeurs pandas vides ('nan', 'NaN', 'None')
            matricule = '' if matricule.lower() in ('nan', 'none', 'nat') else matricule
            nom       = '' if nom.lower() in ('NAN', 'NONE', 'NAT') else nom
            prenom    = '' if prenom.lower() in ('nan', 'none', 'nat') else prenom

            if not matricule or not nom or not prenom:
                results['errors'].append({"ligne": ligne, "error": "Matricule, nom ou prénom manquant."})
                continue

            # Classe depuis le fichier ou depuis le paramètre
            classe_obj = classe
            if 'classe' in df.columns and row.get('classe') and str(row['classe']).strip() not in ['', 'nan']:
                nom_classe = str(row['classe']).strip()
                try:
                    classe_obj = Classe.objects.for_school(school).get(nom__iexact=nom_classe)
                except Classe.DoesNotExist:
                    results['warnings'].append({
                        "ligne":   ligne,
                        "warning": f"Classe '{nom_classe}' introuvable — classe par défaut appliquée.",
                    })
                    logger.warning(
                        f"[Import] Ligne {ligne} : classe '{nom_classe}' introuvable | {school.name}"
                    )

            data = {
                'nom':              nom,
                'prenom':           prenom,
                'sexe':             _parse_sexe(row.get('sexe', '')),
                'date_naissance':   _parse_date(row.get('date_naissance', '')),
                'lieu_naissance':   str(row.get('lieu_naissance', '')).strip(),
                'nationalite':      str(row.get('nationalite', 'Camerounaise')).strip() or 'Camerounaise',
                'classe':           classe_obj,
                'annee_scolaire':   annee_scolaire,
                'nom_parent':       str(row.get('nom_parent', '')).strip(),
                'phone_parent':     str(row.get('phone_parent', '')).strip(),
                'email_parent':     str(row.get('email_parent', '')).strip(),
                'profession_parent': str(row.get('profession_parent', '')).strip(),
            }

            existing = Student.objects.for_school(school).filter(matricule=matricule).first()
            if existing:
                if maj_existants:
                    for k, v in data.items():
                        if v:
                            setattr(existing, k, v)
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                Student.objects.create(school=school, matricule=matricule, **data)
                results['created'] += 1

        except Exception as e:
            logger.exception(f"[Import] Ligne {ligne} en erreur | {school.name}")
            results['errors'].append({"ligne": ligne, "error": str(e)})

    logger.info(
        f"[Import] {results['created']} créés, {results['updated']} mis à jour, "
        f"{results['skipped']} ignorés, {len(results['errors'])} erreurs | {school.name}"
    )
    return results


def _parse_sexe(value):
    v = str(value).strip().upper()
    if v in ['M', 'MASCULIN', 'GARCON', 'G']: return 'M'
    if v in ['F', 'FEMININ', 'FILLE']:         return 'F'
    return 'M'


def _parse_date(value):
    if not value or str(value).strip() in ['', 'nan', 'NaT', 'None']:
        return None
    for fmt in ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d.%m.%Y']:
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            continue
    return None


# ─────────────────────────────────────────────
# Export Excel
# ─────────────────────────────────────────────
def export_students_to_excel(students_qs):
    """Exporte une liste d'élèves vers un fichier Excel formaté."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Élèves"

    headers = [
        'Matricule', 'Nom', 'Prénom', 'Sexe', 'Date naissance',
        'Lieu naissance', 'Nationalité', 'Classe', 'Statut',
        'Nom parent', 'Téléphone parent', 'Email parent',
    ]

    header_fill = PatternFill(start_color='1B4FD8', end_color='1B4FD8', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    for row, student in enumerate(students_qs, 2):
        ws.cell(row=row, column=1,  value=student.matricule)
        ws.cell(row=row, column=2,  value=student.nom)
        ws.cell(row=row, column=3,  value=student.prenom)
        ws.cell(row=row, column=4,  value=student.get_sexe_display())
        ws.cell(row=row, column=5,  value=str(student.date_naissance) if student.date_naissance else '')
        ws.cell(row=row, column=6,  value=student.lieu_naissance)
        ws.cell(row=row, column=7,  value=student.nationalite)
        ws.cell(row=row, column=8,  value=student.classe.nom if student.classe else '')
        ws.cell(row=row, column=9,  value=student.get_status_display())
        ws.cell(row=row, column=10, value=student.nom_parent)
        ws.cell(row=row, column=11, value=student.phone_parent)
        ws.cell(row=row, column=12, value=student.email_parent)

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


# ─────────────────────────────────────────────
# Génération Bulletin PDF
# ─────────────────────────────────────────────
def generate_bulletin_pdf(bulletin):
    """Génère un bulletin scolaire PDF complet. Retourne les bytes du PDF."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from students.models import Note

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
          rightMargin=15*mm, leftMargin=15*mm,
          topMargin=10*mm, bottomMargin=10*mm)

    styles = getSampleStyleSheet()
    content = []

    # ── Styles ────────────────────────────────
    title_s = ParagraphStyle('T', parent=styles['Heading1'], fontSize=13,
               textColor=colors.HexColor('#1B4FD8'), alignment=TA_CENTER, spaceAfter=2*mm)
    sub_s   = ParagraphStyle('S', parent=styles['Normal'], fontSize=9,
               textColor=colors.HexColor('#64748B'), alignment=TA_CENTER, spaceAfter=2*mm)
    label_s = ParagraphStyle('L', parent=styles['Normal'], fontSize=8,
               textColor=colors.HexColor('#64748B'))
    value_s = ParagraphStyle('V', parent=styles['Normal'], fontSize=9, fontName='Helvetica-Bold')
    small_s = ParagraphStyle('Sm', parent=styles['Normal'], fontSize=7,
               textColor=colors.HexColor('#94A3B8'), alignment=TA_CENTER)

    school  = bulletin.school
    student = bulletin.student
    periode = bulletin.periode

    # ── En-tête ──────────────────────────────
    if school.logo:
        from reportlab.platypus import Image
        try:
            logo_img = Image(school.logo.path, width=20*mm, height=20*mm, kind='proportional')
            logo_img.hAlign = 'CENTER'
            content.append(logo_img)
            content.append(Spacer(1, 2*mm))
        except Exception:
            # Le bulletin reste généré sans logo, mais l'erreur doit être visible.
            logger.warning(
                f"[Bulletin] Logo illisible pour {school.name} ({school.logo}) — bulletin généré sans logo",
                exc_info=True,
            )
    content.append(Paragraph(school.name.upper(), title_s))
    if school.city:
        content.append(Paragraph(f"{school.city} • {school.phone or ''}", sub_s))
    content.append(Spacer(1, 3*mm))
    content.append(Paragraph(f"BULLETIN DE NOTES — {periode.nom.upper()}",
        ParagraphStyle('BT', parent=styles['Heading2'], fontSize=11, alignment=TA_CENTER, spaceAfter=3*mm)))
    content.append(Paragraph(f"Année scolaire : {periode.annee_scolaire}", sub_s))
    content.append(Spacer(1, 3*mm))

    # ── Infos élève ──────────────────────────
    infos = [
        [Paragraph('Nom & Prénom', label_s), Paragraph(student.nom_complet, value_s),
         Paragraph('Matricule', label_s),    Paragraph(student.matricule, value_s)],
        [Paragraph('Classe', label_s),       Paragraph(str(bulletin.classe), value_s),
         Paragraph('Sexe', label_s),         Paragraph(student.get_sexe_display(), value_s)],
    ]
    infos_t = Table(infos, colWidths=['20%', '30%', '20%', '30%'])
    infos_t.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#E2E8F0')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#F8FAFC')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#F8FAFC')),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    content.append(infos_t)
    content.append(Spacer(1, 4*mm))

    # ── Tableau des notes ────────────────────
    notes = Note.objects.for_school(school).filter(
        student=student, periode=periode
    ).select_related('matiere').order_by('matiere__nom')

    header_row = [
        Paragraph('Matière', value_s), Paragraph('Coef', value_s),
        Paragraph('Note/20', value_s), Paragraph('Moy Pondérée', value_s),
        Paragraph('Appréciation', value_s),
    ]
    note_rows = [header_row]
    for n in notes:
        note_rows.append([
            Paragraph(n.matiere.nom, styles['Normal']),
            Paragraph(str(n.matiere.coefficient), styles['Normal']),
            Paragraph(f"{n.note_sur_20:.2f}", styles['Normal']),
            Paragraph(f"{n.note_ponderee:.2f}", styles['Normal']),
            Paragraph(n.appreciation or '', styles['Normal']),
        ])

    notes_t = Table(note_rows, colWidths=['35%', '10%', '15%', '15%', '25%'])
    notes_t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B4FD8')),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#E2E8F0')),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    content.append(notes_t)
    content.append(Spacer(1, 4*mm))

    # ── Résumé ────────────────────────────────
    moy = bulletin.moyenne_generale
    resume_data = [
        [Paragraph('Moyenne générale', value_s),
         Paragraph(f"{moy:.2f}/20" if moy else 'N/A', value_s),
         Paragraph('Mention', value_s),
         Paragraph(bulletin.mention or 'N/A', value_s)],
        [Paragraph('Rang', value_s),
         Paragraph(f"{bulletin.rang}/{bulletin.effectif_classe}" if bulletin.rang else 'N/A', value_s),
         Paragraph('Absences', value_s),
         Paragraph(f"{bulletin.absences_justifiees}J / {bulletin.absences_injustifiees}I", value_s)],
    ]
    resume_t = Table(resume_data, colWidths=['25%', '25%', '25%', '25%'])
    resume_t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EEF2FF')),
        ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#C7D2FE')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    content.append(resume_t)
    content.append(Spacer(1, 4*mm))

    # ── Appréciation ──────────────────────────
    if bulletin.appreciation_generale:
        content.append(Paragraph(f"Appréciation : {bulletin.appreciation_generale}", styles['Normal']))
        content.append(Spacer(1, 3*mm))

    # ── Signature ─────────────────────────────
    if bulletin.signe_par and bulletin.signature_date:
        sig_text = (
            f"Signé électroniquement par {bulletin.signe_par.get_full_name()} "
            f"le {bulletin.signature_date.strftime('%d/%m/%Y à %H:%M')} — "
            f"Hash : {bulletin.signature_hash[:32]}..."
        )
        content.append(Paragraph(sig_text, small_s))
    else:
        sig_data = [[
            Paragraph('Signature du Directeur', label_s),
            Paragraph('Signature du Parent/Tuteur', label_s),
        ]]
        sig_t = Table(sig_data, colWidths=['50%', '50%'])
        sig_t.setStyle(TableStyle([
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('PADDING', (0,0), (-1,-1), 20),
        ]))
        content.append(sig_t)

    doc.build(content)
    return buffer.getvalue()


# ─────────────────────────────────────────────
# Signature électronique bulletin
# ─────────────────────────────────────────────
def signer_bulletin(bulletin, directeur):
    """
    Appose une signature électronique SHA-256 sur un bulletin.
    Basée sur le contenu : matricule + période + moyenne + notes + directeur + timestamp.
    """
    from django.utils import timezone
    from students.models import Note

    notes = Note.objects.for_school(bulletin.school).filter(
        student=bulletin.student, periode=bulletin.periode
    ).values_list('note', flat=True)

    contenu = (
        f"{bulletin.student.matricule}|"
        f"{bulletin.periode.id}|"
        f"{bulletin.moyenne_generale}|"
        f"{','.join(str(n) for n in notes)}|"
        f"{directeur.id}|"
        f"{timezone.now().isoformat()}"
    )
    sig_hash = hashlib.sha256(contenu.encode('utf-8')).hexdigest()

    bulletin.signe_par      = directeur
    bulletin.signature_date = timezone.now()
    bulletin.signature_hash = sig_hash
    bulletin.save(update_fields=['signe_par', 'signature_date', 'signature_hash'])

    return sig_hash


# ─────────────────────────────────────────────
# Template CSV (aide à l'import)
# ─────────────────────────────────────────────
def generate_csv_template():
    """Génère un fichier CSV template avec les colonnes attendues."""
    import csv
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(COLONNES_REQUISES + COLONNES_OPTIONNELLES)
    writer.writerow([
        '2026-001', 'DUPONT', 'Jean',
        'M', '15/03/2008', 'Yaoundé', 'Camerounaise',
        'Tle A', 'DUPONT Pierre', '699000001', 'parent@email.cm', 'Commerçant',
    ])
    return output.getvalue().encode('utf-8')
