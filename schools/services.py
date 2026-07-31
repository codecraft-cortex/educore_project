"""
EduCore – Provisioning école + admin créateur
"""
import logging
import re
import unicodedata
from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import CustomUser, UserSchool
from .models import School, Subscription, Referral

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


@transaction.atomic
def provision_school_with_admin(
    *,
    school_name,
    contact_name='',
    email='',
    phone='',
    city='',
    country='',
    plan='monthly_classic',
    referral_code='',
    username=None,
    password=None,
    activate_subscription=False,
    duration_days=None,
    notes='',
):
    """
    Crée une école et affilie le créateur en tant qu'admin (UserSchool.role=admin).
    Le rôle pourra ensuite être modifié depuis le dashboard école.
    """
    if plan not in dict(Subscription.PLAN_CHOICES):
        plan = 'monthly_classic'

    if plan == 'annual_promo':
        early_count = School.objects.filter(is_early_adopter=True).count()
        if early_count >= 20:
            raise ValueError(
                "Les places early adopter pour le plan promotionnel sont épuisées."
            )

    email = (email or '').strip().lower()
    phone = (phone or '').strip()
    if not email and not phone:
        raise ValueError("E-mail ou téléphone requis.")

    if email and CustomUser.objects.filter(email__iexact=email).exists():
        raise ValueError("Un compte existe déjà avec cet e-mail.")

    username = (username or '').strip() or _username_from_contact(email, contact_name, school_name)
    if CustomUser.objects.filter(username=username).exists():
        raise ValueError(f"Le nom d'utilisateur « {username} » est déjà pris.")

    if not password:
        raise ValueError("Mot de passe requis pour le compte administrateur.")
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
    days = duration_days
    if days is None:
        days = Subscription.DURATIONS.get(plan, 30)
        if activate_subscription:
            days += Subscription.BONUS_FREE_DAYS

    Subscription.objects.create(
        school=school,
        plan=plan,
        start_date=now,
        end_date=now + timedelta(days=days) if activate_subscription else now,
        is_active=activate_subscription,
        amount_paid=0,
        is_first_payment=True,
        notes=notes or (
            'Inscription publique — en attente de paiement / activation.'
            if not activate_subscription
            else 'Inscription publique — abonnement activé.'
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
