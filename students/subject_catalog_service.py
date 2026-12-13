"""
Catalogue matières → offres école → matières par classe → enseignant.
"""
from decimal import Decimal

from django.db import transaction

from .models import (
    CatalogSubject, CatalogSubjectBinding, Classe, Matiere, SchoolSubjectOffer,
)


def seed_subject_catalog():
    from .subject_catalog_data import BINDINGS, SUBJECTS

    created = updated = 0
    for code, label, label_en, system, category, ordre in SUBJECTS:
        _, was_created = CatalogSubject.objects.update_or_create(
            code=code,
            defaults={
                'label': label,
                'label_en': label_en or label,
                'system': system,
                'category': category,
                'ordre': ordre,
                'is_active': True,
            },
        )
        created += int(was_created)
        updated += int(not was_created)

    CatalogSubjectBinding.objects.all().delete()
    by_code = {s.code: s for s in CatalogSubject.objects.all()}
    rows = []
    for subject_code, level_codes, variant_codes, coef, is_core in BINDINGS:
        subject = by_code.get(subject_code)
        if not subject:
            continue
        rows.append(CatalogSubjectBinding(
            subject=subject,
            level_codes=list(level_codes or []),
            variant_codes=list(variant_codes or []),
            default_coefficient=Decimal(str(coef)),
            is_core=is_core,
            is_active=True,
        ))
    CatalogSubjectBinding.objects.bulk_create(rows)
    return {
        'subjects_created': created,
        'subjects_updated': updated,
        'bindings': len(rows),
        'total_subjects': CatalogSubject.objects.count(),
    }


def _school_systems(school):
    sys = school.education_system or ''
    if sys == 'bilingual':
        return {'fr', 'en', 'both'}
    if sys in ('fr', 'en'):
        return {sys, 'both'}
    return {'fr', 'en', 'both'}


def serialize_subject_catalog(school=None):
    systems = _school_systems(school) if school else {'fr', 'en', 'both'}
    subjects = CatalogSubject.objects.filter(is_active=True).order_by('ordre')
    result = []
    for s in subjects:
        if s.system not in systems:
            continue
        result.append({
            'id': s.id,
            'code': s.code,
            'label': s.label,
            'label_en': s.label_en or s.label,
            'system': s.system,
            'category': s.category,
            'ordre': s.ordre,
        })
    return result


def list_subject_offers(school):
    qs = (
        SchoolSubjectOffer.objects.for_school(school)
        .filter(is_active=True)
        .select_related('catalog_subject')
        .order_by('catalog_subject__ordre')
    )
    return [
        {
            'id': o.id,
            'catalog_subject_id': o.catalog_subject_id,
            'code': o.catalog_subject.code,
            'label': o.catalog_subject.label,
            'label_en': o.catalog_subject.label_en or o.catalog_subject.label,
            'category': o.catalog_subject.category,
            'system': o.catalog_subject.system,
            'is_active': o.is_active,
        }
        for o in qs
    ]


@transaction.atomic
def sync_subject_offers(school, subject_ids):
    """Remplace les matières cochées par la liste d'IDs catalogue."""
    ids = [int(x) for x in subject_ids]
    valid = set(
        CatalogSubject.objects.filter(pk__in=ids, is_active=True).values_list('id', flat=True)
    )
    systems = _school_systems(school)
    allowed = set(
        CatalogSubject.objects.filter(pk__in=valid, system__in=systems).values_list('id', flat=True)
    )

    existing = {
        o.catalog_subject_id: o
        for o in SchoolSubjectOffer.objects.for_school(school)
    }
    keep = set()
    for sid in allowed:
        offer = existing.get(sid)
        if offer is None:
            SchoolSubjectOffer.objects.create(
                school=school, catalog_subject_id=sid, is_active=True,
            )
        else:
            if not offer.is_active:
                offer.is_active = True
                offer.save(update_fields=['is_active', 'updated_at'])
        keep.add(sid)

    for sid, offer in existing.items():
        if sid not in keep and offer.is_active:
            offer.is_active = False
            offer.save(update_fields=['is_active', 'updated_at'])

    return list_subject_offers(school)


def bindings_for_classe(classe: Classe):
    if not classe.catalog_level_id:
        return []
    level_code = classe.catalog_level.code
    variant_code = classe.catalog_variant.code if classe.catalog_variant_id else None
    matches = []
    for binding in CatalogSubjectBinding.objects.filter(is_active=True).select_related('subject'):
        if not binding.subject.is_active:
            continue
        if level_code not in (binding.level_codes or []):
            continue
        variants = binding.variant_codes or []
        if variants and (not variant_code or variant_code not in variants):
            continue
        matches.append(binding)
    return matches


def suggested_subjects_for_classe(school, classe: Classe):
    offered_ids = set(
        SchoolSubjectOffer.objects.for_school(school)
        .filter(is_active=True)
        .values_list('catalog_subject_id', flat=True)
    )
    # Classe créée par l'école (sans lien catalogue) : les suggestions sont
    # les matières DÉJÀ cochées dans les offres du catalogue de l'école —
    # attribution rapide en un clic, sans binding de niveau.
    if not classe.catalog_level_id:
        assigned = set(
            Matiere.objects.for_school(school)
            .filter(classe=classe, is_active=True)
            .values_list('catalog_subject_id', flat=True)
        )
        offers = (
            SchoolSubjectOffer.objects.for_school(school)
            .filter(is_active=True, catalog_subject__isnull=False)
            .select_related('catalog_subject')
        )
        suggestions = []
        for offer in offers:
            subject = offer.catalog_subject
            if not subject.is_active:
                continue
            suggestions.append({
                'catalog_subject_id': subject.id,
                'code': subject.code,
                'label': subject.label,
                'label_en': subject.label_en or subject.label,
                'category': subject.category,
                'default_coefficient': '1.00',
                'is_core': False,
                'already_assigned': subject.id in assigned,
            })
        return suggestions
    suggestions = []
    seen = set()
    for binding in bindings_for_classe(classe):
        sid = binding.subject_id
        if sid in seen:
            continue
        if offered_ids and sid not in offered_ids:
            continue
        seen.add(sid)
        suggestions.append({
            'catalog_subject_id': sid,
            'code': binding.subject.code,
            'label': binding.subject.label,
            'label_en': binding.subject.label_en or binding.subject.label,
            'category': binding.subject.category,
            'default_coefficient': str(binding.default_coefficient),
            'is_core': binding.is_core,
            'already_assigned': Matiere.objects.for_school(school).filter(
                classe=classe, catalog_subject_id=sid, is_active=True,
            ).exists(),
        })
    return suggestions


@transaction.atomic
def sync_classe_subjects(school, classe: Classe, subject_ids=None, apply_suggested=False):
    """
    Crée/active les Matiere pour la classe.
    - apply_suggested=True : toutes les suggestions (offres ∩ bindings)
    - subject_ids : liste explicite d'IDs catalogue à activer
    Les matières existantes non listées restent (désactivation optionnelle via remove).

    Classe créée par l'école (catalog_level NULL) : les matières du catalogue
    cochées dans les offres de l'école restent attribuables (coef 1.00, sans
    binding de niveau) — l'école garde le plein pouvoir sur SES classes.
    """
    offered_ids = set(
        SchoolSubjectOffer.objects.for_school(school)
        .filter(is_active=True)
        .values_list('catalog_subject_id', flat=True)
    )

    if not classe.catalog_level_id:
        target_ids = (
            sorted(offered_ids)
            if apply_suggested
            else sorted({int(x) for x in (subject_ids or [])})
        )
        for sid in target_ids:
            if offered_ids and sid not in offered_ids:
                raise ValueError(
                    f"Matière catalogue {sid} non cochée dans les offres de "
                    "l'école (Paramètres → Structure des classes)."
                )
        created = []
        for sid in target_ids:
            subject = CatalogSubject.objects.filter(pk=sid, is_active=True).first()
            if not subject:
                continue
            matiere, was_created = Matiere.objects.get_or_create(
                school=school,
                classe=classe,
                nom=subject.label,
                defaults={
                    'code': subject.code,
                    'coefficient': Decimal('1.00'),
                    'catalog_subject': subject,
                    'is_active': True,
                },
            )
            if not was_created:
                matiere.catalog_subject = subject
                matiere.code = subject.code
                matiere.is_active = True
                matiere.save(
                    update_fields=['catalog_subject', 'code', 'is_active', 'updated_at'],
                )
            created.append(matiere.id)
        return created

    binding_by_subject = {}
    for binding in bindings_for_classe(classe):
        binding_by_subject.setdefault(binding.subject_id, binding)

    if apply_suggested:
        target_ids = [
            sid for sid in binding_by_subject
            if not offered_ids or sid in offered_ids
        ]
    else:
        target_ids = [int(x) for x in (subject_ids or [])]
        for sid in target_ids:
            if sid not in binding_by_subject and offered_ids and sid not in offered_ids:
                raise ValueError(f"Matière catalogue {sid} non disponible pour cette classe / école.")
            if sid not in binding_by_subject:
                # autoriser matière offerte même hors binding strict (flexibilité école)
                if sid not in offered_ids and offered_ids:
                    raise ValueError(f"Matière {sid} non cochée dans les offres de l'école.")

    created = []
    for sid in target_ids:
        subject = CatalogSubject.objects.filter(pk=sid, is_active=True).first()
        if not subject:
            continue
        binding = binding_by_subject.get(sid)
        coef = binding.default_coefficient if binding else Decimal('1.00')
        matiere, was_created = Matiere.objects.get_or_create(
            school=school,
            classe=classe,
            nom=subject.label,
            defaults={
                'code': subject.code,
                'coefficient': coef,
                'catalog_subject': subject,
                'is_active': True,
            },
        )
        if not was_created:
            matiere.catalog_subject = subject
            matiere.code = subject.code
            matiere.is_active = True
            matiere.save(update_fields=['catalog_subject', 'code', 'is_active', 'updated_at'])
        created.append(matiere.id)

    return created


def serialize_matiere(m):
    teachers = list(m.enseignants.all())
    return {
        'id': m.id,
        'nom': m.nom,
        'code': m.code,
        'coefficient': str(m.coefficient),
        'classe': m.classe_id,
        'classe_nom': m.classe.nom if m.classe_id else '',
        'catalog_subject': m.catalog_subject_id,
        'catalog_subject_code': m.catalog_subject.code if m.catalog_subject_id else '',
        'label_en': m.catalog_subject.label_en if m.catalog_subject_id else '',
        'enseignant': m.enseignant_id,
        'enseignant_nom': (
            m.enseignant.get_full_name() or m.enseignant.username
            if m.enseignant_id else None
        ),
        'enseignants': [u.id for u in teachers],
        'enseignants_detail': [
            {'id': u.id, 'nom': u.get_full_name() or u.username, 'username': u.username}
            for u in teachers
        ],
        'is_active': m.is_active,
    }
