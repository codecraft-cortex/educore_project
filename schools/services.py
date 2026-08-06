"""
EduCore – Provisioning école + admin créateur
"""
import logging
import re
import unicodedata

from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import CustomUser, UserSchool
from .models import School, Subscription, Referral
from .pricing import (
    PLAN_CLASSIC,
    PLAN_SANDBOX,
    add_months,
    get_plan_amount,
    resolve_plan_alias,
)

logger = logging.getLogger('educore')


def _unique_subdomain(name):
    base = slugify(name)[:40] or 'ecole'
    candidate = base
    n = 2
    while School.objects.filter(subdomain=candidate).exists():
        candidate = f'{base}-{n}'
        n += 1
    return candidate


def _username_from_contact(email, contact_name, school_name):
    if email and '@' in email:
        base = re.sub(r'[^a-zA-Z0-9._]', '', email.split('@')[0].lower())[:24]
    else:
        raw = contact_name or school_name or 'admin'
        raw = unicodedata.normalize('NFKD', raw).encode('ascii', 'ignore').decode()
        base = re.sub(r'[^a-zA-Z0-9._]', '', raw.lower().replace(' ', '.'))[:24] or 'admin'
    candidate = base
    n = 2
    while CustomUser.objects.filter(username=candidate).exists():
        candidate = f'{base}{n}'
        n += 1
    return candidate


def split_contact_name(contact_name):
    parts = (contact_name or '').strip().split(None, 1)
    if not parts:
        return '', ''
    if len(parts) == 1:
        return parts[0], ''
    return parts[0], parts[1]


def _normalize_plan_duration(plan, duration_months):
    from .pricing import normalize_duration

    plan, months = resolve_plan_alias(plan, duration_months)
    if plan not in dict(Subscription.PLAN_CHOICES):
        plan = PLAN_CLASSIC
    months = normalize_duration(months or 1, plan)
    return plan, months


@transaction.atomic
def provision_school_with_admin(
    *,
    school_name,
    contact_name='',
    email='',
    phone='',
    city='',
    country='',
    plan=PLAN_CLASSIC,
    duration_months=1,
    referral_code='',
    username=None,
    password=None,
    password_hash=None,
    activate_subscription=False,
    duration_days=None,
    notes='',
    amount_paid=0,
):
    """
    Crée une école et affilie le créateur en tant qu'admin (UserSchool.role=admin).
    Fournir `password` (clair) ou `password_hash` (déjà hashé Django).
    """
    plan, duration_months = _normalize_plan_duration(plan, duration_months)

    email = (email or '').strip().lower()
    phone = (phone or '').strip()
    if not email and not phone:
        raise ValueError("E-mail ou téléphone requis.")

    if email and CustomUser.objects.filter(email__iexact=email).exists():
        raise ValueError("Un compte existe déjà avec cet e-mail.")

    username = (username or '').strip() or _username_from_contact(email, contact_name, school_name)
    if CustomUser.objects.filter(username=username).exists():
        raise ValueError(f"Le nom d'utilisateur « {username} » est déjà pris.")

    if not password_hash and not password:
        raise ValueError("Mot de passe requis pour le compte administrateur.")
    if password and not password_hash:
        validate_password(password)

    school = School.objects.create(
        name=school_name.strip(),
        subdomain=_unique_subdomain(school_name),
        city=(city or '').strip(),
        country=(country or '').strip(),
        phone=phone,
        email=email,
        is_active=True,
    )

    code = (referral_code or '').strip().upper()
    if code:
        ok, msg = Referral.apply_referral(code, school)
        if not ok:
            logger.warning("[Register] Parrainage ignoré : %s", msg)

    now = timezone.now()
    bonus_months = 0
    if activate_subscription:
        # Pas de mois offerts sur le plan test 100 FCFA
        if plan != PLAN_SANDBOX:
            bonus_months = Subscription.BONUS_FREE_MONTHS
        total_months = duration_months + bonus_months
        if duration_days is not None:
            from datetime import timedelta
            end_date = now + timedelta(days=duration_days)
        else:
            end_date = add_months(now, total_months)
        school.has_used_trial = True
        school.save(update_fields=['has_used_trial', 'updated_at'])
        paid = amount_paid or get_plan_amount(plan, duration_months)
    else:
        end_date = now
        paid = amount_paid

    Subscription.objects.create(
        school=school,
        plan=plan,
        duration_months=duration_months,
        start_date=now,
        end_date=end_date,
        is_active=activate_subscription,
        amount_paid=paid,
        is_first_payment=not activate_subscription,
        loyalty_active=False,
        notes=notes or (
            'Inscription publique — en attente de paiement / activation.'
            if not activate_subscription
            else (
                'Inscription publique — abonnement activé'
                + (f' (+{bonus_months} mois offerts).' if bonus_months else '.')
            )
        ),
    )

    first_name, last_name = split_contact_name(contact_name)
    user = CustomUser(
        username=username,
        email=email,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role='readonly',
        is_verified=False,
    )
    if password_hash:
        user.password = password_hash
    else:
        user.set_password(password)
    user.save()

    membership = UserSchool.objects.create(
        user=user,
        school=school,
        role='admin',
        is_active=True,
    )

    logger.info(
        "[Register] École créée : %s | admin=%s (UserSchool.role=admin)",
        school.name, user.username,
    )

    return {
        'school': school,
        'user': user,
        'membership': membership,
        'subscription_active': activate_subscription,
    }
