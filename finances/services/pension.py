"""
Helpers pension / tranches / soldes dus.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction as db_transaction
from django.db.models import Sum

from finances.models import FeeType, FeeTypeClassAmount, FeeTypeNiveauAmount, Transaction

# Variantes Arts / Science (Form 4 stream, Form 5, Lower/Upper Sixth)
_STREAM_VARIANT_CODES = frozenset({
    'ARTS', 'SCIENCE', 'LSA', 'LSS', 'USA', 'USS',
})
_STREAM_BLOCS = frozenset({'stream'})


def _tr(fr: str, en: str) -> str:
    """Message API selon la langue UI (Accept-Language → LocaleMiddleware)."""
    try:
        from django.utils.translation import get_language
        code = (get_language() or '').lower()[:2]
        if code == 'en':
            return en
    except Exception:
        pass
    return fr


def payable_fee_types_qs(school, active_only=True):
    """
    Types encaissables : frais sans tranches enfants, ou tranches elles-mêmes.
    Exclut les pensions parentes qui ont des tranches actives.
    """
    qs = FeeType.objects.for_school(school).select_related('parent')
    if active_only:
        qs = qs.filter(is_active=True)
    parents_with_installments = (
        FeeType.objects.for_school(school)
        .filter(
            category=FeeType.CATEGORY_PENSION,
            parent__isnull=True,
            installments__is_active=True,
        )
        .values_list('id', flat=True)
        .distinct()
    )
    return qs.exclude(id__in=parents_with_installments).order_by(
        'parent_id', 'sort_order', 'name',
    )


def pension_fee_ids_for_school(school):
    """
    IDs des frais qui composent la « scolarité / pension » pour le statut élève :
    - tranches actives des pensions, sinon
    - pensions actives sans tranche, sinon
    - fallback historique « Scolarité »
    """
    pensions = list(
        FeeType.objects.for_school(school).filter(
            category=FeeType.CATEGORY_PENSION,
            parent__isnull=True,
            is_active=True,
        )
    )
    ids = []
    for p in pensions:
        tranche_ids = list(
            p.installments.filter(is_active=True).values_list('id', flat=True)
        )
        if tranche_ids:
            ids.extend(tranche_ids)
        else:
            ids.append(p.id)
    if ids:
        return ids
    legacy = (
        FeeType.objects.for_school(school)
        .filter(name__iexact='Scolarité', is_active=True)
        .values_list('id', flat=True)
    )
    return list(legacy)


def _classe_id_from(student=None, classe=None):
    if classe is not None:
        return getattr(classe, 'pk', classe) if not isinstance(classe, int) else classe
    if student is not None:
        return getattr(student, 'classe_id', None)
    return None


def _resolve_classe_obj(student=None, classe=None, school=None):
    """Charge la Classe avec relations utiles pour la résolution des montants."""
    from students.models import Classe

    if classe is not None and not isinstance(classe, (int, str)):
        return classe
    classe_id = _classe_id_from(student=student, classe=classe)
    if not classe_id:
        return None
    qs = Classe.objects.select_related(
        'niveau', 'catalog_variant', 'serie', 'serie__catalog_variant',
    )
    if school is not None:
        qs = qs.for_school(school)
    return qs.filter(pk=classe_id).first()


def _variant_is_stream(variant) -> bool:
    if variant is None:
        return False
    bloc = (getattr(variant, 'bloc', None) or '').strip().lower()
    if bloc in _STREAM_BLOCS:
        return True
    code = (getattr(variant, 'code', None) or '').strip().upper()
    return code in _STREAM_VARIANT_CODES


def classe_allows_class_fee_override(classe) -> bool:
    """
    True si la classe est un stream Arts/Science
    (Form 4 mode stream, Form 5, Lower Sixth, Upper Sixth).
    Les classes ABC / groupes (Form 1 A/B/C, Form 4 A/B/C, 6ème M1…) → False.
    """
    if classe is None:
        return False
    if _variant_is_stream(getattr(classe, 'catalog_variant', None)):
        return True
    serie = getattr(classe, 'serie', None)
    if serie is not None:
        if _variant_is_stream(getattr(serie, 'catalog_variant', None)):
            return True
        serie_nom = (getattr(serie, 'nom', None) or '').strip().upper()
        if serie_nom in _STREAM_VARIANT_CODES:
            return True
    # Fallback nom de classe (données legacy sans catalog_variant)
    nom = (getattr(classe, 'nom', None) or '').strip().upper()
    if nom in _STREAM_VARIANT_CODES:
        return True
    tokens = set(nom.replace('-', ' ').split())
    if tokens & _STREAM_VARIANT_CODES:
        return True
    return False


def class_amount_map(school, fee_type_id):
    """{classe_id: Decimal} pour un FeeType racine."""
    rows = FeeTypeClassAmount.objects.for_school(school).filter(fee_type_id=fee_type_id)
    return {r.classe_id: Decimal(str(r.amount)) for r in rows}


def niveau_amount_map(school, fee_type_id):
    """{niveau_id: Decimal} pour un FeeType racine."""
    rows = FeeTypeNiveauAmount.objects.for_school(school).filter(fee_type_id=fee_type_id)
    return {r.niveau_id: Decimal(str(r.amount)) for r in rows}


def resolve_root_fee_amount(fee_type, student=None, classe=None) -> Decimal:
    """
    Montant dû pour un frais racine (pension / inscription / autre).

    Ordre :
      1. Override classe si stream Arts/Science
      2. Montant niveau (FeeTypeNiveauAmount)
      3. FeeType.amount (défaut)
    """
    base = Decimal(str(fee_type.amount or 0))
    classe_obj = _resolve_classe_obj(
        student=student, classe=classe, school=getattr(fee_type, 'school', None),
    )
    if classe_obj is None:
        return base

    if classe_allows_class_fee_override(classe_obj):
        override = (
            FeeTypeClassAmount.objects.for_school(fee_type.school)
            .filter(fee_type_id=fee_type.id, classe_id=classe_obj.pk)
            .values_list('amount', flat=True)
            .first()
        )
        if override is not None:
            return Decimal(str(override))

    niveau_id = getattr(classe_obj, 'niveau_id', None)
    if niveau_id:
        niveau_amt = (
            FeeTypeNiveauAmount.objects.for_school(fee_type.school)
            .filter(fee_type_id=fee_type.id, niveau_id=niveau_id)
            .values_list('amount', flat=True)
            .first()
        )
        if niveau_amt is not None:
            return Decimal(str(niveau_amt))

    return base


def resolve_fee_amount(fee_type, student=None, classe=None) -> Decimal:
    """
    Montant dû pour un type payable.
    - Tranche : proportionnelle au total pension résolu (niveau / stream / défaut).
    - Racine : override stream → niveau → montant défaut.
    """
    if fee_type.parent_id:
        parent = fee_type.parent
        if parent is None:
            return Decimal(str(fee_type.amount or 0))
        parent_base = Decimal(str(parent.amount or 0))
        parent_due = resolve_root_fee_amount(parent, student=student, classe=classe)
        inst_base = Decimal(str(fee_type.amount or 0))
        if parent_base > 0 and parent_due != parent_base:
            scaled = (inst_base * parent_due / parent_base).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP,
            )
            return scaled
        return inst_base
    return resolve_root_fee_amount(fee_type, student=student, classe=classe)


def pension_expected_amount(school) -> Decimal | None:
    """Montant total pension « défaut » (somme des pensions actives, sans override classe)."""
    pensions = FeeType.objects.for_school(school).filter(
        category=FeeType.CATEGORY_PENSION,
        parent__isnull=True,
        is_active=True,
    )
    total = pensions.aggregate(s=Sum('amount'))['s']
    if total is not None:
        return Decimal(str(total))
    legacy = (
        FeeType.objects.for_school(school)
        .filter(name__iexact='Scolarité', is_active=True)
        .first()
    )
    return Decimal(str(legacy.amount)) if legacy else None


def pension_expected_for_student(school, student) -> Decimal | None:
    """Total pension attendu pour un élève (niveau / stream / défaut)."""
    pensions = list(
        FeeType.objects.for_school(school).filter(
            category=FeeType.CATEGORY_PENSION,
            parent__isnull=True,
            is_active=True,
        )
    )
    if not pensions:
        legacy = (
            FeeType.objects.for_school(school)
            .filter(name__iexact='Scolarité', is_active=True)
            .first()
        )
        if not legacy:
            return None
        return resolve_fee_amount(legacy, student=student)

    total = Decimal('0')
    for p in pensions:
        total += resolve_root_fee_amount(p, student=student)
    return total


def inscription_fee_for_school(school):
    """Frais d'inscription actif (racine) — premier dû à la création d'un élève."""
    return (
        FeeType.objects.for_school(school)
        .filter(
            category=FeeType.CATEGORY_INSCRIPTION,
            parent__isnull=True,
            is_active=True,
        )
        .order_by('sort_order', 'id')
        .first()
    )


def installment_due_reached(fee_type, today=None) -> bool:
    """True si l'échéance est atteinte (ou absente → toujours exigible)."""
    if not fee_type.due_month or not fee_type.due_year:
        return True
    today = today or date.today()
    return (today.year, today.month) >= (int(fee_type.due_year), int(fee_type.due_month))


def core_payable_fees(school):
    """
    Frais « cœur » pour le statut créancier :
    inscription + pension payable (tranches ou pension sans tranche).
    """
    fees = []
    insc = inscription_fee_for_school(school)
    if insc:
        fees.append(insc)
    ids = pension_fee_ids_for_school(school)
    if ids:
        by_id = {
            f.id: f
            for f in FeeType.objects.for_school(school)
            .filter(id__in=ids)
            .select_related('parent')
        }
        for fid in ids:
            if fid in by_id:
                fees.append(by_id[fid])
    return fees


def build_payments_map(school, student_ids=None):
    """{(student_id, fee_type_id): Decimal paid}"""
    qs = Transaction.objects.for_school(school).confirmed_payments()
    if student_ids is not None:
        qs = qs.filter(student_id__in=student_ids)
    rows = (
        qs.values('student_id', 'fee_type_id')
        .annotate(total=Sum('amount'))
    )
    return {
        (r['student_id'], r['fee_type_id']): Decimal(str(r['total'] or 0))
        for r in rows
    }


def student_payment_snapshot(school, student, fees=None, payments_map=None, today=None):
    """
    Snapshot paiement pour un élève.
    status: unpaid | late | up_to_date
    is_debtor: doit encore de l'argent exigible (inscription + échéances atteintes)
    """
    today = today or date.today()
    fees = fees if fees is not None else core_payable_fees(school)
    if payments_map is None:
        payments_map = build_payments_map(school, student_ids=[student.id])

    inscription_remaining = Decimal('0')
    currently_due_remaining = Decimal('0')
    total_paid = Decimal('0')
    settlements = {}
    has_inscription = False

    for fee in fees:
        due = resolve_fee_amount(fee, student=student)
        paid = payments_map.get((student.id, fee.id), Decimal('0'))
        total_paid += paid
        rem = due - paid
        if rem < 0:
            rem = Decimal('0')
        settled = rem <= 0
        settlements[fee.id] = settled

        is_inscription = (
            fee.category == FeeType.CATEGORY_INSCRIPTION and not fee.parent_id
        )
        if is_inscription:
            has_inscription = True
            inscription_remaining = rem

        due_now = is_inscription or installment_due_reached(fee, today=today)
        if due_now and rem > 0:
            currently_due_remaining += rem

    is_debtor = currently_due_remaining > 0

    # Strict: up_to_date only when nothing currently due (inscription + due pension).
    # unpaid = no payments at all while still owing; late = partial payer still owing
    # (including pension paid but inscription unpaid).
    if not is_debtor:
        status = 'up_to_date'
    elif total_paid <= 0:
        status = 'unpaid'
    else:
        status = 'late'

    return {
        'status': status,
        'is_debtor': is_debtor,
        'has_inscription': has_inscription,
        'inscription_paid': has_inscription and inscription_remaining <= 0,
        'inscription_remaining': inscription_remaining,
        'currently_due_remaining': currently_due_remaining,
        'settlements': settlements,
        'total_paid': total_paid,
    }


def matches_payment_filter(snapshot, payment_filter: str, fees=None) -> bool:
    """
    Filtres :
      debtor | clear
      unpaid | late | up_to_date
      inscription_unpaid | inscription_paid
      fee_unpaid:<id> | fee_paid:<id>
    """
    if not payment_filter:
        return True
    pf = payment_filter.strip().lower()
    if pf in ('debtor', 'creancier', 'créancier'):
        return bool(snapshot['is_debtor'])
    # « Sans dette / À jour » : rien d'exigible (strict)
    if pf in ('clear', 'non_debtor', 'a_jour', 'up_to_date', 'up_to_date_debt'):
        return not snapshot['is_debtor']
    if pf in ('unpaid', 'late'):
        return snapshot['status'] == pf
    if pf == 'inscription_unpaid':
        return Decimal(str(snapshot.get('inscription_remaining') or 0)) > 0
    if pf == 'inscription_paid':
        return bool(snapshot.get('has_inscription')) and bool(snapshot.get('inscription_paid'))
    if pf.startswith('fee_unpaid:'):
        try:
            fid = int(pf.split(':', 1)[1])
        except ValueError:
            return False
        return not snapshot.get('settlements', {}).get(fid, False)
    if pf.startswith('fee_paid:'):
        try:
            fid = int(pf.split(':', 1)[1])
        except ValueError:
            return False
        return bool(snapshot.get('settlements', {}).get(fid, False))
    return True


def filter_student_ids_by_payment(school, student_qs, payment_filter: str):
    """Retourne les IDs d'élèves du queryset qui matchent le filtre paiement."""
    if not payment_filter:
        return None
    fees = core_payable_fees(school)
    students = list(student_qs.only('id', 'classe_id', 'school_id'))
    if not students:
        return []
    payments_map = build_payments_map(school, student_ids=[s.id for s in students])
    today = date.today()
    matched = []
    for student in students:
        snap = student_payment_snapshot(
            school, student, fees=fees, payments_map=payments_map, today=today,
        )
        if matches_payment_filter(snap, payment_filter, fees=fees):
            matched.append(student.id)
    return matched


def amount_paid_for_fee(school, student, fee_type) -> Decimal:
    total = (
        Transaction.objects.for_school(school)
        .confirmed_payments()
        .filter(student=student, fee_type=fee_type)
        .aggregate(s=Sum('amount'))['s']
    )
    return Decimal(str(total or 0))


def remaining_for_fee(school, student, fee_type) -> Decimal:
    due = resolve_fee_amount(fee_type, student=student)
    paid = amount_paid_for_fee(school, student, fee_type)
    rem = due - paid
    return rem if rem > 0 else Decimal('0.00')


def student_fee_balances(school, student):
    """Liste des frais payables avec dû / payé / reste pour un élève."""
    rows = []
    for fee in payable_fee_types_qs(school, active_only=True):
        due = resolve_fee_amount(fee, student=student)
        paid = amount_paid_for_fee(school, student, fee)
        remaining = due - paid
        if remaining < 0:
            remaining = Decimal('0.00')
        rows.append({
            'fee_type_id': fee.id,
            'name': fee.display_name,
            'category': fee.category if not fee.parent_id else (
                fee.parent.category if fee.parent_id else fee.category
            ),
            'parent_id': fee.parent_id,
            'parent_name': fee.parent.name if fee.parent_id else None,
            'sort_order': fee.sort_order,
            'amount_due': str(due),
            'amount_paid': str(paid),
            'remaining': str(remaining),
            'is_settled': remaining <= 0 and paid > 0,
        })
    return rows


def sync_pension_installments(pension: FeeType, installments_data: list):
    """
    Crée / met à jour / désactive les tranches d'une pension.
    installments_data: [{id?, name, amount, sort_order?, is_active?}, ...]
    """
    if pension.category != FeeType.CATEGORY_PENSION or pension.parent_id:
        raise ValidationError(_tr(
            "Seule une pension racine peut avoir des tranches.",
            "Only a root tuition fee can have installments.",
        ))

    with db_transaction.atomic():
        keep_ids = []
        for idx, raw in enumerate(installments_data):
            name = (raw.get('name') or '').strip()
            if not name:
                raise ValidationError(_tr(
                    "Chaque tranche doit avoir un libellé.",
                    "Each installment must have a label.",
                ))
            try:
                amount = Decimal(str(raw.get('amount')))
            except Exception as exc:
                raise ValidationError(_tr(
                    f"Montant invalide pour « {name} ».",
                    f"Invalid amount for “{name}”.",
                )) from exc
            if amount <= 0:
                raise ValidationError(_tr(
                    f"Le montant de « {name} » doit être > 0.",
                    f"The amount for “{name}” must be > 0.",
                ))
            sort_order = int(raw.get('sort_order') if raw.get('sort_order') is not None else idx + 1)
            is_active = raw.get('is_active', True)
            due_month = raw.get('due_month', None)
            due_year = raw.get('due_year', None)
            if due_month in ('', None):
                due_month = None
            else:
                try:
                    due_month = int(due_month)
                except (TypeError, ValueError) as exc:
                    raise ValidationError(_tr(
                        f"Mois d'échéance invalide pour « {name} ».",
                        f"Invalid due month for “{name}”.",
                    )) from exc
                if due_month < 1 or due_month > 12:
                    raise ValidationError(_tr(
                        f"Mois d'échéance hors plage (1–12) pour « {name} ».",
                        f"Due month out of range (1–12) for “{name}”.",
                    ))
            if due_year in ('', None):
                due_year = None
            else:
                try:
                    due_year = int(due_year)
                except (TypeError, ValueError) as exc:
                    raise ValidationError(_tr(
                        f"Année d'échéance invalide pour « {name} ».",
                        f"Invalid due year for “{name}”.",
                    )) from exc
            if (due_month is None) != (due_year is None):
                raise ValidationError(_tr(
                    f"Indiquez le mois et l'année d'échéance pour « {name} », ou laissez les deux vides.",
                    f"Provide both due month and year for “{name}”, or leave both empty.",
                ))
            inst_id = raw.get('id')

            if inst_id:
                try:
                    inst = FeeType.objects.for_school(pension.school).get(
                        pk=inst_id, parent=pension,
                    )
                except FeeType.DoesNotExist as exc:
                    raise ValidationError(_tr(
                        f"Tranche #{inst_id} introuvable.",
                        f"Installment #{inst_id} not found.",
                    )) from exc
                inst.name = name
                inst.amount = amount
                inst.sort_order = sort_order
                inst.is_active = bool(is_active)
                inst.category = FeeType.CATEGORY_STANDARD
                inst.due_month = due_month
                inst.due_year = due_year
                inst.save()
            else:
                inst = FeeType.objects.create(
                    school=pension.school,
                    parent=pension,
                    name=name,
                    amount=amount,
                    sort_order=sort_order,
                    is_active=bool(is_active),
                    category=FeeType.CATEGORY_STANDARD,
                    is_recurring=False,
                    description='',
                    due_month=due_month,
                    due_year=due_year,
                )
            keep_ids.append(inst.id)

        obsolete = pension.installments.exclude(id__in=keep_ids)
        for inst in obsolete:
            if inst.transactions.exists():
                inst.is_active = False
                inst.save(update_fields=['is_active', 'updated_at'])
            else:
                inst.delete()

        pension.validate_installments_sum()
    return pension


def sync_fee_class_amounts(fee_type: FeeType, class_amounts_data: list):
    """
    Remplace les montants par classe d'un frais racine (streams Arts/Science).
    class_amounts_data: [{classe_id, amount}, ...]
    - montant manquant / vide / null → ligne supprimée (retour au niveau / défaut)
    """
    from students.models import Classe

    if fee_type.parent_id:
        raise ValidationError(_tr(
            "Les montants par classe s'appliquent à un frais racine.",
            "Per-class amounts apply to a root fee only.",
        ))
    if fee_type.category != FeeType.CATEGORY_PENSION:
        raise ValidationError(_tr(
            "Les montants par classe s'appliquent à une pension.",
            "Per-class amounts apply to tuition only.",
        ))

    with db_transaction.atomic():
        keep_classe_ids = []
        for raw in class_amounts_data or []:
            classe_id = raw.get('classe_id') or raw.get('classe')
            if not classe_id:
                continue
            amount_raw = raw.get('amount', None)
            if amount_raw is None or amount_raw == '':
                continue
            try:
                amount = Decimal(str(amount_raw))
            except Exception as exc:
                raise ValidationError(_tr(
                    f"Montant invalide pour la classe #{classe_id}.",
                    f"Invalid amount for class #{classe_id}.",
                )) from exc
            if amount < 0:
                raise ValidationError(_tr(
                    f"Montant négatif pour la classe #{classe_id}.",
                    f"Negative amount for class #{classe_id}.",
                ))

            try:
                classe = (
                    Classe.objects.for_school(fee_type.school)
                    .select_related('catalog_variant', 'serie', 'serie__catalog_variant')
                    .get(pk=classe_id)
                )
            except Classe.DoesNotExist as exc:
                raise ValidationError(_tr(
                    f"Classe #{classe_id} introuvable.",
                    f"Class #{classe_id} not found.",
                )) from exc

            if not classe_allows_class_fee_override(classe):
                raise ValidationError(_tr(
                    f"La classe « {classe.nom} » n'est pas un stream Arts/Science : "
                    f"utilisez un montant par niveau.",
                    f"Class “{classe.nom}” is not an Arts/Science stream: "
                    f"use a per-level amount.",
                ))

            obj, _created = FeeTypeClassAmount.objects.update_or_create(
                school=fee_type.school,
                fee_type=fee_type,
                classe=classe,
                defaults={'amount': amount},
            )
            keep_classe_ids.append(obj.classe_id)

        FeeTypeClassAmount.objects.for_school(fee_type.school).filter(
            fee_type=fee_type,
        ).exclude(classe_id__in=keep_classe_ids).delete()

    return fee_type


def sync_fee_niveau_amounts(fee_type: FeeType, niveau_amounts_data: list):
    """
    Remplace les montants par niveau d'un frais racine.
    niveau_amounts_data: [{niveau_id, amount}, ...]
    - montant manquant / vide / null → ligne supprimée (retour au défaut)
    """
    from students.models import Niveau

    if fee_type.parent_id:
        raise ValidationError(_tr(
            "Les montants par niveau s'appliquent à un frais racine.",
            "Per-level amounts apply to a root fee only.",
        ))
    if fee_type.category != FeeType.CATEGORY_PENSION:
        raise ValidationError(_tr(
            "Les montants par niveau s'appliquent à une pension.",
            "Per-level amounts apply to tuition only.",
        ))

    with db_transaction.atomic():
        keep_niveau_ids = []
        for raw in niveau_amounts_data or []:
            niveau_id = raw.get('niveau_id') or raw.get('niveau')
            if not niveau_id:
                continue
            amount_raw = raw.get('amount', None)
            if amount_raw is None or amount_raw == '':
                continue
            try:
                amount = Decimal(str(amount_raw))
            except Exception as exc:
                raise ValidationError(_tr(
                    f"Montant invalide pour le niveau #{niveau_id}.",
                    f"Invalid amount for level #{niveau_id}.",
                )) from exc
            if amount < 0:
                raise ValidationError(_tr(
                    f"Montant négatif pour le niveau #{niveau_id}.",
                    f"Negative amount for level #{niveau_id}.",
                ))

            try:
                niveau = Niveau.objects.for_school(fee_type.school).get(pk=niveau_id)
            except Niveau.DoesNotExist as exc:
                raise ValidationError(_tr(
                    f"Niveau #{niveau_id} introuvable.",
                    f"Level #{niveau_id} not found.",
                )) from exc

            obj, _created = FeeTypeNiveauAmount.objects.update_or_create(
                school=fee_type.school,
                fee_type=fee_type,
                niveau=niveau,
                defaults={'amount': amount},
            )
            keep_niveau_ids.append(obj.niveau_id)

        FeeTypeNiveauAmount.objects.for_school(fee_type.school).filter(
            fee_type=fee_type,
        ).exclude(niveau_id__in=keep_niveau_ids).delete()

    return fee_type
