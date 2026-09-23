"""
Calcul des moyennes de bulletin : séquence, trimestre, annuel + décision.
"""
from __future__ import annotations

from decimal import Decimal

from students.models import Bulletin, Note, PeriodeEvaluation, appreciation_for_moyenne
from students.period_structure import (
    all_sequences,
    sequences_for_trimestre,
)


def _weighted_average_from_notes(notes) -> float | None:
    if not notes:
        return None
    total_pond = sum(n.note_ponderee for n in notes)
    total_coef = sum(float(n.matiere.coefficient) for n in notes)
    if total_coef == 0:
        return None
    return round(total_pond / total_coef, 2)


def moyenne_sequence(school, student, periode: PeriodeEvaluation) -> float | None:
    """Moyenne générale pondérée des notes de la séquence."""
    notes = list(
        Note.objects.for_school(school)
        .filter(student=student, periode=periode)
        .select_related('matiere')
    )
    return _weighted_average_from_notes(notes)


def _note_sur_20(school, student, matiere, periode) -> float | None:
    if periode is None:
        return None
    note = (
        Note.objects.for_school(school)
        .filter(student=student, matiere=matiere, periode=periode)
        .select_related('matiere')
        .first()
    )
    return note.note_sur_20 if note else None


def _avg_two(a: float | None, b: float | None) -> float | None:
    """Moyenne de deux notes ; si une seule dispo, utilise celle-ci."""
    if a is None and b is None:
        return None
    if a is None:
        return round(float(b), 2)
    if b is None:
        return round(float(a), 2)
    return round((float(a) + float(b)) / 2, 2)


def detail_trimestre(school, student, periode: PeriodeEvaluation) -> dict:
    """
    Détail matière pour un trimestre : notes Sa/Sb, moyenne matière, coef, pondéré.
    Retourne {rows, moyenne_generale, seq_a, seq_b, moy_seq_a, moy_seq_b}.
    """
    seq_a, seq_b = sequences_for_trimestre(school, periode)
    from students.models import Matiere

    # Matières ayant au moins une note sur Sa ou Sb
    matiere_ids = set()
    for seq in (seq_a, seq_b):
        if seq is None:
            continue
        matiere_ids.update(
            Note.objects.for_school(school)
            .filter(student=student, periode=seq)
            .values_list('matiere_id', flat=True)
        )

    matieres = list(
        Matiere.objects.for_school(school)
        .filter(id__in=matiere_ids)
        .order_by('nom')
    )

    rows = []
    total_pond = 0.0
    total_coef = 0.0
    for matiere in matieres:
        na = _note_sur_20(school, student, matiere, seq_a)
        nb = _note_sur_20(school, student, matiere, seq_b)
        moy = _avg_two(na, nb)
        if moy is None:
            continue
        coef = float(matiere.coefficient)
        pond = round(moy * coef, 2)
        rows.append({
            'matiere_id': matiere.id,
            'matiere_nom': matiere.nom,
            'coefficient': coef,
            'note_a': na,
            'note_b': nb,
            'moyenne': moy,
            'note_ponderee': pond,
            'appreciation': appreciation_for_moyenne(moy),
            'enseignant': matiere.enseignant,
        })
        total_pond += pond
        total_coef += coef

    moyenne = round(total_pond / total_coef, 2) if total_coef else None
    if moyenne is None:
        moyenne = moyenne_sequence(school, student, periode)
    return {
        'rows': rows,
        'moyenne_generale': moyenne,
        'seq_a': seq_a,
        'seq_b': seq_b,
        'moy_seq_a': moyenne_sequence(school, student, seq_a) if seq_a else None,
        'moy_seq_b': moyenne_sequence(school, student, seq_b) if seq_b else None,
        'total_points': round(total_pond, 2) if total_coef else 0,
        'total_coef': total_coef,
    }


def detail_annuel(school, student, periode: PeriodeEvaluation) -> dict:
    """
    Annuel = moyenne des moyennes générales de séquence disponibles / N.
    Détail matière : note de chaque séquence + moyenne annuelle matière.
    """
    sequences = all_sequences(school, periode.annee_scolaire)
    seq_moyennes = []
    for seq in sequences:
        moy = moyenne_sequence(school, student, seq)
        if moy is not None:
            seq_moyennes.append((seq, moy))

    if seq_moyennes:
        moyenne_generale = round(
            sum(m for _, m in seq_moyennes) / len(seq_moyennes), 2
        )
    else:
        moyenne_generale = None

    from students.models import Matiere

    matiere_ids = set()
    for seq in sequences:
        matiere_ids.update(
            Note.objects.for_school(school)
            .filter(student=student, periode=seq)
            .values_list('matiere_id', flat=True)
        )
    matieres = list(
        Matiere.objects.for_school(school)
        .filter(id__in=matiere_ids)
        .order_by('nom')
    )

    rows = []
    total_pond = 0.0
    total_coef = 0.0
    for matiere in matieres:
        notes_by_seq = {}
        vals = []
        for seq in sequences:
            n = _note_sur_20(school, student, matiere, seq)
            notes_by_seq[seq.numero] = n
            if n is not None:
                vals.append(n)
        if not vals:
            continue
        moy = round(sum(vals) / len(vals), 2)
        coef = float(matiere.coefficient)
        pond = round(moy * coef, 2)
        rows.append({
            'matiere_id': matiere.id,
            'matiere_nom': matiere.nom,
            'coefficient': coef,
            'notes_seq': notes_by_seq,
            'moyenne': moy,
            'note_ponderee': pond,
            'appreciation': appreciation_for_moyenne(moy),
            'enseignant': matiere.enseignant,
        })
        total_pond += pond
        total_coef += coef

    seuil = getattr(school, 'seuil_admission', None)
    if seuil is None:
        seuil = Decimal('10')
    decision = ''
    if moyenne_generale is not None:
        decision = (
            Bulletin.DECISION_ADMIS
            if Decimal(str(moyenne_generale)) >= Decimal(str(seuil))
            else Bulletin.DECISION_REDOUBLE
        )

    return {
        'rows': rows,
        'moyenne_generale': moyenne_generale,
        'sequences': sequences,
        'seq_moyennes': {seq.numero: moy for seq, moy in seq_moyennes},
        'decision': decision,
        'total_points': round(total_pond, 2) if total_coef else 0,
        'total_coef': total_coef,
        # N = nb de séquences avec moyenne (pas forcément 6)
        'n_sequences': len(seq_moyennes),
    }


def calculer_moyenne_bulletin(bulletin: Bulletin):
    """
    Calcule et persiste moyenne / mention / décision selon type_periode.
    - sequence : notes de la période
    - trimestre : moyenne matière (Sa+Sb)/2 puis pondération
    - annuel : moyenne des moyennes générales de séquence + décision
    """
    school = bulletin.school
    student = bulletin.student
    periode = bulletin.periode
    update_fields = ['moyenne_generale', 'mention', 'appreciation_generale']

    if periode.type_periode == 'sequence':
        notes = list(
            Note.objects.for_school(school)
            .filter(student=student, periode=periode)
            .select_related('matiere')
        )
        moyenne = _weighted_average_from_notes(notes)
        for n in notes:
            if not n.appreciation:
                n.appreciation = appreciation_for_moyenne(n.note_sur_20)
                n.save(update_fields=['appreciation'])
        bulletin.decision = ''
        update_fields.append('decision')
    elif periode.type_periode == 'trimestre':
        detail = detail_trimestre(school, student, periode)
        moyenne = detail['moyenne_generale']
        bulletin.decision = ''
        update_fields.append('decision')
    elif periode.type_periode == 'annuel':
        detail = detail_annuel(school, student, periode)
        moyenne = detail['moyenne_generale']
        bulletin.decision = detail['decision']
        update_fields.append('decision')
    else:
        moyenne = None

    bulletin.moyenne_generale = moyenne
    bulletin.mention = appreciation_for_moyenne(moyenne) if moyenne is not None else ''
    if not bulletin.appreciation_generale and bulletin.mention:
        bulletin.appreciation_generale = bulletin.mention
    bulletin.save(update_fields=update_fields)
    return moyenne
