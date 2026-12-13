"""
Rubrique « Archives » — consultation des années scolaires terminées.

Principe :
- L'école marque une année comme achevée via l'endpoint d'archivage
  (POST /api/schools/academic-years/<id>/archive/). Ce passage :
    1. marque SchoolAcademicYear.is_archived + archived_at ;
    2. fige un « snapshot » : classes de l'année + élèves (matricule,
       identité, classe), totaux bulletins / tableaux d'honneur /
       transactions ;
- Les données BRUTES (bulletins, notes, tableaux d'honneur, paiements)
  restent en base : l'archive est une carte de consultation, pas une copie.
  La consultation / impression passe par les générateurs PDF existants
  (bulletin, tableau d'honneur, reçu).
- Réversibilité : une année archivée est en lecture seule — les générations
  de bulletins, saisies de notes et émissions de tableaux d'honneur sur ses
  périodes sont refusées (assert_periode_writable).
"""
import logging

logger = logging.getLogger('educore')


def archived_year_labels(school) -> set[str]:
    """Libellés des années archivées de l'école."""
    if school is None:
        return set()
    from schools.models import SchoolAcademicYear

    rows = (
        SchoolAcademicYear.objects
        .filter(school=school, is_archived=True)
        .values_list('label', flat=True)
    )
    return set(rows) - {''}


def periode_year_archived(school, periode) -> bool:
    """True si la période appartient à une année archivée."""
    if periode is None:
        return False
    return (periode.annee_scolaire or '') in archived_year_labels(school)


def assert_periode_writable(school, periode):
    from rest_framework.exceptions import PermissionDenied

    if periode_year_archived(school, periode):
        raise PermissionDenied(
            f"Année « {periode.annee_scolaire} » archivée : consultation "
            "seulement. Les écritures passent par l'année en cours."
        )


def year_periode_ids(school, year_label: str) -> list[int]:
    """IDs des périodes de l'année (recensement)."""
    from students.models import PeriodeEvaluation

    return list(
        PeriodeEvaluation.objects.for_school(school)
        .filter(annee_scolaire=year_label)
        .values_list('id', flat=True)
    )


def year_classes_students(school, year_label: str) -> list[dict]:
    """
    Recense ce qui existait pendant l'année :
    classes (via bulletins — la classe pointée au moment de la génération)
    + élèves (bulletins ∪ notes de l'année).
    """
    from students.models import Bulletin, Note

    periode_ids = year_periode_ids(school, year_label)

    bulletins = (
        Bulletin.objects.for_school(school)
        .filter(periode_id__in=periode_ids)
        .select_related('student', 'classe', 'classe__niveau')
    )
    notes = (
        Note.objects.for_school(school)
        .filter(periode_id__in=periode_ids)
        .select_related('student')
    )

    students_in_year: dict[int, dict] = {}
    classes_in_year: dict[int, dict] = {}   # classe_id → Classe
    student_class: dict[int, int] = {}      # student_id → classe_id (par bulletin)

    for b in bulletins:
        st = b.student
        students_in_year[st.pk] = st
        if b.classe_id:
            student_class[st.pk] = b.classe_id
            classes_in_year.setdefault(b.classe_id, b.classe)

    for n in notes:
        students_in_year.setdefault(n.student.pk, n.student)


    classes: list[dict] = []
    for classe_id, classe in classes_in_year.items():
        members = sorted(
            (st for st in students_in_year.values()
             if student_class.get(st.pk) == classe_id),
            key=lambda s: ((s.nom or ''), (s.prenom or '')),
        )
        classes.append({
            'id': classe_id,
            'nom': classe.nom or f'#{classe_id}',
            'niveau_nom': (classe.niveau.nom if classe.niveau_id else '') or '',
            'students': [
                {
                    'id': st.id,
                    'matricule': st.matricule,
                    'nom': st.nom or '',
                    'prenom': st.prenom or '',
                }
                for st in members
            ],
        })
    classes.sort(key=lambda c: (c['niveau_nom'], c['nom']))

    orphans = [st for st in students_in_year.values() if st.pk not in student_class]
    if orphans:
        classes.append({
            'id': None,
            'nom': 'Élèves sans bulletin (notes seulement)',
            'niveau_nom': '',
            'students': [
                {
                    'id': st.id,
                    'matricule': st.matricule,
                    'nom': st.nom or '',
                    'prenom': st.prenom or '',
                }
                for st in sorted(orphans, key=lambda s: (s.nom or '', s.prenom or ''))
            ],
        })
    return classes


def build_archive_snapshot(school, year_label: str) -> dict:
    """Snapshot JSON stocké sur SchoolAcademicYear.archive_snapshot."""
    from django.db.models import Sum
    from django.utils import timezone

    from finances.models import Transaction
    from students.models import Bulletin, HonorRollAward

    classes = year_classes_students(school, year_label)
    periode_ids = year_periode_ids(school, year_label)
    tx_types = ('confirmed',)

    txs = (
        Transaction.objects.for_school(school)
        .filter(
            academic_year=year_label,
            status='confirmed',
            tx_type=Transaction.TX_TYPE_PAYMENT,
        )
        .aggregate(total=Sum('amount'))
    )
    totals = {
        'bulletins': (
            Bulletin.objects.for_school(school)
            .filter(periode_id__in=periode_ids).count()
            if periode_ids else 0
        ),
        'honor_awards': (
            HonorRollAward.objects.for_school(school)
            .filter(periode_id__in=periode_ids).count()
            if periode_ids else 0
        ),
        'transactions_count': (
            Transaction.objects.for_school(school)
            .filter(
                academic_year=year_label,
                status='confirmed',
                tx_type=Transaction.TX_TYPE_PAYMENT,
            ).count()
        ),
        'transactions_total': str(txs['total'] or 0),
        'students': sum(len(c['students']) for c in classes),
    }
    return {
        'created_at': timezone.now().isoformat(),
        'classes': classes,
        'totals': totals,
    }


def archive_year(school, year) -> dict:
    """Archive une SchoolAcademicYear : marque + snapshot. Idempotent."""
    from django.utils import timezone

    from schools.academic_year import resolve_current_year

    if year.school_id != school.pk:
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied("Année d'une autre école.")
    if year.is_archived:
        return {'archived': False, 'already': True, 'label': year.label}

    year.is_archived = True
    year.archived_at = timezone.now()
    year.archive_snapshot = build_archive_snapshot(school, year.label)
    year.save(update_fields=[
        'is_archived', 'archived_at', 'archive_snapshot', 'updated_at',
    ])
    # L'archivage d'une année autre que l'année courante laisse intact l'année courante.
    if year.is_current and year.label != resolve_current_year(school):
        year.is_current = False
        year.save(update_fields=['is_current', 'updated_at'])
    return {'archived': True, 'label': year.label}


def year_summary(school, year_label: str) -> dict | None:
    """Résumé d'une année (archivée ou en cours) pour l'API."""
    from schools.models import SchoolAcademicYear

    year = SchoolAcademicYear.objects.filter(
        school=school, label=year_label,
    ).first()
    if year is None:
        return None
    snapshot = year.archive_snapshot or {}
    return {
        'id': year.id,
        'label': year.label,
        'is_archived': year.is_archived,
        'is_current': year.is_current,
        'archived_at': year.archived_at.isoformat() if year.archived_at else None,
        'snapshot_created': bool(snapshot.get('classes')),
        'totals': {
            'bulletins': snapshot.get('totals', {}).get('bulletins', 0),
            'honor_awards': snapshot.get('totals', {}).get('honor_awards', 0),
            'transactions_count': snapshot.get('totals', {}).get('transactions_count', 0),
            'transactions_total': snapshot.get('totals', {}).get('transactions_total', '0'),
            'students': snapshot.get('totals', {}).get('students', 0),
        },
        'classes': snapshot.get('classes', []),
    }


def archived_years_list(school) -> list[dict]:
    """Années archivées (rubrique archives)."""
    from schools.models import SchoolAcademicYear

    years = (
        SchoolAcademicYear.objects
        .filter(school=school, is_archived=True)
        .order_by('-label')
    )
    results = []
    for year in years:
        snapshot = year.archive_snapshot or {}
        results.append({
            'id': year.id,
            'label': year.label,
            'archived_at': year.archived_at.isoformat() if year.archived_at else None,
            'totals': {
                'bulletins': snapshot.get('totals', {}).get('bulletins', 0),
                'honor_awards': snapshot.get('totals', {}).get('honor_awards', 0),
                'transactions_count': snapshot.get('totals', {}).get('transactions_count', 0),
                'transactions_total': snapshot.get('totals', {}).get('transactions_total', '0'),
                'students': snapshot.get('totals', {}).get('students', 0),
            },
            'snapshot_created': bool(snapshot.get('classes')),
        })
    return results
