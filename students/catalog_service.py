"""
Synchronisation catalogue → offres école → classes concrètes.
"""
from django.db import transaction

from .catalog_data import (
    GROUPS_ABC,
    GROUP_NAMING_MIXED,
    build_display_name,
    groups_for_naming,
    is_valid_group_for_naming,
)
from .models import (
    CatalogLevel, CatalogVariant, Classe, Niveau, SchoolClassOffer, Serie,
)


def school_group_naming(school) -> str:
    """Style de nommage des groupes parallèles choisi par l'école."""
    return (getattr(school, 'class_group_naming', '') or GROUP_NAMING_MIXED)


def groups_for_level(level: CatalogLevel, form4_mode: str = '', naming: str = '') -> list[str]:
    if level.group_mode == 'm1_m5':
        return groups_for_naming(naming or GROUP_NAMING_MIXED)
    if level.group_mode == 'abc':
        return GROUPS_ABC
    if level.group_mode == 'form4':
        if form4_mode == 'groups':
            return GROUPS_ABC
        return []
    return []


def level_needs_variant(level: CatalogLevel, form4_mode: str = '') -> bool:
    if level.code == 'form4':
        return form4_mode == 'stream'
    return level.variant_mode == 'required'


def offer_display_name(level, variant=None, group=''):
    return build_display_name(
        level.label,
        level.code,
        variant.code if variant else '',
        variant.label if variant else '',
        group or '',
    )


def seed_catalog():
    """Idempotent : crée / met à jour le catalogue plateforme."""
    from .catalog_data import LEVELS

    created = updated = 0
    for code, system, cycle, track, label, label_en, ordre, group_mode, variant_mode, variants in LEVELS:
        level, was_created = CatalogLevel.objects.update_or_create(
            code=code,
            defaults={
                'system': system,
                'cycle': cycle,
                'track': track,
                'label': label,
                'label_en': label_en or label,
                'ordre': ordre,
                'group_mode': group_mode,
                'variant_mode': variant_mode,
                'is_active': True,
            },
        )
        created += int(was_created)
        updated += int(not was_created)
        seen = set()
        for i, (vcode, vlabel, bloc) in enumerate(variants):
            seen.add(vcode)
            CatalogVariant.objects.update_or_create(
                level=level,
                code=vcode,
                defaults={'label': vlabel, 'bloc': bloc, 'ordre': (i + 1) * 10, 'is_active': True},
            )
        CatalogVariant.objects.filter(level=level).exclude(code__in=seen).update(is_active=False)
    return {'levels_created': created, 'levels_updated': updated, 'total': CatalogLevel.objects.count()}


def _ensure_niveau(school, level: CatalogLevel) -> Niveau:
    niveau, _ = Niveau.objects.get_or_create(
        school=school,
        nom=level.label,
        defaults={'ordre': level.ordre, 'catalog_level': level},
    )
    if niveau.catalog_level_id != level.id or niveau.ordre != level.ordre:
        niveau.catalog_level = level
        niveau.ordre = level.ordre
        niveau.save(update_fields=['catalog_level', 'ordre', 'updated_at'])
    return niveau


def _ensure_serie(school, niveau: Niveau, variant: CatalogVariant | None) -> Serie | None:
    if not variant:
        return None
    serie, _ = Serie.objects.get_or_create(
        school=school,
        niveau=niveau,
        nom=variant.code,
        defaults={'description': variant.label, 'catalog_variant': variant},
    )
    if serie.catalog_variant_id != variant.id:
        serie.catalog_variant = variant
        serie.description = variant.label
        serie.save(update_fields=['catalog_variant', 'description', 'updated_at'])
    return serie


def _sync_classe_for_offer(offer: SchoolClassOffer) -> Classe:
    school = offer.school
    level = offer.catalog_level
    variant = offer.catalog_variant
    group = offer.group_code or ''
    nom = offer_display_name(level, variant, group)
    niveau = _ensure_niveau(school, level)
    serie = _ensure_serie(school, niveau, variant)
    year = offer.annee_scolaire

    if offer.classe_id:
        classe = offer.classe
        classe.nom = nom
        classe.niveau = niveau
        classe.serie = serie
        classe.section = group
        classe.group_code = group
        classe.catalog_level = level
        classe.catalog_variant = variant
        classe.annee_scolaire = year
        classe.is_active = offer.is_active
        classe.save()
        return classe

    existing = Classe.objects.for_school(school).filter(nom=nom).first()
    if existing:
        existing.niveau = niveau
        existing.serie = serie
        existing.section = group
        existing.group_code = group
        existing.catalog_level = level
        existing.catalog_variant = variant
        existing.annee_scolaire = year
        existing.is_active = offer.is_active
        existing.save()
        offer.classe = existing
        offer.save(update_fields=['classe', 'updated_at'])
        return existing

    classe = Classe.objects.create(
        school=school,
        nom=nom,
        niveau=niveau,
        serie=serie,
        section=group,
        group_code=group,
        catalog_level=level,
        catalog_variant=variant,
        annee_scolaire=year,
        is_active=offer.is_active,
    )
    offer.classe = classe
    offer.save(update_fields=['classe', 'updated_at'])
    return classe


def catalog_systems_for_school(school) -> list[str]:
    sys = school.education_system or ''
    if sys == 'bilingual':
        return ['fr', 'en']
    if sys in ('fr', 'en'):
        return [sys]
    return ['fr', 'en']


def serialize_catalog(school=None):
    systems = catalog_systems_for_school(school) if school else ['fr', 'en']
    form4_mode = getattr(school, 'form4_mode', '') if school else ''
    naming = school_group_naming(school) if school else GROUP_NAMING_MIXED
    levels = CatalogLevel.objects.filter(is_active=True, system__in=systems).prefetch_related('variants')
    result = []
    for level in levels:
        variants = [
            {'id': v.id, 'code': v.code, 'label': v.label, 'bloc': v.bloc, 'ordre': v.ordre}
            for v in level.variants.all() if v.is_active
        ]
        if level.code == 'form4':
            if form4_mode == 'groups':
                variants = []
            elif form4_mode != 'stream':
                variants = []
        groups = groups_for_level(level, form4_mode, naming)
        result.append({
            'id': level.id,
            'code': level.code,
            'system': level.system,
            'cycle': level.cycle,
            'track': level.track,
            'label': level.label,
            'label_en': level.label_en or level.label,
            'ordre': level.ordre,
            'group_mode': level.group_mode,
            'variant_mode': level.variant_mode,
            'requires_variant': level_needs_variant(level, form4_mode),
            'groups': groups,
            'custom_groups_allowed': level.group_mode == 'm1_m5',
            'variants': variants,
        })
    return result


def list_offers(school, annee_scolaire=None):
    year = annee_scolaire or school.current_year
    qs = (
        SchoolClassOffer.objects.for_school(school)
        .filter(annee_scolaire=year)
        .select_related('catalog_level', 'catalog_variant', 'classe')
        .order_by('catalog_level__ordre', 'catalog_variant__ordre', 'group_code')
    )
    return [
        {
            'id': o.id,
            'annee_scolaire': o.annee_scolaire,
            'catalog_level_id': o.catalog_level_id,
            'catalog_variant_id': o.catalog_variant_id,
            'group_code': o.group_code or '',
            'is_active': o.is_active,
            'classe_id': o.classe_id,
            'display_name': offer_display_name(o.catalog_level, o.catalog_variant, o.group_code),
            'student_count': o.classe.effectif_actuel if o.classe_id else 0,
            'level_code': o.catalog_level.code,
            'system': o.catalog_level.system,
            'track': o.catalog_level.track,
            'cycle': o.catalog_level.cycle,
        }
        for o in qs
    ]


def _normalize_offer_item(item, school):
    level_id = item.get('catalog_level_id') or item.get('level_id')
    if not level_id:
        raise ValueError("catalog_level_id requis.")
    try:
        level = CatalogLevel.objects.get(pk=level_id, is_active=True)
    except CatalogLevel.DoesNotExist as exc:
        raise ValueError(f"Niveau catalogue {level_id} introuvable.") from exc

    systems = catalog_systems_for_school(school)
    if level.system not in systems:
        raise ValueError(f"Le niveau {level.label} n'est pas disponible pour le système de l'école.")

    variant_id = item.get('catalog_variant_id') or item.get('variant_id')
    variant = None
    if variant_id:
        try:
            variant = CatalogVariant.objects.get(pk=variant_id, level=level, is_active=True)
        except CatalogVariant.DoesNotExist as exc:
            raise ValueError(f"Variante {variant_id} invalide pour {level.label}.") from exc

    group = (item.get('group_code') or item.get('group') or '').strip().upper()
    form4_mode = school.form4_mode or ''

    if level.code == 'form4':
        if not form4_mode:
            raise ValueError("Configurez d'abord le mode Form 4 (groupes ou Arts/Science).")
        if form4_mode == 'groups':
            if variant:
                raise ValueError("En mode groupes, Form 4 n'accepte pas Arts/Science.")
            if group not in GROUPS_ABC:
                raise ValueError("Form 4 groupes : choisissez A, B ou C.")
        else:
            if group:
                raise ValueError("En mode Arts/Science, Form 4 n'accepte pas les groupes A/B/C.")
            if not variant or variant.code not in ('ARTS', 'SCIENCE'):
                raise ValueError("Form 4 stream : choisissez Arts ou Science.")
    else:
        naming = school_group_naming(school)
        allowed_groups = groups_for_level(level, form4_mode, naming)
        if allowed_groups:
            if not group:
                raise ValueError(f"{level.label} nécessite un groupe ({', '.join(allowed_groups)}…).")
            if level.group_mode == 'm1_m5':
                # Style de nommage choisi par l'école (lettres / chiffres / mixte).
                style_hint = {
                    'letters': "une lettre de A à Z (ex. 6ème A)",
                    'numbers': "un nombre entier ≥ 1, sans limite (ex. 6ème 3)",
                    'mixed': "M + un nombre entier ≥ 1, sans limite (ex. 6ème M7)",
                }.get(naming, "M1, M2, M3…")
                # Un groupe déjà utilisé par l'école reste accepté après un
                # changement de style, pour ne pas casser les classes existantes.
                is_legacy_group = SchoolClassOffer.objects.for_school(school).filter(
                    catalog_level=level, group_code=group,
                ).exists()
                if not is_valid_group_for_naming(group, naming) and not is_legacy_group:
                    raise ValueError(
                        f"Groupe '{group}' invalide pour {level.label}. "
                        f"Cette école utilise un nommage : {style_hint}."
                    )
            elif group not in allowed_groups:
                raise ValueError(f"Groupe '{group}' invalide pour {level.label}.")
        elif group:
            raise ValueError(f"{level.label} n'accepte pas de groupe parallèle.")

        if level_needs_variant(level, form4_mode):
            if not variant:
                raise ValueError(f"{level.label} nécessite une variante / série.")
        elif variant:
            raise ValueError(f"{level.label} n'accepte pas de variante.")

    return level, variant, group


@transaction.atomic
def sync_offers(school, items, annee_scolaire=None):
    """
    Remplace les offres actives de l'année par la liste fournie.
    items: [{catalog_level_id, catalog_variant_id?, group_code?}, ...]
    Retourne (offers_payload, warnings)
    """
    year = annee_scolaire or school.current_year
    normalized = []
    keys = set()
    for item in items:
        level, variant, group = _normalize_offer_item(item, school)
        key = (level.id, variant.id if variant else None, group)
        if key in keys:
            continue
        keys.add(key)
        normalized.append((level, variant, group))

    warnings = []
    existing = {
        (o.catalog_level_id, o.catalog_variant_id, o.group_code or ''): o
        for o in SchoolClassOffer.objects.for_school(school).filter(annee_scolaire=year)
    }
    keep_ids = set()

    for level, variant, group in normalized:
        key = (level.id, variant.id if variant else None, group)
        offer = existing.get(key)
        if offer is None:
            offer = SchoolClassOffer.objects.create(
                school=school,
                annee_scolaire=year,
                catalog_level=level,
                catalog_variant=variant,
                group_code=group,
                is_active=True,
            )
        else:
            offer.is_active = True
            offer.save(update_fields=['is_active', 'updated_at'])
        _sync_classe_for_offer(offer)
        keep_ids.add(offer.id)

    for offer in SchoolClassOffer.objects.for_school(school).filter(annee_scolaire=year).exclude(id__in=keep_ids):
        count = offer.classe.effectif_actuel if offer.classe_id else 0
        if count:
            warnings.append({
                'offer_id': offer.id,
                'display_name': offer_display_name(offer.catalog_level, offer.catalog_variant, offer.group_code),
                'student_count': count,
                'message': (
                    f"{count} élève(s) encore dans cette classe. "
                    "Promouvez les admis ou réaffectez les redoublants avant la clôture."
                ),
            })
        offer.is_active = False
        offer.save(update_fields=['is_active', 'updated_at'])
        if offer.classe_id:
            offer.classe.is_active = False
            offer.classe.save(update_fields=['is_active', 'updated_at'])

    return list_offers(school, year), warnings


def validate_student_classe(school, student_system, student_track, classe, instance=None):
    """Valide l'attribution classe ↔ système / voie élève."""
    if classe is None:
        return
    if classe.school_id != school.id:
        raise ValueError("Classe introuvable dans cette école.")
    if not classe.is_active:
        raise ValueError("Cette classe n'est plus active. Choisissez une autre option.")

    if student_system and classe.catalog_level_id:
        if classe.catalog_level.system != student_system:
            raise ValueError("La classe n'appartient pas au système de l'élève.")
    if student_track and classe.catalog_level_id:
        tech_tracks = {'technical_cap', 'technical_second'}
        is_tech_class = classe.catalog_level.track in tech_tracks
        if student_track == 'general' and is_tech_class:
            raise ValueError("Un élève de la voie générale ne peut pas être en classe technique.")
        if student_track == 'technical' and not is_tech_class:
            raise ValueError("Un élève de la voie technique doit être dans une classe technique.")

    if instance and instance.pk and instance.education_system and student_system:
        if instance.education_system != student_system:
            raise ValueError("Le système éducatif de l'élève ne peut pas être modifié.")
    if instance and instance.pk and instance.track and student_track:
        if instance.track != student_track:
            raise ValueError("La voie (général / technique) de l'élève ne peut pas être modifiée.")
