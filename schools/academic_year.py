"""
Helpers année scolaire — labels string autoritatifs via SchoolAcademicYear.
Pas de FK sur les modèles métier ; le join reste le libellé AAAA-AAAA.
"""
from __future__ import annotations

DEFAULT_YEAR = '2025-2026'


def resolve_current_year(school) -> str:
    """
    Année courante de l'école.
    Priorité : SchoolAcademicYear.is_current → school.current_year → défaut.
    """
    if school is None:
        return DEFAULT_YEAR
    from .models import SchoolAcademicYear

    label = (
        SchoolAcademicYear.objects.filter(school=school, is_current=True)
        .values_list('label', flat=True)
        .first()
    )
    if label:
        return label
    return (getattr(school, 'current_year', None) or DEFAULT_YEAR).strip() or DEFAULT_YEAR
