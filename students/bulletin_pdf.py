"""
EduCore – Génération PDF du bulletin de notes (modèle officiel bilingue).

Structure inspirée des bulletins camerounais / ouest-africains :
  - En-tête république FR (gauche) / EN (droite)
  - Logo + titre + identité école au centre
  - Bloc élève
  - Tableau matières (coef, note, note×coef, rang matière, appréciation)
  - Totaux, moyenne, rang, moyenne de classe, absences
  - Visas parent / titulaire / chef d'établissement + date d'impression
"""
from __future__ import annotations

import io

from django.db.models import Avg
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from schools.document_branding import school_logo_image
from schools.document_i18n import (
    bulletin_labels,
    is_document_english,
    localize_periode_nom,
    translate_mention,
)
from students.models import Bulletin, Note, appreciation_for_moyenne

INK = colors.HexColor('#0F172A')
MUTED = colors.HexColor('#475569')
LINE = colors.HexColor('#94A3B8')
HEADER_BG = colors.HexColor('#1E293B')
ROW_ALT = colors.HexColor('#F1F5F9')
TOTAL_BG = colors.HexColor('#E2E8F0')
ACCENT_BG = colors.HexColor('#EEF2FF')
# Ligne complète en rouge quand l'élève est en dessous de la moyenne (10/20)
FAIL_ROW_BG = colors.HexColor('#FDE8E8')
BOX = colors.HexColor('#CBD5E1')


def _fmt_date(d, en: bool = False) -> str:
    if not d:
        return '—'
    if hasattr(d, 'strftime'):
        return d.strftime('%d/%m/%Y')
    return str(d)


def _fmt_decimal(value, digits: int = 2) -> str:
    if value is None:
        return '—'
    return f'{float(value):.{digits}f}'


def _fmt_coef(value) -> str:
    if value is None:
        return '—'
    num = float(value)
    return str(int(num)) if num == int(num) else f'{num:.2f}'


def _safe_name(user) -> str:
    if not user:
        return ''
    full = (user.get_full_name() or '').strip()
    return full or getattr(user, 'username', '') or ''


def _school_contact_lines(school) -> list[str]:
    lines = []
    address = (getattr(school, 'address', '') or '').strip()
    city = (getattr(school, 'city', '') or '').strip()
    country = (getattr(school, 'country', '') or '').strip()
    loc = ', '.join(p for p in (address, city, country) if p)
    if loc:
        lines.append(loc)
    phone = (getattr(school, 'phone', '') or '').strip()
    email = (getattr(school, 'email', '') or '').strip()
    if phone:
        lines.append(f'Tél. / Tel.: {phone}')
    if email:
        lines.append(email)
    return lines


def _class_average(bulletin: Bulletin):
    qs = (
        Bulletin.objects.for_school(bulletin.school)
        .filter(classe=bulletin.classe, periode=bulletin.periode, moyenne_generale__isnull=False)
    )
    agg = qs.aggregate(moy=Avg('moyenne_generale'))
    moy = agg.get('moy')
    return round(float(moy), 2) if moy is not None else None


def _subject_ranks(school, classe, periode, notes):
    """Rang de l'élève par matière (1 = meilleure note) parmi la classe."""
    ranks = {}
    matiere_ids = [n.matiere_id for n in notes]
    if not matiere_ids:
        return ranks

    peers = (
        Note.objects.for_school(school)
        .filter(periode=periode, matiere_id__in=matiere_ids, student__classe=classe, student__is_active=True)
        .select_related('matiere')
    )
    by_matiere: dict[int, list] = {}
    for peer in peers:
        by_matiere.setdefault(peer.matiere_id, []).append(peer.note_sur_20)

    for n in notes:
        scores = sorted(by_matiere.get(n.matiere_id, []), reverse=True)
        try:
            ranks[n.matiere_id] = scores.index(n.note_sur_20) + 1
        except ValueError:
            ranks[n.matiere_id] = None
    return ranks


def _totals(notes):
    total_points = sum(n.note_ponderee for n in notes)
    total_coef = sum(float(n.matiere.coefficient) for n in notes)
    return total_points, total_coef


def generate_bulletin_pdf(bulletin: Bulletin, lang: str | None = None) -> bytes:
    """
    Génère le PDF du bulletin. Retourne les bytes.
    Le paramètre optionnel `lang` ('fr' ou 'en') permet de forcer le téléchargement
    dans la langue souhaitée, quel que soit le système éducatif de l'établissement.
    """
    school = bulletin.school
    student = bulletin.student
    periode = bulletin.periode
    classe = bulletin.classe

    if lang and str(lang).strip().lower() in ('en', 'english', 'anglais'):
        en = True
    elif lang and str(lang).strip().lower() in ('fr', 'french', 'francais', 'français'):
        en = False
    else:
        en = is_document_english(school, student, classe=classe)

    L = bulletin_labels(en)
    bilingual = (getattr(school, 'education_system', '') or '').lower() == 'bilingual' and not lang

    styles = getSampleStyleSheet()
    tiny = ParagraphStyle(
        'BTiny', parent=styles['Normal'], fontName='Helvetica',
        fontSize=6.5, textColor=MUTED, alignment=TA_CENTER, leading=8,
    )
    tiny_l = ParagraphStyle('BTinyL', parent=tiny, alignment=TA_LEFT)
    tiny_r = ParagraphStyle('BTinyR', parent=tiny, alignment=TA_RIGHT)
    school_name_s = ParagraphStyle(
        'BSchool', parent=styles['Normal'], fontName='Helvetica-Bold',
        fontSize=10, textColor=INK, alignment=TA_CENTER, leading=12,
    )
    title_s = ParagraphStyle(
        'BTitle', parent=styles['Normal'], fontName='Helvetica-Bold',
        fontSize=12, textColor=INK, alignment=TA_CENTER, leading=14,
        spaceBefore=1 * mm, spaceAfter=1 * mm,
    )
    year_s = ParagraphStyle(
        'BYear', parent=styles['Normal'], fontName='Helvetica',
        fontSize=8, textColor=MUTED, alignment=TA_CENTER, spaceAfter=2 * mm,
    )
    label_s = ParagraphStyle(
        'BLabel', parent=styles['Normal'], fontName='Helvetica',
        fontSize=7, textColor=MUTED, leading=9,
    )
    value_s = ParagraphStyle(
        'BValue', parent=styles['Normal'], fontName='Helvetica-Bold',
        fontSize=8, textColor=INK, leading=10,
    )
    name_bar_s = ParagraphStyle(
        'BNameBar', parent=styles['Normal'], fontName='Helvetica-Bold',
        fontSize=11, textColor=colors.white, alignment=TA_LEFT, leading=13,
    )
    name_bar_r = ParagraphStyle('BNameBarR', parent=name_bar_s, alignment=TA_RIGHT, fontSize=9)
    th_s = ParagraphStyle(
        'BTh', parent=styles['Normal'], fontName='Helvetica-Bold',
        fontSize=7, textColor=colors.white, alignment=TA_CENTER, leading=9,
    )
    td_s = ParagraphStyle(
        'BTd', parent=styles['Normal'], fontName='Helvetica',
        fontSize=7.5, textColor=INK, alignment=TA_CENTER, leading=9,
    )
    # Notes sous la moyenne (10/20) : rouge
    FAIL_COLOR = colors.HexColor('#DC2626')
    td_red = ParagraphStyle('BTdRed', parent=td_s, textColor=FAIL_COLOR)
    td_red_bold = ParagraphStyle('BTdRedB', parent=td_red, fontName='Helvetica-Bold')
    td_l = ParagraphStyle('BTdL', parent=td_s, alignment=TA_LEFT)
    td_bold = ParagraphStyle('BTdB', parent=td_s, fontName='Helvetica-Bold')
    box_title = ParagraphStyle(
        'BBoxT', parent=styles['Normal'], fontName='Helvetica-Bold',
        fontSize=7.5, textColor=INK, alignment=TA_CENTER, leading=9,
    )
    box_body = ParagraphStyle(
        'BBoxB', parent=styles['Normal'], fontName='Helvetica',
        fontSize=7.5, textColor=INK, alignment=TA_LEFT, leading=10,
    )
    foot_s = ParagraphStyle(
        'BFoot', parent=styles['Normal'], fontName='Helvetica',
        fontSize=6.5, textColor=MUTED, alignment=TA_RIGHT, leading=8,
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=10 * mm, rightMargin=10 * mm,
        topMargin=8 * mm, bottomMargin=8 * mm,
    )
    content = []
    page_w = A4[0] - 20 * mm

    # ── 1. En-tête république FR | EN ──────────────────────────────
    republic = Table(
        [[
            Paragraph(
                'RÉPUBLIQUE DU CAMEROUN<br/>Paix – Travail – Patrie<br/>'
                '*********<br/>MINISTÈRE DES ENSEIGNEMENTS SECONDAIRES',
                tiny_l,
            ),
            Paragraph(
                'REPUBLIC OF CAMEROON<br/>Peace – Work – Fatherland<br/>'
                '*********<br/>MINISTRY OF SECONDARY EDUCATION',
                tiny_r,
            ),
        ]],
        colWidths=[page_w * 0.5, page_w * 0.5],
    )
    republic.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('LINEBELOW', (0, 0), (-1, -1), 0.6, LINE),
    ]))
    content.append(republic)
    content.append(Spacer(1, 2 * mm))

    # ── 2. École (gauche) | Logo + titre (centre) | École (droite) ─
    logo_img = school_logo_image(school, width_mm=18, height_mm=18)
    school_title = (school.name or 'EduCore').upper()
    contact_lines = _school_contact_lines(school)
    contact_html = '<br/>'.join(contact_lines) if contact_lines else ''

    left_school = [
        Paragraph(school_title, ParagraphStyle('SL', parent=school_name_s, alignment=TA_LEFT, fontSize=8)),
    ]
    if contact_html:
        left_school.append(Paragraph(contact_html, tiny_l))

    right_school = [
        Paragraph(school_title, ParagraphStyle('SR', parent=school_name_s, alignment=TA_RIGHT, fontSize=8)),
    ]
    if contact_html:
        right_school.append(Paragraph(contact_html, tiny_r))

    loc_periode_nom = localize_periode_nom(getattr(periode, 'nom', '') or '', en=en)
    if bilingual:
        doc_title = L['title_bilingual'].format(periode=loc_periode_nom.upper())
        year_line = L['academic_year_bilingual'].format(year=periode.annee_scolaire)
    else:
        doc_title = L['title'].format(periode=loc_periode_nom.upper())
        year_line = L['academic_year'].format(year=periode.annee_scolaire)

    center_bits = []
    if logo_img is not None:
        center_bits.append(logo_img)
    center_bits.append(Paragraph(doc_title, title_s))
    center_bits.append(Paragraph(year_line, year_s))

    identity = Table(
        [[left_school, center_bits, right_school]],
        colWidths=[page_w * 0.32, page_w * 0.36, page_w * 0.32],
    )
    identity.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ('LEFTPADDING', (0, 0), (-1, -1), 1),
        ('RIGHTPADDING', (0, 0), (-1, -1), 1),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    content.append(identity)
    content.append(Spacer(1, 2 * mm))

    # ── 3. Bandeau élève ───────────────────────────────────────────
    name_row = Table(
        [[
            Paragraph(student.nom_complet.upper(), name_bar_s),
            Paragraph(f"{L['matricule']}: {student.matricule}", name_bar_r),
        ]],
        colWidths=[page_w * 0.65, page_w * 0.35],
    )
    name_row.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), HEADER_BG),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    content.append(name_row)

    dob = _fmt_date(student.date_naissance, en)
    if student.lieu_naissance:
        dob = f'{dob} {L["born_at"]} {student.lieu_naissance}' if dob != '—' else student.lieu_naissance
    titulaire = _safe_name(getattr(classe, 'titulaire', None))
    effectif = bulletin.effectif_classe or getattr(classe, 'effectif_actuel', None) or '—'
    redoublant = L['yes'] if student.is_redoublant else L['no']

    student_grid = [
        [
            Paragraph(f"<b>{L['class']}</b> : {classe}", value_s),
            Paragraph(f"<b>{L['effectif']}</b> : {effectif}", value_s),
            Paragraph(f"<b>{L['gender']}</b> : {student.get_sexe_display()}", value_s),
        ],
        [
            Paragraph(f"<b>{L['dob']}</b> : {dob}", value_s),
            Paragraph(f"<b>{L['nationality']}</b> : {student.nationalite or '—'}", value_s),
            Paragraph(f"<b>{L['repeater']}</b> : {redoublant}", value_s),
        ],
        [
            Paragraph(f"<b>{L['class_teacher']}</b> : {titulaire or '—'}", value_s),
            Paragraph(f"<b>{L['parent_phone']}</b> : {student.phone_parent or '—'}", value_s),
            Paragraph(f"<b>{L['parent_name']}</b> : {student.nom_parent or '—'}", value_s),
        ],
    ]
    student_t = Table(student_grid, colWidths=[page_w / 3.0] * 3)
    student_t.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.6, LINE),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, BOX),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    content.append(student_t)
    content.append(Spacer(1, 3 * mm))

    # ── 4. Tableau des notes (selon type de période) ───────────────
    from students.bulletin_averages import detail_annuel, detail_trimestre
    from students.models import Bulletin as BulletinModel

    type_periode = periode.type_periode
    total_points = 0
    total_coef = 0
    extra_before_summary = []
    # Index de lignes (matières) sous la moyenne → fond rouge sur TOUTE la ligne
    fail_rows: list[int] = []

    if type_periode == 'trimestre':
        detail = detail_trimestre(school, student, periode)
        total_points = detail['total_points']
        total_coef = detail['total_coef']
        label_a = detail['seq_a'].nom if detail['seq_a'] else L['seq_a']
        label_b = detail['seq_b'].nom if detail['seq_b'] else L['seq_b']
        header = [
            Paragraph(L['subject'], th_s),
            Paragraph(label_a, th_s),
            Paragraph(label_b, th_s),
            Paragraph(L['avg_subject'], th_s),
            Paragraph(L['coef'], th_s),
            Paragraph(L['weighted'], th_s),
            Paragraph(L['appreciation'], th_s),
        ]
        rows = [header]
        for row in detail['rows']:
            appr_disp = translate_mention(row['appreciation'], en=en)
            if row['moyenne'] is not None and row['moyenne'] < 10:
                fail_rows.append(len(rows))
            rows.append([
                Paragraph(row['matiere_nom'], td_l),
                Paragraph(_fmt_decimal(row['note_a']), td_red if row['note_a'] is not None and row['note_a'] < 10 else td_s),
                Paragraph(_fmt_decimal(row['note_b']), td_red if row['note_b'] is not None and row['note_b'] < 10 else td_s),
                Paragraph(_fmt_decimal(row['moyenne']), td_red if row['moyenne'] is not None and row['moyenne'] < 10 else td_s),
                Paragraph(_fmt_coef(row['coefficient']), td_s),
                Paragraph(_fmt_decimal(row['note_ponderee']), td_s),
                Paragraph(appr_disp, td_s),
            ])
        rows.append([
            Paragraph(L['totals'], td_bold),
            Paragraph('', td_s),
            Paragraph('', td_s),
            Paragraph('', td_s),
            Paragraph(_fmt_coef(total_coef), td_bold),
            Paragraph(_fmt_decimal(total_points), td_bold),
            Paragraph('', td_s),
        ])
        col_w = [
            page_w * 0.22, page_w * 0.12, page_w * 0.12, page_w * 0.10,
            page_w * 0.08, page_w * 0.12, page_w * 0.24,
        ]
        extra_before_summary.append(Paragraph(
            L['seq_averages_reminder'].format(
                a_label=label_a,
                a=_fmt_decimal(detail['moy_seq_a']),
                b_label=label_b,
                b=_fmt_decimal(detail['moy_seq_b']),
            ),
            label_s,
        ))
    elif type_periode == 'annuel':
        detail = detail_annuel(school, student, periode)
        total_points = detail['total_points']
        total_coef = detail['total_coef']
        sequences = detail['sequences']
        header = [Paragraph(L['subject'], th_s)]
        for seq in sequences:
            header.append(Paragraph(L['seq_short'].format(n=seq.numero), th_s))
        header.extend([
            Paragraph(L['annual_avg'], th_s),
            Paragraph(L['coef'], th_s),
            Paragraph(L['appreciation'], th_s),
        ])
        rows = [header]
        for row in detail['rows']:
            if row['moyenne'] is not None and row['moyenne'] < 10:
                fail_rows.append(len(rows))
            cells = [Paragraph(row['matiere_nom'], td_l)]
            for seq in sequences:
                val = row['notes_seq'].get(seq.numero)
                cells.append(Paragraph(
                    _fmt_decimal(val),
                    td_red if val is not None and val < 10 else td_s,
                ))
            cells.append(Paragraph(
                _fmt_decimal(row['moyenne']),
                td_red if row['moyenne'] is not None and row['moyenne'] < 10 else td_s,
            ))
            cells.append(Paragraph(_fmt_coef(row['coefficient']), td_s))
            cells.append(Paragraph(translate_mention(row['appreciation'], en=en), td_s))
            rows.append(cells)
        total_row = [Paragraph(L['totals'], td_bold)]
        total_row.extend([Paragraph('', td_s) for _ in sequences])
        total_row.extend([
            Paragraph(_fmt_decimal(total_points), td_bold),
            Paragraph(_fmt_coef(total_coef), td_bold),
            Paragraph('', td_s),
        ])
        rows.append(total_row)
        n_seq = max(len(sequences), 1)
        seq_w = page_w * 0.42 / n_seq
        col_w = [page_w * 0.18] + [seq_w] * n_seq + [page_w * 0.12, page_w * 0.08, page_w * 0.20]
        # Ajuster si trop large
        while sum(col_w) > page_w + 0.1:
            col_w[-1] -= 1
    else:
        notes = list(
            Note.objects.for_school(school)
            .filter(student=student, periode=periode)
            .select_related('matiere', 'matiere__enseignant')
            .order_by('matiere__nom')
        )
        ranks = _subject_ranks(school, classe, periode, notes)
        total_points, total_coef = _totals(notes)

        header = [
            Paragraph(L['subject'], th_s),
            Paragraph(L['coef'], th_s),
            Paragraph(L['grade_20'], th_s),
            Paragraph(L['weighted'], th_s),
            Paragraph(L['rank_subject'], th_s),
            Paragraph(L['appreciation'], th_s),
            Paragraph(L['teacher'], th_s),
        ]
        rows = [header]
        for n in notes:
            appr = n.appreciation or appreciation_for_moyenne(n.note_sur_20)
            appr_disp = translate_mention(appr, en=en)
            teacher = _safe_name(n.matiere.enseignant) if n.matiere else ''
            rang_m = ranks.get(n.matiere_id)
            if n.note_sur_20 < 10:
                fail_rows.append(len(rows))
            rows.append([
                Paragraph(n.matiere.nom, td_l),
                Paragraph(_fmt_coef(n.matiere.coefficient), td_s),
                Paragraph(_fmt_decimal(n.note_sur_20), td_red if n.note_sur_20 < 10 else td_s),
                Paragraph(_fmt_decimal(n.note_ponderee), td_s),
                Paragraph(str(rang_m) if rang_m else '—', td_s),
                Paragraph(appr_disp, td_s),
                Paragraph(teacher or '—', td_s),
            ])

        rows.append([
            Paragraph(L['totals'], td_bold),
            Paragraph(_fmt_coef(total_coef), td_bold),
            Paragraph('', td_s),
            Paragraph(_fmt_decimal(total_points), td_bold),
            Paragraph('', td_s),
            Paragraph('', td_s),
            Paragraph('', td_s),
        ])

        col_w = [
            page_w * 0.22, page_w * 0.08, page_w * 0.10, page_w * 0.12,
            page_w * 0.08, page_w * 0.18, page_w * 0.22,
        ]

    notes_t = Table(rows, colWidths=col_w, repeatRows=1)
    style_cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('BACKGROUND', (0, -1), (-1, -1), TOTAL_BG),
        ('GRID', (0, 0), (-1, -1), 0.35, LINE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 2),
        ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]
    for i in range(1, len(rows) - 1):
        if i % 2 == 0 and i not in fail_rows:
            style_cmds.append(('BACKGROUND', (0, i), (-1, i), ROW_ALT))
    # Lignes sous 10/20 : fond rouge sur toute la ligne (au-dessus de l'alternance)
    for i in fail_rows:
        style_cmds.append(('BACKGROUND', (0, i), (-1, i), FAIL_ROW_BG))
    notes_t.setStyle(TableStyle(style_cmds))
    content.append(notes_t)
    for extra in extra_before_summary:
        content.append(Spacer(1, 1.5 * mm))
        content.append(extra)
    content.append(Spacer(1, 3 * mm))

    # ── 5. Résumé : moyenne / rang / classe / absences ─────────────
    moy = bulletin.moyenne_generale
    mention = translate_mention(bulletin.mention or appreciation_for_moyenne(moy), en=en) or '—'
    moy_classe = _class_average(bulletin)
    rang_txt = (
        f'{bulletin.rang} / {bulletin.effectif_classe}'
        if bulletin.rang and bulletin.effectif_classe
        else (str(bulletin.rang) if bulletin.rang else '—')
    )
    abs_j = bulletin.absences_justifiees or 0
    abs_i = bulletin.absences_injustifiees or 0
    retards = bulletin.retards or 0

    summary = [
        [
            Paragraph(L['overall_average'], label_s),
            Paragraph(
                f'{_fmt_decimal(moy)}/20' if moy is not None else '—',
                td_red_bold if (moy is not None and moy < 10) else value_s,
            ),
            Paragraph(L['mention'], label_s),
            Paragraph(mention, value_s),
        ],
        [
            Paragraph(L['rank'], label_s),
            Paragraph(rang_txt, value_s),
            Paragraph(L['class_average'], label_s),
            Paragraph(f'{_fmt_decimal(moy_classe)}/20' if moy_classe is not None else '—', value_s),
        ],
        [
            Paragraph(L['absences_justified'], label_s),
            Paragraph(f'{abs_j} h', value_s),
            Paragraph(L['absences_unjustified'], label_s),
            Paragraph(f'{abs_i} h', value_s),
        ],
        [
            Paragraph(L['lates'], label_s),
            Paragraph(str(retards), value_s),
            Paragraph(L['total_points'], label_s),
            Paragraph(f'{_fmt_decimal(total_points)} / {_fmt_coef(total_coef)}', value_s),
        ],
    ]
    summary_t = Table(summary, colWidths=[page_w * 0.28, page_w * 0.22, page_w * 0.28, page_w * 0.22])
    summary_t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), ACCENT_BG),
        ('BOX', (0, 0), (-1, -1), 0.7, colors.HexColor('#6366F1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#C7D2FE')),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    content.append(summary_t)
    content.append(Spacer(1, 3 * mm))

    # ── 6. Observations du conseil (+ décision annuel) ─────────────
    appr_gen = bulletin.appreciation_generale or translate_mention(
        bulletin.mention or appreciation_for_moyenne(moy), en=False
    )
    if en and bulletin.appreciation_generale:
        appr_text = bulletin.appreciation_generale
    else:
        appr_text = translate_mention(appr_gen, en=en) if appr_gen else '—'

    obs = Table(
        [[
            Paragraph(L['council_remarks'], box_title),
        ], [
            Paragraph(appr_text or '—', box_body),
        ]],
        colWidths=[page_w],
        rowHeights=[7 * mm, 16 * mm],
    )
    obs.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.6, LINE),
        ('BACKGROUND', (0, 0), (-1, 0), TOTAL_BG),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, 0), 3),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 3),
        ('TOPPADDING', (0, 1), (-1, 1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, 1), 6),
        ('VALIGN', (0, 1), (-1, 1), 'TOP'),
    ]))
    content.append(obs)
    content.append(Spacer(1, 3 * mm))

    if type_periode == 'annuel':
        decision = bulletin.decision or ''
        if decision == BulletinModel.DECISION_ADMIS:
            decision_txt = L['decision_admitted']
        elif decision == BulletinModel.DECISION_REDOUBLE:
            decision_txt = L['decision_repeating']
        else:
            decision_txt = L['decision_pending']
        decision_box = Table(
            [[
                Paragraph(L['council_decision'], box_title),
            ], [
                Paragraph(f'<b>{decision_txt}</b>', box_body),
            ]],
            colWidths=[page_w],
            rowHeights=[7 * mm, 12 * mm],
        )
        decision_box.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor('#0F766E')),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#CCFBF1')),
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#F0FDFA')),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('VALIGN', (0, 1), (-1, 1), 'MIDDLE'),
        ]))
        content.append(decision_box)
        content.append(Spacer(1, 3 * mm))

    # ── 7. Signatures : parent | titulaire | directeur ─────────────
    now = timezone.now()
    printed = timezone.localtime(now) if timezone.is_aware(now) else now
    printed_str = printed.strftime('%d/%m/%Y %H:%M')

    sig_principal = ''
    if bulletin.signe_par and bulletin.signature_date:
        sig_principal = L['signed_by_short'].format(
            name=_safe_name(bulletin.signe_par),
            date=bulletin.signature_date.strftime('%d/%m/%Y'),
        )

    sig_table = Table(
        [[
            Paragraph(L['sig_parent'], box_title),
            Paragraph(L['sig_class_teacher'], box_title),
            Paragraph(L['sig_director'], box_title),
        ], [
            Paragraph('', box_body),
            Paragraph(titulaire or '', box_body),
            Paragraph(sig_principal or '', box_body),
        ]],
        colWidths=[page_w / 3.0] * 3,
        rowHeights=[8 * mm, 22 * mm],
    )
    sig_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.6, LINE),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, BOX),
        ('BACKGROUND', (0, 0), (-1, 0), TOTAL_BG),
        ('VALIGN', (0, 0), (-1, 0), 'MIDDLE'),
        ('VALIGN', (0, 1), (-1, 1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    content.append(sig_table)
    content.append(Spacer(1, 2 * mm))

    if bulletin.signature_hash:
        content.append(Paragraph(
            L['signed_by'].format(
                name=_safe_name(bulletin.signe_par),
                date=bulletin.signature_date.strftime('%d/%m/%Y %H:%M') if bulletin.signature_date else '',
                hash=bulletin.signature_hash[:32],
            ),
            foot_s,
        ))

    content.append(Paragraph(L['printed_on'].format(date=printed_str), foot_s))

    # Footer school line
    footer_bits = [school_title]
    footer_bits.extend(contact_lines[:2])
    content.append(Paragraph(' · '.join(footer_bits), ParagraphStyle(
        'BFooter', parent=foot_s, alignment=TA_CENTER, fontSize=6,
    )))

    doc.build(content)
    return buffer.getvalue()
