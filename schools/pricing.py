"""
EduCore – Grille tarifaire Cameroun (XAF) — élèves illimités.

Offre Classique (paiement groupé) :
  1 mois  → 10 000 FCFA
  3 mois  → 27 000 FCFA  (−10 %)
  6 mois  → 48 000 FCFA  (−20 %)
 12 mois  → 84 000 FCFA  (−30 %)

Offres spéciales annuelles :
  Early Adopter (20 premières écoles) : 70 000 FCFA / an (5 833 FCFA/mois)
  Parrainage (3 écoles parrainées)    : 70 000 FCFA / an (5 833 FCFA/mois)
"""
from dateutil.relativedelta import relativedelta

# ── Devise unique (Cameroun) ──────────────────
CURRENCY_PRICES = {
    'XAF': {},  # rempli via helpers ; conservé pour compat API
}

SUPPORTED_CURRENCIES = ('XAF',)

CURRENCY_LABELS = [
    {'code': 'XAF', 'label': 'FCFA (Cameroun)'},
]

CLASSIC_MONTHLY_REF = 10_000

CLASSIC_PRICES = {
    1: 10_000,
    3: 27_000,
    6: 48_000,
    12: 84_000,
}

CLASSIC_SAVINGS = {
    1: 0,
    3: 3_000,
    6: 12_000,
    12: 36_000,
}

# Annuel promo (early adopter / bonus parrainage activé)
REFERRAL_ANNUAL_PRICE = 70_000

# Plan de test paiement NotchPay (DEBUG / SANDBOX_PLAN uniquement)
SANDBOX_PRICE = 100
SANDBOX_MONTHS = 1

VALID_DURATIONS = frozenset(CLASSIC_PRICES.keys())
SIGNUP_DURATIONS = frozenset(VALID_DURATIONS)
PLAN_CLASSIC = 'classic'
PLAN_SANDBOX = 'sandbox'
# Conservé uniquement pour lire d'anciens abonnements / migrations
PLAN_LOYALTY = 'loyalty'
VALID_PLANS = frozenset({PLAN_CLASSIC, PLAN_SANDBOX})
# Alias historiques encore acceptés en lecture → mappés vers Classique
_LEGACY_PLAN_MAP = {
    'monthly_classic': (PLAN_CLASSIC, 1),
    'monthly_loyalty': (PLAN_CLASSIC, 1),
    'annual_standard': (PLAN_CLASSIC, 12),
    'annual_promo': (PLAN_CLASSIC, 12),
    PLAN_LOYALTY: (PLAN_CLASSIC, 1),
}

BONUS_FREE_MONTHS = 2  # première souscription uniquement (pas pour sandbox)


def sandbox_plan_enabled():
    """Expose le plan 100 FCFA uniquement en debug ou via flag env."""
    from django.conf import settings
    if getattr(settings, 'SANDBOX_PLAN_ENABLED', None) is not None:
        return bool(settings.SANDBOX_PLAN_ENABLED)
    return bool(getattr(settings, 'DEBUG', False))


def normalize_currency(currency):
    code = (currency or 'XAF').upper().strip()
    return 'XAF' if code not in SUPPORTED_CURRENCIES else code


def currency_unit(currency=None):
    return 'FCFA'


def normalize_duration(duration_months, plan=PLAN_CLASSIC):
    try:
        months = int(duration_months)
    except (TypeError, ValueError):
        months = 1
    if plan == PLAN_SANDBOX:
        return SANDBOX_MONTHS
    if months not in VALID_DURATIONS:
        raise ValueError(
            f"Durée invalide : {months}. Valeurs : {sorted(VALID_DURATIONS)}"
        )
    return months


def resolve_plan_alias(plan, duration_months=1):
    """
    Normalise plan + durée. L'ancienne offre Fidélité est remappée
    vers Classique 1 mois (plus commercialisée).
    """
    plan = (plan or PLAN_CLASSIC).lower().strip()
    if plan in _LEGACY_PLAN_MAP:
        return _LEGACY_PLAN_MAP[plan]
    return plan, duration_months


def get_plan_amount(plan, duration_months=1, currency='XAF'):
    """Montant checkout en XAF (entiers NotchPay)."""
    normalize_currency(currency)  # force XAF
    plan, duration_months = resolve_plan_alias(plan, duration_months)
    if plan == PLAN_SANDBOX:
        if not sandbox_plan_enabled():
            raise ValueError('Plan sandbox indisponible hors mode test.')
        return SANDBOX_PRICE
    if plan == PLAN_CLASSIC:
        months = normalize_duration(duration_months, PLAN_CLASSIC)
        return CLASSIC_PRICES[months]
    raise ValueError(f"Plan inconnu : {plan}")


def get_classic_saving(duration_months):
    months = normalize_duration(duration_months, PLAN_CLASSIC)
    return CLASSIC_SAVINGS[months]


def monthly_equivalent(plan, duration_months=1):
    plan, duration_months = resolve_plan_alias(plan, duration_months)
    months = normalize_duration(duration_months, PLAN_CLASSIC)
    return CLASSIC_PRICES[months] // months


def add_months(dt, months):
    return dt + relativedelta(months=months)


def classic_grid():
    """Liste des durées classiques pour l'API / le frontend."""
    rows = []
    for months in (1, 3, 6, 12):
        price = CLASSIC_PRICES[months]
        saving = CLASSIC_SAVINGS[months]
        ref_total = CLASSIC_MONTHLY_REF * months
        rows.append({
            'months': months,
            'price': price,
            'saving': saving,
            'monthly_equiv': price // months,
            'saving_pct': (
                round(100 * saving / ref_total) if ref_total else 0
            ),
            'label': '1 mois' if months == 1 else f'{months} mois',
        })
    return rows


def early_adopter_slots():
    """Quotas des 20 premières écoles (early adopter)."""
    from schools.models import School

    total = 20
    used = School.objects.filter(is_early_adopter=True).count()
    remaining = max(0, total - used)
    return {
        'total_slots': total,
        'used_slots': used,
        'remaining_slots': remaining,
        'available': remaining > 0,
        'annual_promo_price': REFERRAL_ANNUAL_PRICE,
        'annual_standard_price': CLASSIC_PRICES[12],
    }


def public_pricing_payload():
    """Réponse publique /api/schools/pricing/."""
    classic_rows = classic_grid()
    early = early_adopter_slots()
    plans = []
    for row in classic_rows:
        is_monthly = row['months'] == 1
        plans.append({
            'id': f"classic_{row['months']}",
            'plan': PLAN_CLASSIC,
            'duration_months': row['months'],
            'label': f"Classique — {row['label']}",
            'price': row['price'],
            'saving': row['saving'],
            'saving_pct': row['saving_pct'],
            'monthly_equiv': row['monthly_equiv'],
            'currency': 'FCFA',
            'duration': row['label'],
            'description': (
                'Accès mensuel standard'
                if is_monthly
                else f"Paiement groupé — économisez {row['saving']:,} FCFA".replace(',', ' ')
            ),
            'highlight': row['months'] == 12 and not early['available'],
            'badge': f"-{row['saving_pct']}%" if row['saving'] else None,
            'available': True,
            'signup_available': True,
            'early_adopter_promo': False,
        })

    # Carte promo 20 premières écoles — absente dès que le quota est plein
    if early['available']:
        promo_price = REFERRAL_ANNUAL_PRICE
        promo_saving = CLASSIC_MONTHLY_REF * 12 - promo_price
        plans.append({
            'id': 'classic_12_promo',
            'plan': PLAN_CLASSIC,
            'duration_months': 12,
            'label': 'Annuel Promotionnel — 20 premières écoles',
            'price': promo_price,
            'saving': promo_saving,
            'saving_pct': round(100 * promo_saving / (CLASSIC_MONTHLY_REF * 12)),
            'monthly_equiv': promo_price // 12,
            'currency': 'FCFA',
            'duration': '12 mois',
            'description': (
                f"Tarif early adopter — {promo_price:,} FCFA à vie "
                f"({early['remaining_slots']} place(s) restante(s) sur {early['total_slots']})"
            ).replace(',', ' '),
            'highlight': True,
            'badge': 'PROMO',
            'available': True,
            'signup_available': True,
            'early_adopter_promo': True,
        })

    if sandbox_plan_enabled():
        plans.append({
            'id': 'sandbox',
            'plan': PLAN_SANDBOX,
            'duration_months': SANDBOX_MONTHS,
            'label': 'Test paiement — 100 FCFA',
            'price': SANDBOX_PRICE,
            'saving': 0,
            'saving_pct': 0,
            'monthly_equiv': SANDBOX_PRICE,
            'currency': 'FCFA',
            'duration': '1 mois',
            'description': (
                'Offre de test NotchPay (mode debug uniquement). '
                'Montant minimal pour valider le flux de paiement.'
            ),
            'highlight': False,
            'badge': 'TEST',
            'available': True,
            'signup_available': True,
            'note': 'Réservé aux tests — désactivé si DEBUG=False',
            'early_adopter_promo': False,
        })
    return {
        'currency': 'XAF',
        'currencies': CURRENCY_LABELS,
        'unit': 'FCFA',
        'classic': {
            'label': 'Offre Classique',
            'description': 'Paiement groupé avec réduction selon la durée',
            'durations': classic_rows,
        },
        'sandbox': (
            {
                'label': 'Test paiement',
                'months': SANDBOX_MONTHS,
                'price': SANDBOX_PRICE,
                'description': '100 FCFA — tests NotchPay (DEBUG)',
                'signup_available': True,
            }
            if sandbox_plan_enabled()
            else None
        ),
        'early_adopter': early,
        'plans': plans,
        'bonus_offert': {
            'title': '2 mois offerts à la première souscription',
            'description': (
                'Vous payez la durée choisie et recevez 2 mois supplémentaires gratuits. '
                'Exemple : 3 mois payés (27 000 FCFA) → 5 mois d\'accès.'
            ),
            'bonus_months': BONUS_FREE_MONTHS,
            'applies_to': 'Première souscription uniquement',
        },
        'terms': {
            'no_early_refund': (
                'L\'abonnement est dû pour toute la période choisie, '
                'même en cas d\'arrêt anticipé. Pas de remboursement au prorata.'
            ),
        },
        'referral': {
            'title': 'Bonus parrainage',
            'description': (
                'Parrainez 3 écoles et débloquez l\'annuel à 70 000 FCFA à vie '
                '(au lieu de 84 000 FCFA).'
            ),
            'target': 3,
            'annual_price': 70_000,
        },
        'features': [
            'Élèves illimités, notes, bulletins & présences',
            'Finances, comptabilité & RH',
            'Mode hors-ligne (PWA)',
            'Support WhatsApp & e-mail',
            'Accès complet à tous les modules',
        ],
    }


# Remplir CURRENCY_PRICES pour compat (tests / anciens appels plan-only)
CURRENCY_PRICES['XAF'] = {
    'classic': CLASSIC_PRICES[1],
    'sandbox': SANDBOX_PRICE,
    'monthly_classic': CLASSIC_PRICES[1],
    'annual_standard': CLASSIC_PRICES[12],
}
