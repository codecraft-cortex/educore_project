"""
EduCore – Orchestration paiements abonnement NotchPay.
"""
import logging
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from .models import PendingRegistration, School, Subscription, SubscriptionPayment
from .notchpay import (
    NotchPayError,
    initialize_payment,
    is_configured,
    process_payment,
    retrieve_payment,
    _normalize_cm_momo_phone,
)
from .pricing import (
    get_plan_amount,
    normalize_currency,
    normalize_duration,
    resolve_plan_alias,
    PLAN_CLASSIC,
    PLAN_SANDBOX,
    sandbox_plan_enabled,
)
from .services import provision_school_with_admin

logger = logging.getLogger('educore')

PENDING_TTL_HOURS = 24
# Canaux Mobile Money Cameroun (Direct Charge)
MOBILE_MONEY_CHANNELS = frozenset({'cm.mtn', 'cm.orange', 'cm.mobile'})


def _resolve_plan_duration(plan, duration_months=1, *, for_signup=False):
    from .pricing import SIGNUP_DURATIONS

    plan, months = resolve_plan_alias(plan, duration_months or 1)
    months = normalize_duration(months, plan)

    if for_signup and plan == PLAN_CLASSIC and months not in SIGNUP_DURATIONS:
        raise ValueError(
            "Le mensuel classique n'est plus proposé à l'inscription. "
            "Choisissez 3, 6, 9 ou 12 mois."
        )
    return plan, months


def _callback_url():
    base = (getattr(settings, 'FRONTEND_URL', '') or 'http://localhost:5173').rstrip('/')
    return f'{base}/payment/callback'


def _make_reference(prefix):
    return f'{prefix}_{uuid.uuid4().hex[:20]}'


def _customer_payload(email='', phone='', name=''):
    customer = {}
    if name:
        customer['name'] = name
    if email:
        customer['email'] = email
    if phone:
        customer['phone'] = phone
    return customer or None


def _scalar_id(value):
    if value is None or isinstance(value, (dict, list)):
        return ''
    text = str(value).strip()
    return text[:255] if text else ''


COMPLETE_STATUSES = frozenset({'complete'})
FAILURE_STATUSES = frozenset({
    'failed', 'canceled', 'cancelled', 'expired', 'abandoned', 'rejected',
})


def _notch_transaction_id(payload):
    """Extract a short transaction id from NotchPay init/retrieve payloads."""
    if not isinstance(payload, dict):
        return ''

    trx = payload.get('transaction')
    if isinstance(trx, dict):
        for key in ('id', 'reference', 'trxref'):
            found = _scalar_id(trx.get(key))
            if found:
                return found
        nested = trx.get('transaction')
        if isinstance(nested, dict):
            return _notch_transaction_id({'transaction': nested})
        return _scalar_id(nested)
    found = _scalar_id(trx)
    if found:
        return found

    data = payload.get('data')
    if isinstance(data, dict) and data is not payload:
        return _notch_transaction_id(data)
    return ''


def _payment_status_from_payload(payload):
    """
    Statut métier NotchPay (pending/complete/expired/…).
    Ignore le status HTTP envelope (Accepted/OK).
    """
    if not isinstance(payload, dict):
        return ''

    trx = payload.get('transaction')
    if isinstance(trx, dict):
        st = (trx.get('status') or '').strip().lower()
        if st and st not in ('accepted', 'ok', 'success'):
            return st
        nested = trx.get('transaction')
        if isinstance(nested, dict):
            nested_st = (nested.get('status') or '').strip().lower()
            if nested_st and nested_st not in ('accepted', 'ok', 'success'):
                return nested_st

    data = payload.get('data')
    if isinstance(data, dict):
        st = (data.get('status') or '').strip().lower()
        if st and st not in ('accepted', 'ok', 'success'):
            return st
        if isinstance(data.get('transaction'), dict):
            return _payment_status_from_payload({'transaction': data['transaction']})

    # Payload plat (webhook data)
    st = (payload.get('status') or '').strip().lower()
    if st and st not in ('accepted', 'ok', 'success'):
        return st
    return ''


def fetch_remote_payment_status(payment):
    """Interroge NotchPay et renvoie (status, payload)."""
    candidates = []
    if payment.notch_transaction:
        candidates.append(payment.notch_transaction)
    if payment.reference and payment.reference not in candidates:
        candidates.append(payment.reference)

    last_error = None
    for ref in candidates:
        try:
            remote = retrieve_payment(ref)
        except NotchPayError as exc:
            last_error = exc
            continue
        status = _payment_status_from_payload(remote)
        trx_id = _notch_transaction_id(remote)
        if trx_id and trx_id != payment.notch_transaction:
            payment.notch_transaction = trx_id
            payment.save(update_fields=['notch_transaction', 'updated_at'])
        return status, remote

    if last_error:
        raise last_error
    raise NotchPayError('Impossible de récupérer le statut NotchPay.')


def apply_confirmed_remote_status(payment, status, remote_payload=None):
    """
    Applique un statut NotchPay déjà confirmé via l'API retrieve.
    Ne provisionne l'école QUE si status == complete.
    """
    status = (status or '').strip().lower()
    if status in COMPLETE_STATUSES:
        result = fulfill_payment(payment, event_payload=remote_payload)
        school = result.get('school')
        return {
            'ok': True,
            'action': 'fulfilled',
            'already_processed': result.get('already_processed', False),
            'reference': payment.reference,
            'status': 'complete',
            'school_id': school.id if school else None,
        }

    if status in FAILURE_STATUSES:
        fail_status = 'expired' if status == 'expired' else 'failed'
        if 'cancel' in status:
            fail_status = 'canceled'
        with transaction.atomic():
            mark_payment_failed(
                payment, status=fail_status, event_payload=remote_payload,
            )
        return {
            'ok': True,
            'action': 'failed',
            'reference': payment.reference,
            'status': fail_status,
        }

    return {
        'ok': True,
        'action': 'pending',
        'reference': payment.reference,
        'status': status or payment.status,
    }

def _signup_amount(plan, duration_months, currency, validated_data):
    amount = get_plan_amount(plan, duration_months, currency)
    # Tarif early adopter (100k) uniquement si places restantes + promo demandée
    if plan == PLAN_CLASSIC and duration_months == 12:
        from .pricing import REFERRAL_ANNUAL_PRICE, early_adopter_slots
        want_promo = (
            validated_data.get('early_promo') is True
            or validated_data.get('plan_id') == 'classic_12_promo'
        )
        if want_promo and early_adopter_slots()['available']:
            amount = REFERRAL_ANNUAL_PRICE
    return amount


def _checkout_payload(payment, pending, resumed=False):
    return {
        'authorization_url': payment.authorization_url,
        'reference': payment.reference,
        'amount': payment.amount,
        'currency': payment.currency,
        'plan': payment.plan,
        'duration_months': payment.duration_months,
        'pending_id': pending.id,
        # True si un checkout existant a été repris (retry réseau / même
        # e-mail) → l'UI affiche « paiement déjà en cours, repris ».
        'resumed': resumed,
    }


def _supersede_pending_registration(pending):
    """Marque une inscription + paiements encore ouverts comme périmés."""
    now = timezone.now()
    pending.status = 'expired'
    pending.save(update_fields=['status', 'updated_at'])
    SubscriptionPayment.objects.filter(
        pending_registration=pending, status='pending',
    ).update(status='canceled', updated_at=now)


def _remote_payment_still_processable(payment):
    """
    True si NotchPay considère encore le paiement comme pending.
    False si expiré / introuvable / échoué → il faut ré-initialiser.
    En cas d'erreur réseau : on garde le checkout local (True).
    """
    candidates = []
    if payment.notch_transaction:
        candidates.append(payment.notch_transaction)
    if payment.reference and payment.reference not in candidates:
        candidates.append(payment.reference)
    if not candidates:
        return False

    saw_hard_miss = False
    saw_network = False
    for ref in candidates:
        try:
            remote = retrieve_payment(ref)
        except NotchPayError as exc:
            if exc.status_code in (404, 403):
                saw_hard_miss = True
                continue
            # DNS / timeout / etc. — ne pas invalider le checkout local
            saw_network = True
            logger.warning(
                '[NotchPay] retrieve avant reprise échoué (%s): %s',
                ref, exc,
            )
            continue
        status = (_payment_status_from_payload(remote) or '').strip().lower()
        if status in COMPLETE_STATUSES or status in FAILURE_STATUSES:
            return False
        if status == 'expired':
            return False
        return True

    if saw_hard_miss and not saw_network:
        return False
    # Réseau HS ou indéterminé → conserver le pending local
    return True


def _reinitialize_notch_payment(payment):
    """Crée une nouvelle intention NotchPay pour un paiement local encore pending."""
    pending = payment.pending_registration
    school = payment.school
    if payment.purpose == 'signup' and pending is not None:
        email = pending.email or ''
        phone = pending.phone or ''
        name = pending.contact_name or pending.school_name
        description = (
            f'EduCore — {payment.plan} {payment.duration_months}m — '
            f'{pending.school_name}'
        )
    elif school is not None:
        email = school.email or ''
        phone = school.phone or ''
        name = school.name
        description = (
            f'EduCore renouvellement — {payment.plan} '
            f'{payment.duration_months}m — {school.name}'
        )
    else:
        raise NotchPayError('Impossible de relancer ce paiement.')

    # Nouvelle référence marchand pour éviter les collisions NotchPay
    new_reference = _make_reference(
        'signup' if payment.purpose == 'signup' else 'renew',
    )
    try:
        np = initialize_payment(
            amount=payment.amount,
            currency=payment.currency,
            customer=_customer_payload(email=email, phone=phone, name=name),
            email=email or None,
            phone=phone or None,
            description=description,
            reference=new_reference,
            callback=_callback_url(),
        )
    except NotchPayError:
        raise

    auth_url = (
        np.get('authorization_url')
        or (np.get('data') or {}).get('authorization_url')
        or ''
    )
    payment.reference = new_reference
    payment.authorization_url = str(auth_url)[:500]
    payment.notch_transaction = _notch_transaction_id(np)
    payment.raw_payload = np
    payment.status = 'pending'
    payment.save(update_fields=[
        'reference', 'authorization_url', 'notch_transaction',
        'raw_payload', 'status', 'updated_at',
    ])
    logger.info(
        '[NotchPay] Paiement ré-initialisé | old expired → ref=%s | trx=%s',
        payment.reference, payment.notch_transaction,
    )
    return payment


def _suggest_cm_channel(phone_digits):
    """Heuristique Cameroun : 69x / 655-659 → Orange, sinon MTN."""
    national = phone_digits
    if national.startswith('237') and len(national) >= 12:
        national = national[3:]
    if national.startswith('0') and len(national) == 10:
        national = national[1:]
    if len(national) < 2:
        return None
    prefix2 = national[:2]
    prefix3 = national[:3]
    if prefix2 == '69' or prefix3 in {'655', '656', '657', '658', '659'}:
        return 'cm.orange'
    if prefix2 == '67' or prefix3 in {
        '650', '651', '652', '653', '654', '680', '681', '682', '683', '684',
    }:
        return 'cm.mtn'
    return None


def _try_resume_signup_checkout(email, plan, duration_months, currency, amount, validated_data):
    """
    Si une inscription pending existe déjà pour cet e-mail :
    - reprend le checkout si NotchPay le considère encore pending ;
    - sinon invalide l'ancienne et laisse créer un nouveau checkout.
    """
    if not email:
        return None

    existing = (
        PendingRegistration.objects
        .filter(
            email__iexact=email, status='pending',
            expires_at__gt=timezone.now(),
        )
        .order_by('-created_at')
        .first()
    )
    if existing is None:
        return None

    payment = (
        existing.payments
        .filter(status='pending')
        .order_by('-created_at')
        .first()
    )
    same_checkout = (
        payment is not None
        and payment.plan == plan
        and payment.duration_months == duration_months
        and payment.currency == currency
        and payment.amount == amount
    )
    if same_checkout and _remote_payment_still_processable(payment):
        existing.school_name = validated_data['school_name'].strip()
        existing.contact_name = (validated_data.get('contact_name') or '').strip()
        existing.phone = (validated_data.get('phone') or '').strip()
        existing.city = (validated_data.get('city') or '').strip()
        existing.country = (validated_data.get('country') or '').strip()
        existing.username = (validated_data.get('username') or '').strip()
        existing.password_hash = make_password(validated_data['password'])
        existing.referral_code = (
            validated_data.get('referral_code') or ''
        ).strip().upper()
        existing.save(update_fields=[
            'school_name', 'contact_name', 'phone', 'city', 'country',
            'username', 'password_hash', 'referral_code', 'updated_at',
        ])
        logger.info(
            '[NotchPay] Reprise checkout inscription | email=%s | ref=%s',
            email, payment.reference,
        )
        return _checkout_payload(payment, existing, resumed=True)

    logger.info(
        '[NotchPay] Remplacement inscription pending | email=%s | pending_id=%s',
        email, existing.id,
    )
    _supersede_pending_registration(existing)
    return None


def create_signup_checkout(validated_data):
    """
    Crée PendingRegistration + SubscriptionPayment et initialise NotchPay.
    Ne crée pas l'école.
    """
    if not is_configured():
        raise NotchPayError('Paiement indisponible : configurez NOTCHPAY_PUBLIC_KEY.')

    plan, duration_months = _resolve_plan_duration(
        validated_data.get('plan', PLAN_CLASSIC),
        validated_data.get('duration_months', 1),
        for_signup=True,
    )
    if plan == PLAN_SANDBOX and not sandbox_plan_enabled():
        raise ValueError('Le plan test 100 FCFA est indisponible hors mode debug.')

    currency = normalize_currency(validated_data.get('currency', 'XAF'))
    email = (validated_data.get('email') or '').strip().lower()
    phone = (validated_data.get('phone') or '').strip()
    username = (validated_data.get('username') or '').strip()
    school_name = validated_data['school_name'].strip()

    if email and CustomUser.objects.filter(email__iexact=email).exists():
        raise ValueError('Un compte existe déjà avec cet e-mail.')

    if username and CustomUser.objects.filter(username=username).exists():
        raise ValueError(f'Le nom d\'utilisateur « {username} » est déjà pris.')

    amount = _signup_amount(plan, duration_months, currency, validated_data)

    resumed = _try_resume_signup_checkout(
        email, plan, duration_months, currency, amount, validated_data,
    )
    if resumed is not None:
        return resumed

    now = timezone.now()

    pending = PendingRegistration.objects.create(
        school_name=school_name,
        contact_name=(validated_data.get('contact_name') or '').strip(),
        email=email,
        phone=phone,
        city=(validated_data.get('city') or '').strip(),
        country=(validated_data.get('country') or '').strip(),
        username=username,
        password_hash=make_password(validated_data['password']),
        plan=plan,
        duration_months=duration_months,
        currency=currency,
        referral_code=(validated_data.get('referral_code') or '').strip().upper(),
        status='pending',
        expires_at=now + timedelta(hours=PENDING_TTL_HOURS),
    )

    reference = _make_reference('signup')
    payment = SubscriptionPayment.objects.create(
        purpose='signup',
        pending_registration=pending,
        plan=plan,
        duration_months=duration_months,
        currency=currency,
        amount=amount,
        reference=reference,
        status='pending',
    )

    customer = _customer_payload(
        email=email,
        phone=phone,
        name=pending.contact_name or school_name,
    )
    try:
        np = initialize_payment(
            amount=amount,
            currency=currency,
            customer=customer,
            email=email or None,
            phone=phone or None,
            description=f'EduCore — {plan} {duration_months}m — {school_name}',
            reference=reference,
            callback=_callback_url(),
        )
    except NotchPayError:
        payment.status = 'failed'
        payment.save(update_fields=['status', 'updated_at'])
        pending.status = 'failed'
        pending.save(update_fields=['status', 'updated_at'])
        raise

    auth_url = (
        np.get('authorization_url')
        or (np.get('data') or {}).get('authorization_url')
        or ''
    )
    payment.authorization_url = str(auth_url)[:500]
    payment.notch_transaction = _notch_transaction_id(np)
    payment.raw_payload = np
    payment.save(update_fields=[
        'authorization_url', 'notch_transaction', 'raw_payload', 'updated_at',
    ])

    if not payment.authorization_url:
        logger.warning(
            '[NotchPay] Pas d\'URL Collect — Direct Charge uniquement | ref=%s',
            reference,
        )

    return _checkout_payload(payment, pending)


def process_pending_payment(*, reference, channel, phone):
    """
    Déclenche le prompt Mobile Money sur un paiement signup/renewal encore pending.
    L'école / renouvellement est appliqué ensuite via webhook ou verify.
    """
    if not is_configured():
        raise NotchPayError('Paiement indisponible : configurez NOTCHPAY_PUBLIC_KEY.')

    ref = (reference or '').strip()
    ch = (channel or '').strip().lower()
    number = _normalize_cm_momo_phone(phone)

    if not ref:
        raise ValueError('Référence de paiement manquante.')
    if ch not in MOBILE_MONEY_CHANNELS:
        raise ValueError('Opérateur invalide. Choisissez MTN ou Orange Money.')
    if len(number) < 11:
        raise ValueError('Numéro Mobile Money invalide.')

    suggested = _suggest_cm_channel(number)
    if suggested and suggested != ch and ch != 'cm.mobile':
        op_label = 'Orange Money' if suggested == 'cm.orange' else 'MTN MoMo'
        raise ValueError(
            f'Ce numéro semble être {op_label}. '
            f'Sélectionnez {op_label} puis réessayez.'
        )

    payment = SubscriptionPayment.objects.filter(reference=ref).first()
    if payment is None:
        raise ValueError('Paiement introuvable.')
    if payment.status != 'pending':
        raise ValueError(
            f'Ce paiement n\'est plus en attente (statut : {payment.status}).'
        )

    # Idempotence Direct Charge : si un prompt a déjà été envoyé il y a moins
    # de 90 s pour cette référence, on NE relance PAS le prompt Mobile Money
    # (un second prompt = risque de double confirmation = double débit) —
    # on réaffiche l'état courant.
    from django.utils.dateparse import parse_datetime

    dc = (payment.raw_payload or {}).get('direct_charge') or {}
    sent_at = parse_datetime(dc.get('sent_at') or '')
    if sent_at and dc.get('channel') and timezone.now() - sent_at < timedelta(seconds=90):
        logger.info(
            '[NotchPay] Direct Charge rejoué <90s — pas de re-prompt | ref=%s',
            payment.reference,
        )
        return {
            'ok': True,
            'reference': payment.reference,
            'status': payment.status,
            'channel': dc.get('channel'),
            'message': 'Demande déjà envoyée. Confirmez le paiement sur votre téléphone.',
            'resent': False,
        }

    if not _remote_payment_still_processable(payment):
        logger.info(
            '[NotchPay] Paiement distant mort — ré-init avant Direct Charge | ref=%s',
            payment.reference,
        )
        payment = _reinitialize_notch_payment(payment)

    np_ref = payment.notch_transaction or payment.reference
    try:
        payload = process_payment(
            reference=np_ref, channel=ch, phone=number,
        )
    except NotchPayError as exc:
        # Tentative de récupération si NotchPay ne trouve plus la trx
        low = str(exc).lower()
        if exc.status_code in (404, 403) or 'not found' in low or 'expired' in low:
            logger.info(
                '[NotchPay] process échoué (%s) — ré-init | ref=%s',
                exc, payment.reference,
            )
            payment = _reinitialize_notch_payment(payment)
            payload = process_payment(
                reference=payment.notch_transaction or payment.reference,
                channel=ch,
                phone=number,
            )
        else:
            raise

    merged = dict(payment.raw_payload or {})
    merged['direct_charge'] = {
        'channel': ch,
        'phone': number,
        'sent_at': timezone.now().isoformat(),
        'response': payload,
    }
    payment.raw_payload = merged
    trx_id = _notch_transaction_id(payload)
    fields = ['raw_payload', 'updated_at']
    if trx_id and trx_id != payment.notch_transaction:
        payment.notch_transaction = trx_id
        fields.append('notch_transaction')
    payment.save(update_fields=fields)

    logger.info(
        '[NotchPay] Direct Charge lancé | ref=%s | channel=%s',
        payment.reference, ch,
    )

    msg = (
        (payload.get('message') if isinstance(payload, dict) else '')
        or 'Demande envoyée. Confirmez le paiement sur votre téléphone.'
    )

    return {
        'ok': True,
        'reference': payment.reference,
        'status': payment.status,
        'channel': ch,
        'message': msg,
    }


def _renewal_checkout_payload(payment, resumed=False):
    """Payload normalisé d'un checkout de renouvellement (créé ou repris)."""
    return {
        'authorization_url': payment.authorization_url,
        'reference': payment.reference,
        'amount': payment.amount,
        'currency': payment.currency,
        'plan': payment.plan,
        'duration_months': payment.duration_months,
        # True si une intention existante a été reprise (retry réseau avec
        # la même clé d'idempotence) → l'UI affiche « paiement repris ».
        'resumed': resumed,
    }


def _resume_renewal_payment(payment, *, plan, duration_months, currency, amount):
    """
    Reprend une intention de paiement existante (même clé d'idempotence)
    au lieu d'en créer une nouvelle — un retry réseau ne duplique pas le
    débit : c'est la MÊME référence qui est rejouée.
    """
    if payment.status == 'complete':
        return {
            'already_complete': True,
            'reference': payment.reference,
            'status': 'complete',
        }

    # L'école peut avoir changé d'offre entre deux essais : on met à jour
    # l'intention (nouveau plan / prix) sur la MÊME ligne.
    payment.plan = plan
    payment.duration_months = duration_months
    payment.currency = currency
    payment.amount = amount

    if payment.status != 'pending' or not _remote_payment_still_processable(payment):
        logger.info(
            '[NotchPay] Reprise checkout renewal — ré-init distant | ref=%s | status=%s',
            payment.reference, payment.status,
        )
        payment = _reinitialize_notch_payment(payment)

    payment.save(update_fields=[
        'plan', 'duration_months', 'currency', 'amount', 'updated_at',
    ])
    return _renewal_checkout_payload(payment, resumed=True)


def create_renewal_checkout(
    *, school, plan, duration_months=1, currency='XAF', idempotency_key=None,
):
    """
    Crée — ou REPEND via la clé d'idempotence — une intention de paiement
    de renouvellement. Un client qui relance après une perte de réseau avec
    la même clé retombe sur la même référence : pas de double débit.
    """
    from django.db import IntegrityError

    if not is_configured():
        raise NotchPayError('Paiement indisponible : configurez NOTCHPAY_PUBLIC_KEY.')

    sub = getattr(school, 'subscription', None)
    if not sub:
        raise ValueError('Aucun abonnement trouvé.')

    plan, duration_months = _resolve_plan_duration(plan, duration_months)

    available = sub.get_available_plans()
    key = f'classic_{duration_months}'
    if key not in available:
        raise ValueError(f"Plan '{plan}' / durée {duration_months} invalide.")
    if not available[key]['available']:
        raise ValueError(
            f"Plan non disponible : {available[key].get('note') or available[key].get('reason') or ''}"
        )

    currency = normalize_currency(currency)
    # Utiliser le prix du plan disponible (inclut promo parrainage 100k annuel)
    amount = available[key]['price']
    idem_key = (idempotency_key or '').strip()[:100]

    if idem_key:
        existing = (
            SubscriptionPayment.objects
            .filter(idempotency_key=idem_key, purpose='renewal', school=school)
            .order_by('-created_at')
            .first()
        )
        if existing is not None:
            return _resume_renewal_payment(
                existing, plan=plan, duration_months=duration_months,
                currency=currency, amount=amount,
            )

    reference = _make_reference('renew')

    try:
        payment = SubscriptionPayment.objects.create(
            purpose='renewal',
            school=school,
            plan=plan,
            duration_months=duration_months,
            currency=currency,
            amount=amount,
            reference=reference,
            status='pending',
            idempotency_key=idem_key,
        )
    except IntegrityError:
        # Course concurrente : une autre requête a déjà créé cette clé.
        existing = SubscriptionPayment.objects.get(idempotency_key=idem_key)
        logger.warning(
            '[NotchPay] Course sur clé d\'idempotence — reprise | ref=%s',
            existing.reference,
        )
        return _resume_renewal_payment(
            existing, plan=plan, duration_months=duration_months,
            currency=currency, amount=amount,
        )

    admin_membership = school.memberships.filter(
        role='admin', is_active=True,
    ).select_related('user').first()
    user = admin_membership.user if admin_membership else None
    email = (user.email if user else school.email) or ''
    phone = (user.phone if user else school.phone) or ''
    name = (
        (user.get_full_name() if user else '') or school.name
    )

    try:
        np = initialize_payment(
            amount=amount,
            currency=currency,
            customer=_customer_payload(email=email, phone=phone, name=name),
            email=email or None,
            phone=phone or None,
            description=f'EduCore renouvellement — {plan} {duration_months}m — {school.name}',
            reference=reference,
            callback=_callback_url(),
        )
    except NotchPayError:
        payment.status = 'failed'
        payment.save(update_fields=['status', 'updated_at'])
        raise

    auth_url = (
        np.get('authorization_url')
        or (np.get('data') or {}).get('authorization_url')
        or ''
    )
    payment.authorization_url = str(auth_url)[:500]
    payment.notch_transaction = _notch_transaction_id(np)
    payment.raw_payload = np
    payment.save(update_fields=[
        'authorization_url', 'notch_transaction', 'raw_payload', 'updated_at',
    ])

    if not payment.authorization_url:
        raise NotchPayError('NotchPay n\'a pas renvoyé d\'URL de paiement.')

    return {
        'authorization_url': payment.authorization_url,
        'reference': reference,
        'amount': amount,
        'currency': currency,
        'plan': plan,
        'duration_months': duration_months,
    }


def _find_payment(event_data):
    ref = (
        event_data.get('reference')
        or event_data.get('trxref')
        or event_data.get('merchant_reference')
        or ''
    )
    trx = str(
        event_data.get('id')
        or event_data.get('transaction')
        or event_data.get('reference')
        or ''
    )
    payment = None
    if ref:
        payment = SubscriptionPayment.objects.filter(reference=ref).first()
    if payment is None and trx:
        payment = SubscriptionPayment.objects.filter(notch_transaction=trx).first()
        if payment is None:
            payment = SubscriptionPayment.objects.filter(reference=trx).first()
    return payment


@transaction.atomic
def fulfill_payment(payment, event_payload=None):
    """Applique un paiement complete (idempotent)."""
    payment = SubscriptionPayment.objects.select_for_update().get(pk=payment.pk)

    if payment.status == 'complete' and payment.processed_at:
        return {'already_processed': True, 'payment': payment}

    if event_payload is not None:
        payment.raw_payload = event_payload

    if payment.purpose == 'signup':
        result = _fulfill_signup(payment)
    elif payment.purpose == 'renewal':
        result = _fulfill_renewal(payment)
    else:
        raise ValueError(f'Purpose inconnu : {payment.purpose}')

    payment.status = 'complete'
    payment.processed_at = timezone.now()
    payment.save(update_fields=['status', 'processed_at', 'raw_payload', 'school', 'updated_at'])
    return result


def _fulfill_signup(payment):
    pending = payment.pending_registration
    if pending is None:
        raise ValueError('PendingRegistration manquant pour ce paiement.')

    pending = PendingRegistration.objects.select_for_update().get(pk=pending.pk)

    if pending.status == 'completed' and pending.created_school_id:
        payment.school_id = pending.created_school_id
        return {
            'already_processed': True,
            'school': pending.created_school,
            'payment': payment,
        }

    if pending.is_expired and pending.status == 'pending':
        pending.status = 'expired'
        pending.save(update_fields=['status', 'updated_at'])
        raise ValueError('Inscription expirée.')

    xaf_amount = get_plan_amount(pending.plan, pending.duration_months)
    result = provision_school_with_admin(
        school_name=pending.school_name,
        contact_name=pending.contact_name,
        email=pending.email,
        phone=pending.phone,
        city=pending.city,
        country=pending.country,
        plan=pending.plan,
        duration_months=pending.duration_months,
        referral_code=pending.referral_code,
        username=pending.username or None,
        password_hash=pending.password_hash,
        activate_subscription=True,
        amount_paid=xaf_amount,
        notes=(
            f'Paiement NotchPay {payment.reference} — '
            f'{payment.amount} {payment.currency} '
            f'({pending.duration_months} mois, {xaf_amount} FCFA).'
        ),
    )
    school = result['school']

    pending.status = 'completed'
    pending.created_school = school
    pending.save(update_fields=['status', 'created_school', 'updated_at'])
    payment.school = school

    logger.info(
        '[NotchPay] École créée après paiement : %s | ref=%s',
        school.name, payment.reference,
    )

    try:
        from core.email import send_school_welcome_email
        send_school_welcome_email(
            school=school,
            user=result['user'],
            payment_reference=payment.reference,
        )
    except Exception:
        logger.exception(
            '[NotchPay] Échec mail bienvenue pour %s (école créée)',
            school.name,
        )

    return {
        'already_processed': False,
        'school': school,
        'user': result['user'],
        'payment': payment,
    }


def _fulfill_renewal(payment):
    school = payment.school
    if school is None:
        raise ValueError('École manquante pour le renouvellement.')

    sub = getattr(school, 'subscription', None)
    if not sub:
        raise ValueError('Aucun abonnement trouvé.')

    # Montant réellement encaissé (promo parrainage / early = 100k, sinon grille)
    xaf_amount = int(payment.amount)
    renew_result = sub.renew(
        plan=payment.plan,
        duration_months=payment.duration_months,
        payment_amount=xaf_amount,
    )
    sub.notes = (
        f'{sub.notes}\nRenouvellement NotchPay {payment.reference} — '
        f'{payment.amount} {payment.currency}.'
    ).strip()
    sub.save(update_fields=['notes', 'updated_at'])

    logger.info(
        '[NotchPay] Renouvellement #%s | %s | ref=%s',
        sub.renewal_count, school.name, payment.reference,
    )
    return {
        'already_processed': False,
        'school': school,
        'renew': renew_result,
        'payment': payment,
    }


def mark_payment_failed(payment, status='failed', event_payload=None):
    payment = SubscriptionPayment.objects.select_for_update().get(pk=payment.pk)
    if payment.status == 'complete':
        return payment
    payment.status = status
    if event_payload is not None:
        payment.raw_payload = event_payload
    payment.save(update_fields=['status', 'raw_payload', 'updated_at'])
    if payment.purpose == 'signup' and payment.pending_registration_id:
        PendingRegistration.objects.filter(
            pk=payment.pending_registration_id, status='pending',
        ).update(status='failed', updated_at=timezone.now())
    return payment


def handle_webhook_event(event):
    """
    Traite un événement webhook NotchPay.
    Ne provisionne JAMAIS sur la foi du seul type d'événement :
    on re-vérifie toujours le statut via GET /payments/{ref}.
    """
    event_type = event.get('type') or event.get('event') or ''
    data = event.get('data') or event.get('transaction') or event

    if isinstance(data, str):
        data = {'reference': data}

    payment = _find_payment(data if isinstance(data, dict) else {})
    if payment is None:
        root_ref = event.get('reference') or event.get('trxref')
        if root_ref:
            payment = SubscriptionPayment.objects.filter(reference=root_ref).first()

    if payment is None:
        logger.warning('[NotchPay] Webhook sans paiement local : %s', event_type)
        return {'ok': False, 'error': 'payment_not_found'}

    if payment.status == 'complete' and payment.processed_at:
        return {
            'ok': True,
            'action': 'fulfilled',
            'already_processed': True,
            'reference': payment.reference,
            'status': 'complete',
            'school_id': payment.school_id,
        }

    # Toujours confirmer auprès de l'API avant de créer une école
    if is_configured():
        try:
            remote_status, remote = fetch_remote_payment_status(payment)
            logger.info(
                '[NotchPay] Webhook %s | ref=%s | remote_status=%s',
                event_type or 'unknown', payment.reference, remote_status or '—',
            )
            return apply_confirmed_remote_status(
                payment, remote_status, remote_payload=remote,
            )
        except NotchPayError as exc:
            logger.warning(
                '[NotchPay] Verify remote failed after webhook %s (%s): %s',
                event_type, payment.reference, exc,
            )
            # Sans confirmation API : on peut marquer un échec explicite,
            # mais JAMAIS provisionner.
            status_from_data = ''
            if isinstance(data, dict):
                status_from_data = _payment_status_from_payload(data)
            is_failed = event_type in (
                'payment.failed', 'payment.canceled', 'payment.cancelled',
                'payment.expired', 'payment.abandoned', 'payment.rejected',
            ) or status_from_data in FAILURE_STATUSES
            if is_failed:
                fail_status = 'expired' if 'expired' in (event_type or status_from_data) else 'failed'
                if 'cancel' in (event_type or status_from_data):
                    fail_status = 'canceled'
                with transaction.atomic():
                    mark_payment_failed(payment, status=fail_status, event_payload=event)
                return {
                    'ok': True,
                    'action': 'failed',
                    'reference': payment.reference,
                    'status': fail_status,
                }
            return {
                'ok': False,
                'error': 'remote_verify_failed',
                'reference': payment.reference,
                'type': event_type,
            }

    logger.warning(
        '[NotchPay] Webhook ignoré (API non configurée), pas de provision : %s',
        payment.reference,
    )
    return {
        'ok': False,
        'error': 'notchpay_not_configured',
        'reference': payment.reference,
        'type': event_type,
    }


def verify_local_payment(reference):
    """Statut local (+ sync NotchPay si encore pending)."""
    payment = SubscriptionPayment.objects.select_related(
        'school', 'pending_registration', 'pending_registration__created_school',
    ).filter(reference=reference).first()
    if payment is None:
        return None

    if payment.status == 'pending' and is_configured():
        try:
            remote_status, remote = fetch_remote_payment_status(payment)
            apply_confirmed_remote_status(
                payment, remote_status, remote_payload=remote,
            )
            payment.refresh_from_db()
        except NotchPayError as exc:
            logger.warning('[NotchPay] verify remote failed: %s', exc)

    school = payment.school
    if school is None and payment.pending_registration_id:
        school = payment.pending_registration.created_school

    # Public verify: minimal payload (no admin_username / excess PII)
    return {
        'reference': payment.reference,
        'status': payment.status,
        'purpose': payment.purpose,
        'plan': payment.plan,
        'amount': payment.amount,
        'currency': payment.currency,
        'school': (
            {'id': school.id, 'name': school.name}
            if school else None
        ),
        'processed_at': payment.processed_at.isoformat() if payment.processed_at else None,
    }
