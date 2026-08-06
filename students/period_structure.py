"""
Structure canonique des périodes d'évaluation : 6 séquences, 3 trimestres, 1 annuel.

Mapping fixe :
  T1 = S1 + S2
  T2 = S3 + S4
  T3 = S5 + S6
  Annuel = moyenne des 6 moyennes de séquence
"""
from __future__ import annotations

from schools.academic_year import resolve_current_year
from students.models import PeriodeEvaluation

# Trimestre numéro → (numéro séquence A, numéro séquence B)
TRIMESTRE_SEQUENCES = {
    1: (1, 2),
    2: (3, 4),
    3: (5, 6),
}

SEQUENCE_LABELS = {
    1: 'Séquence 1',
    2: 'Séquence 2',
    3: 'Séquence 3',
    4: 'Séquence 4',
    5: 'Séquence 5',
    6: 'Séquence 6',
}

TRIMESTRE_LABELS = {
    1: 'Trimestre 1',
    2: 'Trimestre 2',
    3: 'Trimestre 3',
}

# Modes d'émission des bulletins remis aux familles
# sequentiel : S1…S6 + Annuel
# trimestriel (hybride) : S1, T1, S3, T2, S5, Annuel
EMISES_SEQUENTIEL = [
    ('sequence', 1),
    ('sequence', 2),
    ('sequence', 3),
    ('sequence', 4),
    ('sequence', 5),
    ('sequence', 6),
    ('annuel', 1),
]

EMISES_TRIMESTRIEL = [
    ('sequence', 1),
    ('trimestre', 1),
    ('sequence', 3),
    ('trimestre', 2),
    ('sequence', 5),
    ('annuel', 1),
]


def ensure_period_structure(school, annee_scolaire: str | None = None) -> list[PeriodeEvaluation]:
    """
    Crée si absentes les 6 séquences, 3 trimestres et 1 annuel pour l'année donnée.
    Retourne la liste des périodes de l'année (existantes + créées).
    """
    year = (annee_scolaire or '').strip() or resolve_current_year(school)
    created_or_existing: list[PeriodeEvaluation] = []

    for num, nom in SEQUENCE_LABELS.items():
        obj, _ = PeriodeEvaluation.objects.get_or_create(
            school=school,
            annee_scolaire=year,
            type_periode='sequence',
            numero=num,
            defaults={'nom': nom, 'is_active': True},
        )
        created_or_existing.append(obj)

    for num, nom in TRIMESTRE_LABELS.items():
        obj, _ = PeriodeEvaluation.objects.get_or_create(
            school=school,
            annee_scolaire=year,
            type_periode='trimestre',
            numero=num,
            defaults={'nom': nom, 'is_active': True},
        )
        created_or_existing.append(obj)

    annuel, _ = PeriodeEvaluation.objects.get_or_create(
        school=school,
        annee_scolaire=year,
        type_periode='annuel',
        numero=1,
        defaults={'nom': 'Annuel', 'is_active': True},
    )
    created_or_existing.append(annuel)
    return created_or_existing


def emission_keys(school) -> list[tuple[str, int]]:
    """Liste ordonnée (type_periode, numero) des périodes remises selon mode_bulletin."""
    mode = getattr(school, 'mode_bulletin', None) or 'trimestriel'
    if mode == 'sequentiel':
        return list(EMISES_SEQUENTIEL)
    return list(EMISES_TRIMESTRIEL)


def is_periode_emise(school, periode: PeriodeEvaluation) -> bool:
    return (periode.type_periode, periode.numero) in emission_keys(school)


def periodes_emises(school, annee_scolaire: str | None = None):
    """
    QuerySet / liste des périodes pour lesquelles un bulletin peut être généré,
    selon School.mode_bulletin. Seed automatique de la structure si besoin.
    """
    year = (annee_scolaire or '').strip() or resolve_current_year(school)
    ensure_period_structure(school, year)
    keys = emission_keys(school)
    qs = PeriodeEvaluation.objects.for_school(school).filter(annee_scolaire=year)
    by_key = {(p.type_periode, p.numero): p for p in qs}
    ordered = []
    for key in keys:
        p = by_key.get(key)
        if p is not None:
            ordered.append(p)
    return ordered


def sequences_for_trimestre(school, trimestre: PeriodeEvaluation):
    """Retourne (seq_a, seq_b) pour un trimestre, ou (None, None) si introuvable."""
    pair = TRIMESTRE_SEQUENCES.get(trimestre.numero)
    if not pair:
        return None, None
    num_a, num_b = pair
    qs = PeriodeEvaluation.objects.for_school(school).filter(
        annee_scolaire=trimestre.annee_scolaire,
        type_periode='sequence',
        numero__in=[num_a, num_b],
    )
    by_num = {p.numero: p for p in qs}
    return by_num.get(num_a), by_num.get(num_b)


def all_sequences(school, annee_scolaire: str) -> list[PeriodeEvaluation]:
    ensure_period_structure(school, annee_scolaire)
    return list(
        PeriodeEvaluation.objects.for_school(school)
        .filter(annee_scolaire=annee_scolaire, type_periode='sequence')
        .order_by('numero')
    )
