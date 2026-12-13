"""
Passage d'année scolaire : promotion en masse des élèves.

Principes :
- Les niveaux (Niveau) et séries (Serie) persistent d'une année à l'autre →
  la grille de pension par niveau / série se réutilise automatiquement.
- Les classes sont réutilisées d'année en année via leur nom unique
  (school, nom) : les offres de la nouvelle année (sync_offers) re-pointent
  les objets Classe vers l'année N+1. La promotion = réaffectation des
  élèves vers la classe du niveau suivant correspondante.
- Correspondance niveau suivant : par (system, track) sur l'ordre du
  catalogue — le second cycle technique distingue _tech / _stt.
- Variante héritée si elle existe au niveau suivant (avec correspondance
  explicite pour les streams anglophones ARTS→LSA→USA / SCIENCE→LSS→USS).
- Niveaux terminaux (Tle, Tle Technique, Tle STT, Upper Sixth, 3ème CAP)
  → élèves diplômés (status='graduated').
- Les redoublants (exclus par l'école) restent dans leur classe.
- Fallback legacy : les montants par classe (FeeTypeClassAmount) sont
  recopiés de la classe source vers la classe cible.
"""
import re
from dataclasses import dataclass, field

from django.db import models
from django.db import transaction as db_transaction

from .catalog_data import build_display_name
from .models import (
    CatalogLevel, CatalogVariant, Classe, SchoolClassOffer, Student,
)

TERMINAL_LEVEL_CODES = {
    'tle', 'tle_tech', 'tle_stt', 'upper_sixth', '3eme_cap',
}

# Streams anglophones : le code variante change entre les niveaux
STREAM_VARIANT_NEXT = {
    'ARTS': {'form5': 'ARTS', 'lower_sixth': 'LSA', 'upper_sixth': 'USA'},
    'SCIENCE': {'form5': 'SCIENCE', 'lower_sixth': 'LSS', 'upper_sixth': 'USS'},
    'LSA': {'upper_sixth': 'USA'},
    'LSS': {'upper_sixth': 'USS'},
}


def next_academic_year(label: str) -> str:
    """'2025-2026' → '2026-2027' (tolérant aux formats exotiques)."""
    years = re.findall(r'\d{4}', label or '')
    if len(years) >= 1:
        start = int(years[0]) + 1
        end = int(years[1]) + 1 if len(years) >= 2 else start + 1
        if end <= start:
            end = start + 1
        return f'{start}-{end}'
    return label


def next_catalog_level(level: CatalogLevel) -> CatalogLevel | None:
    """
    Niveau suivant dans la même filière (system + track).
    Le second cycle technique sépare _tech / _stt (l'ordre seul
    mélangeraît les F et les G).
    """
    code = level.code
    if code in TERMINAL_LEVEL_CODES:
        return None

    ladder = (
        CatalogLevel.objects
        .filter(system=level.system, track=level.track, is_active=True)
        .order_by('ordre', 'code')
    )
    if code.endswith('_tech'):
        ladder = ladder.filter(code__endswith='_tech')
    elif code.endswith('_stt'):
        ladder = ladder.filter(code__endswith='_stt')

    codes = list(ladder.values_list('code', flat=True))
    try:
        idx = codes.index(code)
    except ValueError:
        return None
    if idx + 1 >= len(codes):
        return None
    return CatalogLevel.objects.get(code=codes[idx + 1])


def inherit_variant(
    source_variant: CatalogVariant | None,
    source_level: CatalogLevel,
    target_level: CatalogLevel,
) -> CatalogVariant | None:
    """Variante du niveau cible correspondant à la variante source."""
    if source_variant is None:
        return None
    next_code = STREAM_VARIANT_NEXT.get(source_variant.code, {}).get(target_level.code)
    if next_code is None:
        next_code = source_variant.code
    try:
        return CatalogVariant.objects.get(level=target_level, code=next_code, is_active=True)
    except CatalogVariant.DoesNotExist:
        return None


def resolve_student_mapping(school, source_classe, to_year: str) -> dict | None:
    """
    Résout la transition d'une classe : cible (niveau, variante, classe),
    is_graduating, missing. La classe cible peut être None quand les offres
    de l'année N+1 n'ont pas encore été cochées — l'aperçu le signale.
    """
    level = source_classe.catalog_level or (
        source_classe.niveau.catalog_level if source_classe.niveau_id else None
    )
    if level is None:
        return None

    target_level = next_catalog_level(level)
    if target_level is None:
        return {
            'graduating': True,
            'target_level': None,
            'target_variant': None,
            'target_classe': None,
            'target_nom': '',
            'missing': False,
        }

    target_variant = inherit_variant(
        source_classe.catalog_variant
        or (source_classe.serie.catalog_variant if source_classe.serie_id else None),
        level,
        target_level,
    )
    group = source_classe.group_code or source_classe.section or ''
    nom = build_display_name(
        target_level.label, target_level.code,
        target_variant.code if target_variant else None,
        target_variant.label if target_variant else None,
        group,
    )

    offer = (
        SchoolClassOffer.objects.for_school(school)
        .filter(
            annee_scolaire=to_year,
            catalog_level=target_level,
            catalog_variant=target_variant,
            group_code=group,
            is_active=True,
        )
        .select_related('classe')
        .first()
    )
    target_classe = offer.classe if offer and offer.classe_id else None
    if target_classe is None:
        # Les classes sont réutilisées d'année en année par leur nom :
        # l'objet existe déjà, offre cochée ou pas (sauf si offre explicitement désactivée).
        target_classe = (
            Classe.objects.for_school(school)
            .filter(nom=nom, is_active=True)
            .exclude(offer__is_active=False)
            .first()
        )

    candidates = list(
        Classe.objects.for_school(school)
        .filter(
            models.Q(catalog_level=target_level) | models.Q(niveau__catalog_level=target_level),
            is_active=True,
        )
        .exclude(offer__is_active=False)
        .distinct()
        .values('id', 'nom')
        .order_by('nom')
    )

    exact_target_found = target_classe is not None
    is_orientation_pivot = not exact_target_found and len(candidates) > 0

    return {
        'graduating': False,
        'target_level': target_level,
        'target_variant': target_variant,
        'target_classe': target_classe,
        'target_nom': nom if exact_target_found else target_level.label,
        'candidate_classes': candidates,
        'is_orientation_pivot': is_orientation_pivot,
        'missing': target_classe is None and len(candidates) == 0,
    }


@dataclass
class PromotionPlan:
    school_id: int
    from_year: str
    to_year: str
    rows: list = field(default_factory=list)      # un objet par classe source
    missing_targets: list = field(default_factory=list)
    graduate_count: int = 0
    promote_count: int = 0
    hold_count: int = 0                           # redoublants automatiques (< seuil)
    ready: bool = True


def _annual_averages(school, from_year: str) -> dict:
    """
    Moyennes annuelles (Bulletin type 'annuel') de l'année `from_year`,
    par élève. Un élève sans bulletin annuel n'apparaît pas : il n'est pas
    bloqué (on ne pénalise pas une absence de note).
    """
    from decimal import Decimal

    from .models import Bulletin

    averages: dict[int, Decimal] = {}
    rows = (
        Bulletin.objects.for_school(school)
        .filter(periode__type_periode='annuel', periode__annee_scolaire=from_year)
        .order_by('pk')
        .values_list('student_id', 'moyenne_generale')
    )
    for student_id, moyenne in rows:
        if moyenne is not None:
            averages[student_id] = Decimal(str(moyenne))
    return averages


def _promotion_threshold(school):
    """Seuil de promotion (défaut 10/20, réutilise seuil_admission)."""
    from decimal import Decimal

    seuil = getattr(school, 'seuil_admission', None)
    if seuil is None:
        return Decimal('10')
    return Decimal(str(seuil))


def build_promotion_plan(school, from_year: str = None) -> PromotionPlan:
    """
    Aperçu : que se passe-t-il si l'école passe l'année ?
    Une ligne par classe source de l'année courante (élèves actifs).

    Promotion automatique : seuls les élèves dont la moyenne annuelle est
    ≥ au seuil (défaut 10/20) sont promus — les autres restent en classe
    (redoublants automatiques). Sans bulletin annuel → promu (pas de blocage).
    """
    from schools.academic_year import resolve_current_year

    from_year = from_year or resolve_current_year(school)
    to_year = next_academic_year(from_year)
    plan = PromotionPlan(school_id=school.pk, from_year=from_year, to_year=to_year)
    averages = _annual_averages(school, from_year)
    seuil = _promotion_threshold(school)

    def split_promotion(student_ids, graduating):
        """(promus, redoublants automatiques) — les terminaux ne sont pas concernés."""
        if graduating:
            return list(student_ids), []
        promote, hold = [], []
        for pk in student_ids:
            moyenne = averages.get(pk)
            if moyenne is not None and moyenne < seuil:
                hold.append(pk)
            else:
                promote.append(pk)
        return promote, hold

    sources = (
        Classe.objects.for_school(school)
        .filter(annee_scolaire=from_year, is_active=True)
        .select_related(
            'niveau', 'niveau__catalog_level', 'catalog_level',
            'catalog_variant', 'serie', 'serie__catalog_variant',
        )
    )
    students = (
        Student.objects.for_school(school)
        .filter(is_active=True, status='active')
        .only('id', 'classe_id', 'school_id', 'nom', 'prenom', 'matricule')
    )
    by_classe: dict[int, list[int]] = {}
    students_detail_by_classe: dict[int, list[dict]] = {}
    for s in students:
        if s.classe_id:
            by_classe.setdefault(s.classe_id, []).append(s.id)
            moy = averages.get(s.id)
            is_hold = moy is not None and moy < seuil
            students_detail_by_classe.setdefault(s.classe_id, []).append({
                'id': s.id,
                'nom': s.nom,
                'prenom': s.prenom,
                'nom_complet': f"{s.prenom} {s.nom}".strip() if s.prenom else s.nom,
                'matricule': s.matricule,
                'moyenne': float(moy) if moy is not None else None,
                'is_hold': is_hold,
            })

    for source in sources:
        student_ids = by_classe.get(source.pk, [])
        mapping = resolve_student_mapping(school, source, to_year)
        if mapping is None:
            # Classe legacy sans niveau catalogue : pas de mapping automatique.
            row = {
                'source_classe_id': source.pk,
                'source_nom': source.nom,
                'student_count': len(student_ids),
                'student_ids': student_ids,
                'students_detail': students_detail_by_classe.get(source.pk, []),
                'graduating': False,
                'target_classe_id': None,
                'target_nom': '',
                'target_level': '',
                'target_level_code': '',
                'promote_ids': [],
                'hold_ids': [],
                'graduate_ids': [],
                'candidate_classes': [],
                'is_orientation_pivot': False,
                'unmapped': True,
                'missing': False,
            }
            # Une classe vide ne bloque pas la rentrée
            if student_ids:
                plan.missing_targets.append(f"{source.nom} (niveau hors catalogue)")
                plan.ready = False
            plan.rows.append(row)
            continue

        graduating = mapping['graduating']
        promote_ids, hold_ids = split_promotion(student_ids, graduating)
        row = {
            'source_classe_id': source.pk,
            'source_nom': source.nom,
            'student_count': len(student_ids),
            'student_ids': student_ids,
            'students_detail': students_detail_by_classe.get(source.pk, []),
            'graduating': graduating,
            'target_classe_id': (
                mapping['target_classe'].pk if mapping['target_classe'] else None
            ),
            'target_nom': (
                mapping['target_classe'].nom if mapping['target_classe']
                else mapping['target_nom']
            ),
            'target_level': (
                (mapping['target_level'] or source.niveau).label
                if mapping['target_level'] is not None else ''
            ),
            'target_level_code': (
                mapping['target_level'].code
                if mapping['target_level'] is not None else ''
            ),
            'promote_ids': promote_ids,
            'hold_ids': hold_ids,
            'graduate_ids': list(student_ids) if graduating else [],
            'candidate_classes': mapping.get('candidate_classes', []),
            'is_orientation_pivot': bool(mapping.get('is_orientation_pivot')),
            'unmapped': False,
            'missing': bool(mapping['missing']) and not graduating,
        }
        plan.rows.append(row)
        # Une classe sans élève ne bloque pas la rentrée
        if row['missing'] and student_ids:
            plan.missing_targets.append(row['target_nom'] or source.nom)
            plan.ready = False
        if graduating:
            plan.graduate_count += len(row['graduate_ids'])
        else:
            plan.promote_count += len(row['promote_ids'])
            plan.hold_count += len(row['hold_ids'])

    return plan


def _copy_class_amounts(school, source_classe_id, target_classe_id) -> int:
    """Recopie les montants par classe (fallback legacy) source → cible."""
    from finances.models import FeeTypeClassAmount

    if not target_classe_id or target_classe_id == source_classe_id:
        return 0
    copied = 0
    for row in FeeTypeClassAmount.objects.for_school(school).filter(
            classe_id=source_classe_id):
        existing = FeeTypeClassAmount.objects.for_school(school).filter(
            fee_type=row.fee_type, classe_id=target_classe_id,
        ).first()
        if existing is None:
            FeeTypeClassAmount.objects.create(
                school=school, fee_type=row.fee_type,
                classe_id=target_classe_id, amount=row.amount,
            )
            copied += 1
        else:
            existing.amount = row.amount
            existing.save(update_fields=['amount', 'updated_at'])
    return copied


@db_transaction.atomic
def apply_promotion(
    school,
    from_year: str = None,
    exclude_student_ids=None,
    class_mappings=None,
    student_mappings=None,
) -> dict:
    """
    Applique la promotion :
    - élèves promus réaffectés (bulk) à la classe cible de l'année N+1 ;
      (avec prise en compte des choix d'orientation individuels student_mappings)
    - moyenne annuelle < seuil → redoublant automatique : reste en classe ;
    - redoublants exclus manuellement : restent dans leur classe ;
    - terminaux : status='graduated' + désactivation ;
    - montants par classe recopiés (legacy streams).
    Retour : {from_year, to_year, promoted, graduated, skipped_repeaters,
    auto_repeaters, copied_class_amounts}
    """
    from schools.academic_year import resolve_current_year

    from dashboard.cache_keys import bump_school_dashboards

    plan = build_promotion_plan(school, from_year)
    exclude_ids = {int(pk) for pk in (exclude_student_ids or [])}

    def _parse_mapping(raw_map):
        parsed = {}
        for k, v in (raw_map or {}).items():
            if v in (None, ''):
                continue
            if str(v).strip().upper() == 'PENDING':
                parsed[int(k)] = 'PENDING'
            else:
                parsed[int(k)] = int(v)
        return parsed

    class_mappings = _parse_mapping(class_mappings)
    student_mappings = _parse_mapping(student_mappings)

    unresolved_missing = []
    for row in plan.rows:
        source_id = row['source_classe_id']
        if source_id in class_mappings:
            mapped_val = class_mappings[source_id]
            if mapped_val == 'PENDING':
                row['target_classe_id'] = None
                row['missing'] = False
            else:
                target_classe = Classe.objects.for_school(school).filter(pk=mapped_val).first()
                if target_classe:
                    row['target_classe_id'] = target_classe.pk
                    row['target_nom'] = target_classe.nom
                    row['missing'] = False

        moving_ids = [pk for pk in (row.get('promote_ids') or []) if pk not in exclude_ids]
        if row['missing'] and moving_ids:
            unresolved_missing.append(row['target_nom'] or row['source_nom'])

    if unresolved_missing:
        raise ValueError(
            "Classes cibles manquantes pour l'année "
            f"{plan.to_year} : {', '.join(unresolved_missing)}. "
            "Sélectionnez une classe cible ou cochez les offres de classe pour l'année suivante."
        )

    to_year = plan.to_year
    promoted = 0
    pending_orientation_count = 0
    graduated = 0
    skipped = 0
    auto_repeaters = 0
    copied_amounts = 0
    move_pairs = []  # (source_id, target_id)

    for row in plan.rows:
        source_id = row['source_classe_id']
        if row['unmapped']:
            continue
        if row['graduating']:
            grad_ids = [pk for pk in row['graduate_ids'] if pk not in exclude_ids]
            skipped += len(row['graduate_ids']) - len(grad_ids)
            if grad_ids:
                graduated += (
                    Student.objects.for_school(school)
                    .filter(pk__in=grad_ids, status='active', is_active=True)
                    .update(status='graduated', is_active=False)
                )
            continue

        # Redoublants automatiques (moyenne < seuil) : déjà hors promote_ids.
        auto_repeaters += len(row.get('hold_ids') or [])
        target_id = row['target_classe_id']
        moving_ids = [pk for pk in row['promote_ids'] if pk not in exclude_ids]
        skipped += len(row['promote_ids']) - len(moving_ids)

        if moving_ids:
            # Ventiler les élèves promus :
            # - student_mappings individuel (classe cible ou 'PENDING')
            # - sinon target_id de cohorte (ou 'PENDING' si palier d'orientation sans cible par défaut)
            targets_map: dict[int, list[int]] = {}
            pending_ids: list[int] = []
            for pk in moving_ids:
                if pk in student_mappings:
                    choice = student_mappings[pk]
                elif target_id:
                    choice = target_id
                elif row.get('is_orientation_pivot'):
                    choice = 'PENDING'
                else:
                    choice = None

                if choice == 'PENDING':
                    pending_ids.append(pk)
                elif isinstance(choice, int):
                    targets_map.setdefault(choice, []).append(pk)

            for eff_target_id, pks in targets_map.items():
                promoted += (
                    Student.objects.for_school(school)
                    .filter(pk__in=pks, is_active=True, status='active')
                    .update(classe_id=eff_target_id, annee_scolaire=to_year)
                )
                move_pairs.append((source_id, eff_target_id))

            if pending_ids:
                pending_meta = {
                    'target_level_code': row.get('target_level_code') or '',
                    'target_level_label': row.get('target_level') or row.get('target_nom') or '',
                    'from_classe_nom': row.get('source_nom') or '',
                    'from_year': plan.from_year,
                    'to_year': to_year,
                }
                pending_students = list(
                    Student.objects.for_school(school)
                    .filter(pk__in=pending_ids, is_active=True, status='active')
                )
                for st in pending_students:
                    custom = dict(st.champs_custom) if isinstance(st.champs_custom, dict) else {}
                    custom['pending_orientation'] = pending_meta
                    st.classe_id = None
                    st.annee_scolaire = to_year
                    st.champs_custom = custom
                if pending_students:
                    Student.objects.bulk_update(
                        pending_students, ['classe', 'annee_scolaire', 'champs_custom'],
                    )
                    pending_orientation_count += len(pending_students)

        # Les redoublants (automatiques ou exclus) restent dans leur classe, avec mise à jour d'année scolaire
        staying_ids = list(set((row.get('hold_ids') or []) + [pk for pk in row['student_ids'] if pk in exclude_ids]))
        if staying_ids:
            Student.objects.for_school(school).filter(
                pk__in=staying_ids, is_active=True, status='active'
            ).update(annee_scolaire=to_year)

    for source_id, target_id in move_pairs:
        copied_amounts += _copy_class_amounts(school, source_id, target_id)

    try:
        bump_school_dashboards(school.pk)
    except Exception:
        pass

    return {
        'from_year': plan.from_year,
        'to_year': to_year,
        'promoted': promoted,
        'pending_orientation': pending_orientation_count,
        'graduated': graduated,
        'skipped_repeaters': skipped,
        'auto_repeaters': auto_repeaters,
        'copied_class_amounts': copied_amounts,
    }
