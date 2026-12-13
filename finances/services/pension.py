"""
Helpers pension / tranches / soldes dus.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction as db_transaction
from django.db.models import Sum

from finances.models import (
    FeeType, FeeTypeClassAmount, FeeTypeNiveauAmount, FeeTypeSerieAmount, Transaction,
)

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
      2. Montant série (FeeTypeSerieAmount) — 4ème ALL ≠ 4ème ESP, F4 Science ≠ F4 Arts…
      3. Montant niveau (FeeTypeNiveauAmount) — classes ABC / groupes sans série
      4. Pension sans grille correspondante → 0 (aucun montant par défaut) ;
         autres catégories (inscription…) → montant de référence (FeeType.amount).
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

    serie_id = getattr(classe_obj, 'serie_id', None)
    if serie_id:
        serie_amt = (
            FeeTypeSerieAmount.objects.for_school(fee_type.school)
            .filter(fee_type_id=fee_type.id, serie_id=serie_id)
            .values_list('amount', flat=True)
            .first()
        )
        if serie_amt is not None:
            return Decimal(str(serie_amt))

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

    # Aucun montant défini pour ce niveau / stream : rien n'est exigible
    # (la pension est définie par classe, jamais par défaut).
    if fee_type.category == FeeType.CATEGORY_PENSION:
        return Decimal('0')
    return base


def installments_reference_total(pension) -> Decimal:
    """
    Somme des tranches actives d'une pension — utilisée comme base de
    répartition proportionnelle quand la pension n'a pas de montant
    de référence (amount = 0 : traite « pas de défaut »).
    """
    total = (
        pension.installments.filter(is_active=True)
        .aggregate(s=Sum('amount'))['s']
    )
    return Decimal(str(total or 0))


class FeeAmountGrid:
    """
    Grille préchargée des montants pension par école — pour la résolution
    batchée (listes d'élèves, créances du dashboard) SANS requête par élève.

    Charge en 3 requêtes : overrides par classe, montants par série, montants
    par niveau (pour les pensions racines concernées). La bascule d'une
    « classe » résolue se fait alors en pur Python.
    """

    def __init__(self):
        self.class_map = {}    # (fee_type_id, classe_id) → Decimal
        self.serie_map = {}    # (fee_type_id, serie_id) → Decimal
        self.niveau_map = {}   # (fee_type_id, niveau_id) → Decimal
        self.inst_ref = {}     # fee_type_id → Decimal (somme des tranches)

    @classmethod
    def load(cls, school, fee_types) -> 'FeeAmountGrid':
        """
        fee_types : frais payables ET leurs pensions racines
        (les tranches pointent via parent sur le racine).
        """
        grid = cls()
        root_ids = set()
        for ft in fee_types or []:
            if ft.parent_id:
                root_ids.add(ft.parent_id)
            elif ft.category == FeeType.CATEGORY_PENSION:
                root_ids.add(ft.id)
        if not root_ids:
            return grid
        roots = FeeType.objects.for_school(school).filter(id__in=root_ids)

        # Les tranches peuvent porter leur propre grille (override direct) :
        # on charge aussi leurs lignes, pas seulement celles des racines.
        grid_ids = set(root_ids)
        grid_ids.update(
            FeeType.objects.for_school(school)
            .filter(parent_id__in=root_ids, is_active=True)
            .values_list('id', flat=True)
        )

        for row in FeeTypeClassAmount.objects.for_school(school).filter(
                fee_type_id__in=grid_ids).values_list(
                'fee_type_id', 'classe_id', 'amount'):
            grid.class_map[(row[0], row[1])] = Decimal(str(row[2]))
        for row in FeeTypeSerieAmount.objects.for_school(school).filter(
                fee_type_id__in=grid_ids).values_list(
                'fee_type_id', 'serie_id', 'amount'):
            grid.serie_map[(row[0], row[1])] = Decimal(str(row[2]))
        for row in FeeTypeNiveauAmount.objects.for_school(school).filter(
                fee_type_id__in=grid_ids).values_list(
                'fee_type_id', 'niveau_id', 'amount'):
            grid.niveau_map[(row[0], row[1])] = Decimal(str(row[2]))
        for r in roots:
            grid.inst_ref[r.id] = None  # rempli à la demande via _inst_ref_total
        return grid

    def _inst_ref_total(self, school, parent_id) -> Decimal:
        """Somme des tranches actives d'un parent (mis en cache)."""
        total = (
            FeeType.objects.for_school(school)
            .filter(parent_id=parent_id, is_active=True)
            .aggregate(s=Sum('amount'))['s']
        )
        return Decimal(str(total or 0))

    def reference_for_parent(self, school, parent_id) -> Decimal:
        if parent_id not in self.inst_ref:
            return self._inst_ref_total(school, parent_id)
        if self.inst_ref[parent_id] is None:
            self.inst_ref[parent_id] = self._inst_ref_total(school, parent_id)
        return self.inst_ref[parent_id]


def resolve_root_fee_amount_with_grid(fee_type, classe, grid=None) -> Decimal:
    """
    Variante pure de resolve_root_fee_amount : aucune requête —
    la grille (FeeAmountGrid) a été préchargée en amont.
    """
    base = Decimal(str(fee_type.amount or 0))
    if not grid or classe is None:
        return base

    if classe_allows_class_fee_override(classe):
        override = grid.class_map.get((fee_type.id, classe.pk))
        if override is not None:
            return override

    if classe.serie_id:
        serie_amt = grid.serie_map.get((fee_type.id, classe.serie_id))
        if serie_amt is not None:
            return serie_amt

    if classe.niveau_id:
        niveau_amt = grid.niveau_map.get((fee_type.id, classe.niveau_id))
        if niveau_amt is not None:
            return niveau_amt

    # Aucun montant défini pour ce niveau / stream : rien n'est exigible
    # (la pension est définie par classe, jamais par défaut).
    if fee_type.category == FeeType.CATEGORY_PENSION:
        return Decimal('0')
    return base


def resolve_fee_amount_with_grid(fee_type, classe, grid, school) -> Decimal:
    """
    Variante pure de resolve_fee_amount (tranches incluses) : aucune requête.
    """
    if fee_type.parent_id:
        # 1) Override DIRECT de la tranche (classe stream → série → niveau) :
        #    l'école fixe elle-même le montant de chaque tranche par classe —
        #    même si la tranche n'a pas de montant de référence.
        if grid and classe is not None:
            if classe_allows_class_fee_override(classe):
                override = grid.class_map.get((fee_type.id, classe.pk))
                if override is not None:
                    return override
            if classe.serie_id:
                override = grid.serie_map.get((fee_type.id, classe.serie_id))
                if override is not None:
                    return override
            if classe.niveau_id:
                override = grid.niveau_map.get((fee_type.id, classe.niveau_id))
                if override is not None:
                    return override
        inst_base = Decimal(str(fee_type.amount or 0))
        if inst_base <= 0:
            return Decimal('0')
        # 2) Sinon : prorata historique
        parent = fee_type.parent
        parent_base = (
            Decimal(str(parent.amount or 0))
            if parent is not None else Decimal('0')
        )
        parent_due = (
            resolve_root_fee_amount_with_grid(parent, classe, grid)
            if parent is not None else Decimal('0')
        )
        if parent_base > 0:
            if parent_due != parent_base:
                return (inst_base * parent_due / parent_base).quantize(
                    Decimal('0.01'), rounding=ROUND_HALF_UP,
                )
            return inst_base
        ref = grid.reference_for_parent(school, fee_type.parent_id) if grid else Decimal('0')
        if ref > 0 and inst_base != ref:
            return (inst_base * parent_due / ref).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP,
            )
        return inst_base
    return resolve_root_fee_amount_with_grid(fee_type, classe, grid)


def resolve_fee_amount(fee_type, student=None, classe=None) -> Decimal:
    """
    Montant dû pour un type payable.
    - Tranche : proportionnelle au total pension résolu (classe stream /
      série / niveau). Base de proportion :
        · montant de référence de la pension si > 0,
        · sinon somme des tranches (répartition en pourcentage).
    - Racine : override stream → série → niveau → (défaut autres catégories).
    """
    if fee_type.parent_id:
        parent = fee_type.parent
        if parent is None:
            return Decimal(str(fee_type.amount or 0))
        # 1) Override DIRECT de la tranche (classe stream → série → niveau)
        classe_obj = _resolve_classe_obj(
            student=student, classe=classe, school=fee_type.school,
        )
        if classe_obj is not None:
            if classe_allows_class_fee_override(classe_obj):
                override = (
                    FeeTypeClassAmount.objects.for_school(fee_type.school)
                    .filter(fee_type_id=fee_type.id, classe_id=classe_obj.pk)
                    .values_list('amount', flat=True)
                    .first()
                )
                if override is not None:
                    return Decimal(str(override))
            if classe_obj.serie_id:
                override = (
                    FeeTypeSerieAmount.objects.for_school(fee_type.school)
                    .filter(fee_type_id=fee_type.id, serie_id=classe_obj.serie_id)
                    .values_list('amount', flat=True)
                    .first()
                )
                if override is not None:
                    return Decimal(str(override))
            if classe_obj.niveau_id:
                override = (
                    FeeTypeNiveauAmount.objects.for_school(fee_type.school)
                    .filter(fee_type_id=fee_type.id, niveau_id=classe_obj.niveau_id)
                    .values_list('amount', flat=True)
                    .first()
                )
                if override is not None:
                    return Decimal(str(override))
        # 2) Sinon : prorata historique
        inst_base = Decimal(str(fee_type.amount or 0))
        if inst_base <= 0:
            return Decimal('0')
        parent_base = Decimal(str(parent.amount or 0))
        parent_due = resolve_root_fee_amount(parent, student=student, classe=classe)
        if parent_base > 0:
            if parent_due != parent_base:
                scaled = (inst_base * parent_due / parent_base).quantize(
                    Decimal('0.01'), rounding=ROUND_HALF_UP,
                )
                return scaled
            return inst_base
        # Pension sans montant de référence : les tranches sont des poids ;
        # chaque échéance = part de la tranche sur la somme des tranches.
        ref = installments_reference_total(parent)
        if ref > 0 and inst_base != ref:
            scaled = (inst_base * parent_due / ref).quantize(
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


def classes_map_for_students(school, students) -> dict:
    """{classe_id: Classe} chargé en UNE requête (relations pour la grille)."""
    from students.models import Classe

    classe_ids = {s.classe_id for s in students if s.classe_id}
    if not classe_ids:
        return {}
    qs = (
        Classe.objects.select_related(
            'niveau', 'catalog_variant', 'serie', 'serie__catalog_variant',
        ).filter(pk__in=classe_ids)
    )
    if school is not None:
        qs = qs.for_school(school)
    return {c.pk: c for c in qs}


def student_payment_snapshots(school, students, fees=None, payments_map=None, today=None):
    """
    Version BATCHÉE de student_payment_snapshot : résout la grille de
    montants une seule fois (3 requêtes) puis calcule les snapshots des
    élèves en pur Python — plus aucune requête par élève.

    Retour : {student_id: snapshot} (mêmes champs que student_payment_snapshot).
    """
    today = today or date.today()
    fees = list(fees) if fees is not None else list(core_payable_fees(school))
    if payments_map is None:
        payments_map = build_payments_map(school, student_ids=[s.id for s in students])

    classe_map = classes_map_for_students(school, students)
    grid = FeeAmountGrid.load(school, fees)

    snapshots = {}
    for student in students:
        classe = classe_map.get(student.classe_id) if student.classe_id else None

        inscription_remaining = Decimal('0')
        currently_due_remaining = Decimal('0')
        total_paid = Decimal('0')
        settlements = {}
        has_inscription = False

        for fee in fees:
            due = resolve_fee_amount_with_grid(fee, classe, grid, school)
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
        if not is_debtor:
            status = 'up_to_date'
        elif total_paid <= 0:
            status = 'unpaid'
        else:
            status = 'late'

        snapshots[student.id] = {
            'status': status,
            'is_debtor': is_debtor,
            'has_inscription': has_inscription,
            'inscription_paid': has_inscription and inscription_remaining <= 0,
            'inscription_remaining': inscription_remaining,
            'currently_due_remaining': currently_due_remaining,
            'settlements': settlements,
            'total_paid': total_paid,
        }
    return snapshots


def student_payment_snapshot(school, student, fees=None, payments_map=None, today=None):
    """
    Snapshot paiement pour un élève (délégue à la version batchée).
    status: unpaid | late | up_to_date
    is_debtor: doit encore de l'argent exigible (inscription + échéances atteintes)
    """
    return student_payment_snapshots(
        school, [student], fees=fees, payments_map=payments_map, today=today,
    )[student.id]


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
    today = date.today()
    snapshots = student_payment_snapshots(school, students, fees=fees, today=today)
    return [
        student.id for student in students
        if matches_payment_filter(snapshots[student.id], payment_filter, fees=fees)
    ]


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


def sync_pension_installments(pension: FeeType, installments_data: list, user=None):
    """
    Crée / met à jour / désactive les tranches d'une pension.
    installments_data: [{id?, name, amount, sort_order?, is_active?}, ...]
    """
    from .fee_audit import record_fee_audit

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
                raw_amount = raw.get('amount')
                if raw_amount in (None, ''):
                    # Montant de référence optionnel : sans valeur, la tranche
                    # n'a pas de poids de prorata (les montants par classe
                    # saisis directement font foi).
                    amount = Decimal('0')
                else:
                    amount = Decimal(str(raw_amount))
            except Exception as exc:
                raise ValidationError(_tr(
                    f"Montant invalide pour « {name} ».",
                    f"Invalid amount for “{name}”.",
                )) from exc
            if amount < 0:
                raise ValidationError(_tr(
                    f"Le montant de « {name} » ne peut pas être négatif.",
                    f"The amount for “{name}” cannot be negative.",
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
                old_amount = inst.amount
                inst.name = name
                inst.amount = amount
                inst.sort_order = sort_order
                inst.is_active = bool(is_active)
                inst.category = FeeType.CATEGORY_STANDARD
                inst.due_month = due_month
                inst.due_year = due_year
                inst.save()
                if old_amount != amount or inst.is_active != bool(is_active):
                    record_fee_audit(
                        pension.school, user=user, fee_type=pension,
                        action='installment_set',
                        target=name[:120], target_id=inst.id,
                        old_value=old_amount, new_value=amount,
                    )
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
                record_fee_audit(
                    pension.school, user=user, fee_type=pension,
                    action='installment_set',
                    target=name[:120], target_id=inst.id,
                    new_value=amount,
                )
            keep_ids.append(inst.id)

        obsolete = pension.installments.exclude(id__in=keep_ids)
        for inst in obsolete:
            if inst.transactions.exists():
                inst.is_active = False
                inst.save(update_fields=['is_active', 'updated_at'])
            else:
                inst.delete()
            record_fee_audit(
                pension.school, user=user, fee_type=pension,
                action='installment_removed',
                target=(inst.name or f"#{inst.id}")[:120],
                target_id=inst.id,
                old_value=inst.amount,
            )

        # Sans AUCUN montant de référence, les tranches servent de répartition
        # ÉGALE : poids identique (1) pour que le prorata tombe sur une part
        # égale du montant réel de chaque classe.
        if keep_ids:
            zero_count = pension.installments.filter(
                id__in=keep_ids, is_active=True, amount=0,
            ).count()
            active_count = pension.installments.filter(
                id__in=keep_ids, is_active=True,
            ).count()
            if zero_count == active_count and active_count > 0:
                pension.installments.filter(id__in=keep_ids).update(amount=Decimal('1'))

        pension.validate_installments_sum()
    return pension


def sync_fee_serie_amounts(fee_type: FeeType, serie_amounts_data: list, user=None):
    """
    Remplace les montants par série d'un frais racine.
    serie_amounts_data: [{serie_id, amount}, ...]
    - montant manquant / vide / null → ligne supprimée (rien exigible pour cette série)
    """
    from students.models import Serie

    from .fee_audit import record_fee_audit

    # Tranches incluses : une tranche peut porter ses propres montants
    # (override direct), une racine doit être une pension.
    if fee_type.parent_id is None and fee_type.category != FeeType.CATEGORY_PENSION:
        raise ValidationError(_tr(
            "Les montants par série s'appliquent à une pension.",
            "Per-series amounts apply to tuition only.",
        ))

    with db_transaction.atomic():
        keep_serie_ids = []
        old_map = {
            r.serie_id: r.amount
            for r in FeeTypeSerieAmount.objects.for_school(fee_type.school)
            .filter(fee_type=fee_type)
        }
        for raw in serie_amounts_data or []:
            serie_id = raw.get('serie_id') or raw.get('serie')
            if not serie_id:
                continue
            amount_raw = raw.get('amount', None)
            if amount_raw is None or amount_raw == '':
                continue
            try:
                amount = Decimal(str(amount_raw))
            except Exception as exc:
                raise ValidationError(_tr(
                    f"Montant invalide pour la série #{serie_id}.",
                    f"Invalid amount for series #{serie_id}.",
                )) from exc
            if amount < 0:
                raise ValidationError(_tr(
                    f"Montant négatif pour la série #{serie_id}.",
                    f"Negative amount for series #{serie_id}.",
                ))

            try:
                serie = Serie.objects.for_school(fee_type.school).get(pk=serie_id)
            except Serie.DoesNotExist as exc:
                raise ValidationError(_tr(
                    f"Série #{serie_id} introuvable.",
                    f"Series #{serie_id} not found.",
                )) from exc

            obj, _created = FeeTypeSerieAmount.objects.update_or_create(
                school=fee_type.school,
                fee_type=fee_type,
                serie=serie,
                defaults={'amount': amount},
            )
            keep_serie_ids.append(obj.serie_id)
            record_fee_audit(
                fee_type.school, user=user, fee_type=fee_type,
                action='serie_amount_set',
                target=f"{serie.niveau.nom} — {serie.nom}"[:120],
                target_id=serie.id,
                old_value=old_map.get(serie.id),
                new_value=amount,
            )

        removed = (
            FeeTypeSerieAmount.objects.for_school(fee_type.school)
            .filter(fee_type=fee_type,)
            .exclude(serie_id__in=keep_serie_ids)
        )
        for row in removed:
            labels = []
            serie = row.serie
            if serie is not None:
                labels.append((serie.niveau.nom if serie.niveau else ''))
                labels.append(serie.nom)
            record_fee_audit(
                fee_type.school, user=user, fee_type=fee_type,
                action='serie_amount_removed',
                target=' — '.join(l for l in labels if l) or f"#{row.serie_id}",
                target_id=row.serie_id,
                old_value=row.amount,
            )
        removed.delete()

    return fee_type


def sync_fee_class_amounts(fee_type: FeeType, class_amounts_data: list, user=None):
    """
    Remplace les montants par classe d'un frais racine (streams Arts/Science).
    class_amounts_data: [{classe_id, amount}, ...]
    - montant manquant / vide / null → ligne supprimée (retour au niveau / défaut)
    """
    from students.models import Classe

    from .fee_audit import record_fee_audit

    # Tranches incluses : une tranche peut porter ses propres montants
    # (override direct), une racine doit être une pension.
    if fee_type.parent_id is None and fee_type.category != FeeType.CATEGORY_PENSION:
        raise ValidationError(_tr(
            "Les montants par classe s'appliquent à une pension.",
            "Per-class amounts apply to tuition only.",
        ))

    with db_transaction.atomic():
        keep_classe_ids = []
        old_map = {
            r.classe_id: r.amount
            for r in FeeTypeClassAmount.objects.for_school(fee_type.school)
            .filter(fee_type=fee_type)
        }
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
            record_fee_audit(
                fee_type.school, user=user, fee_type=fee_type,
                action='class_amount_set',
                target=f"{classe.nom}"[:120],
                target_id=classe.id,
                old_value=old_map.get(classe.id),
                new_value=amount,
            )

        removed = (
            FeeTypeClassAmount.objects.for_school(fee_type.school)
            .filter(fee_type=fee_type)
            .exclude(classe_id__in=keep_classe_ids)
        )
        for row in removed:
            record_fee_audit(
                fee_type.school, user=user, fee_type=fee_type,
                action='class_amount_removed',
                target=(row.classe.nom if row.classe_id else f"#{row.classe_id}"),
                target_id=row.classe_id,
                old_value=row.amount,
            )
        removed.delete()

    return fee_type


def sync_fee_niveau_amounts(fee_type: FeeType, niveau_amounts_data: list, user=None):
    """
    Remplace les montants par niveau d'un frais racine.
    niveau_amounts_data: [{niveau_id, amount}, ...]
    - montant manquant / vide / null → ligne supprimée (retour au défaut)
    """
    from students.models import Niveau, Serie

    from .fee_audit import record_fee_audit

    # Tranches incluses : une tranche peut porter ses propres montants
    # (override direct), une racine doit être une pension.
    if fee_type.parent_id is None and fee_type.category != FeeType.CATEGORY_PENSION:
        raise ValidationError(_tr(
            "Les montants par niveau s'appliquent à une pension.",
            "Per-level amounts apply to tuition only.",
        ))

    with db_transaction.atomic():
        keep_niveau_ids = []
        old_map = {
            r.niveau_id: r.amount
            for r in FeeTypeNiveauAmount.objects.for_school(fee_type.school)
            .filter(fee_type=fee_type)
        }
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

            # Règle métier : les niveaux qui ont des séries (4ème ALL/ESP,
            # 2nde A/C/D, technique F1–F8, streams Science/Arts…) se tarifent
            # PAR SÉRIE uniquement. Un montant « par niveau » n'a de sens que
            # pour les niveaux sans série (6ème, 5ème, Form 1 A/B/C…).
            has_series = (
                Serie.objects.for_school(fee_type.school)
                .filter(niveau=niveau)
                .exists()
            )
            if has_series:
                raise ValidationError(_tr(
                    f"Le niveau « {niveau.nom} » possède des séries : "
                    "saisissez les montants PAR SÉRIE (ex. 1ère A, 1ère C).",
                    f"Level « {niveau.nom} » has series: amounts must be "
                    "set PER SERIES (e.g. Form 5 Science, Form 5 Arts).",
                ))

            obj, _created = FeeTypeNiveauAmount.objects.update_or_create(
                school=fee_type.school,
                fee_type=fee_type,
                niveau=niveau,
                defaults={'amount': amount},
            )
            keep_niveau_ids.append(obj.niveau_id)
            record_fee_audit(
                fee_type.school, user=user, fee_type=fee_type,
                action='niveau_amount_set',
                target=(niveau.nom or f"#{niveau.id}")[:120],
                target_id=niveau.id,
                old_value=old_map.get(niveau.id),
                new_value=amount,
            )

        removed = (
            FeeTypeNiveauAmount.objects.for_school(fee_type.school)
            .filter(fee_type=fee_type)
            .exclude(niveau_id__in=keep_niveau_ids)
        )
        for row in removed:
            record_fee_audit(
                fee_type.school, user=user, fee_type=fee_type,
                action='niveau_amount_removed',
                target=(row.niveau.nom if row.niveau_id else f"#{row.niveau_id}"),
                target_id=row.niveau_id,
                old_value=row.amount,
            )
        removed.delete()

    return fee_type
