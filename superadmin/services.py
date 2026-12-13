"""
EduCore – Services Super Admin Central
Statistiques agrégées, gestion globale des écoles
"""
import logging
from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum, Count, Q, Avg
from django.db.models.functions import TruncMonth

logger = logging.getLogger('educore')


# ─────────────────────────────────────────────
# Statistiques globales (vue EduCore entière)
# ─────────────────────────────────────────────
def get_global_stats():
    """
    Statistiques agrégées sur toutes les écoles clientes.
    Réservé au super_admin EduCore.
    """
    from schools.models import School, Subscription, Referral
    from students.models import Student
    from finances.models import Transaction

    now        = timezone.now()
    this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # ── Écoles ────────────────────────────────
    total_schools   = School.objects.filter(is_active=True).count()
    ecoles_actives  = School.objects.filter(
        is_active=True,
        subscription__is_active=True,
        subscription__end_date__gte=now
    ).count()
    ecoles_grace    = School.objects.filter(
        is_active=True,
        subscription__end_date__lt=now,
        subscription__end_date__gte=now - timedelta(days=7)
    ).count()
    ecoles_expirees = total_schools - ecoles_actives - ecoles_grace
    nouvelles_mois  = School.objects.filter(created_at__gte=this_month).count()

    # ── Revenus ───────────────────────────────
    from decimal import Decimal
    from schools.pricing import CLASSIC_PRICES, REFERRAL_ANNUAL_PRICE, SANDBOX_PRICE

    subs = Subscription.objects.all()
    active_subs = list(
        subs.filter(is_active=True, end_date__gte=now).only(
            'plan', 'duration_months', 'amount_paid',
        )
    )

    # MRR = somme des montants proratisés mensuellement (pack N mois → amount/N)
    mrr = Decimal('0')
    for s in active_subs:
        months = max(int(s.duration_months or 1), 1)
        paid = Decimal(s.amount_paid or 0)
        mrr += paid / months
    arr = mrr * 12

    revenu_total = subs.aggregate(t=Sum('amount_paid'))['t'] or 0
    revenu_mois  = subs.filter(
        last_renewed_at__gte=this_month
    ).aggregate(t=Sum('amount_paid'))['t'] or 0

    # Revenus par mois (12 derniers mois)
    revenus_par_mois = list(
        subs.filter(last_renewed_at__isnull=False)
        .annotate(mois=TruncMonth('last_renewed_at'))
        .values('mois')
        .annotate(total=Sum('amount_paid'), count=Count('id'))
        .order_by('mois')
    )

    # ── Plans par offre (durée + montant) ─────
    def _fmt_fcfa(amount):
        return f'{int(amount):,} FCFA'.replace(',', ' ')

    OFFER_LABELS = {
        (months, price): (
            f'Classique annuel — {_fmt_fcfa(price)}'
            if months == 12
            else f'Classique {months} mois — {_fmt_fcfa(price)}'
        )
        for months, price in CLASSIC_PRICES.items()
    }
    OFFER_LABELS[(12, REFERRAL_ANNUAL_PRICE)] = f'Bonus annuel — {_fmt_fcfa(REFERRAL_ANNUAL_PRICE)}'
    OFFER_LABELS[(1, SANDBOX_PRICE)] = f'Sandbox — {_fmt_fcfa(SANDBOX_PRICE)}'

    offer_buckets = {}
    for s in active_subs:
        months = int(s.duration_months or 1)
        amount = int(Decimal(s.amount_paid or 0))
        key = (months, amount)
        label = OFFER_LABELS.get(key)
        if not label:
            if s.plan == 'sandbox':
                label = f'Sandbox — {amount} FCFA'
            else:
                label = f'Classique {months} mois — {amount:,} FCFA'.replace(',', ' ')
        bucket = offer_buckets.setdefault(label, {'label': label, 'count': 0, 'total': Decimal('0'), 'duration_months': months, 'amount': amount})
        bucket['count'] += 1
        bucket['total'] += Decimal(s.amount_paid or 0)

    plans_list = sorted(
        offer_buckets.values(),
        key=lambda x: (-x['count'], x['duration_months'], x['amount']),
    )

    # ── Élèves ────────────────────────────────
    total_students = Student.objects.filter(is_active=True).count()

    # ── Parrainage ────────────────────────────
    total_referrals = Referral.objects.filter(is_valid=True).count()
    ecoles_bonus    = School.objects.filter(has_referral_bonus=True).count()
    early_adopters  = School.objects.filter(is_early_adopter=True).count()

    # ── Alertes admin ─────────────────────────
    alertes = []

    # Écoles dont l'abonnement expire dans 3 jours
    expirant_bientot = School.objects.filter(
        is_active=True,
        subscription__end_date__gte=now,
        subscription__end_date__lte=now + timedelta(days=3),
    ).count()
    if expirant_bientot:
        alertes.append({
            "type": "warning",
            "message": f"{expirant_bientot} école(s) avec abonnement expirant dans 3 jours",
        })

    return {
        "generated_at": now.isoformat(),

        "ecoles": {
            "total":          total_schools,
            "actives":        ecoles_actives,
            "en_grace":       ecoles_grace,
            "expirees":       max(0, ecoles_expirees),
            "nouvelles_mois": nouvelles_mois,
            "early_adopters": early_adopters,
        },

        "revenus": {
            "mrr":            float(mrr),
            "arr":            float(arr),
            "total":          float(revenu_total),
            "ce_mois":        float(revenu_mois),
            "par_mois": [
                {
                    "mois":  item['mois'].strftime('%Y-%m'),
                    "total": float(item['total']),
                    "count": item['count'],
                }
                for item in revenus_par_mois
            ],
        },

        "plans": [
            {
                "plan":  item['label'],
                "label": item['label'],
                "count": item['count'],
                "total": float(item['total']),
                "duration_months": item['duration_months'],
                "amount": item['amount'],
            }
            for item in plans_list
        ],

        "eleves": {
            "total": total_students,
            "moyenne_par_ecole": round(total_students / max(total_schools, 1), 1),
        },

        "parrainage": {
            "total_parrainages": total_referrals,
            "ecoles_avec_bonus": ecoles_bonus,
            "slots_promo_restants": max(0, 20 - early_adopters),
        },

        "alertes": alertes,
    }


# ─────────────────────────────────────────────
# Liste des écoles avec détails
# ─────────────────────────────────────────────
def get_schools_list(search=None, status=None, plan=None, page=1, page_size=20):
    """Liste paginée des écoles avec leurs infos d'abonnement."""
    from schools.models import School

    qs = School.objects.select_related('subscription', 'referred_by').order_by('-created_at')

    if search:
        qs = qs.filter(
            Q(name__icontains=search) |
            Q(subdomain__icontains=search) |
            Q(city__icontains=search)
        )

    now = timezone.now()
    if status == 'active':
        qs = qs.filter(subscription__end_date__gte=now, subscription__is_active=True)
    elif status == 'grace':
        qs = qs.filter(
            subscription__end_date__lt=now,
            subscription__end_date__gte=now - timedelta(days=7)
        )
    elif status == 'expired':
        qs = qs.filter(subscription__end_date__lt=now - timedelta(days=7))
    elif status == 'no_sub':
        qs = qs.filter(subscription__isnull=True)

    if plan:
        qs = qs.filter(subscription__plan=plan)

    total = qs.count()
    start = (page - 1) * page_size
    schools = qs[start:start + page_size]

    results = []
    for school in schools:
        sub = getattr(school, 'subscription', None)
        results.append({
            "id":              school.id,
            "name":            school.name,
            "subdomain":       school.subdomain,
            "city":            school.city,
            "email":           school.email,
            "phone":           school.phone,
            "is_active":       school.is_active,
            "education_system": school.education_system or '',
            "education_system_display": school.get_education_system_display() if school.education_system else '',
            "referral_code":   school.referral_code,
            "referral_count":  school.referral_count,
            "has_bonus":       school.has_referral_bonus,
            "is_early_adopter": school.is_early_adopter,
            "created_at":      school.created_at.isoformat(),
            "subscription": {
                "plan":           sub.plan if sub else None,
                "end_date":       sub.end_date.isoformat() if sub else None,
                "is_active":      sub.is_currently_active if sub else False,
                "is_in_grace":    sub.is_in_grace_period if sub else False,
                "is_expired":     sub.is_expired if sub else True,
                "days_remaining": sub.days_remaining if sub else 0,
                "amount_paid":    float(sub.amount_paid) if sub else 0,
                "renewal_count":  sub.renewal_count if sub else 0,
                "last_renewal_reminder_at": (
                    sub.last_renewal_reminder_at.isoformat()
                    if sub and sub.last_renewal_reminder_at else None
                ),
            } if sub else None,
        })

    return {
        "total":     total,
        "page":      page,
        "pages":     (total + page_size - 1) // page_size,
        "results":   results,
    }


# ─────────────────────────────────────────────
# Activation manuelle d'un abonnement
# ─────────────────────────────────────────────
def activate_subscription_manually(
    school, plan, duration_days=None, activated_by=None, notes='', duration_months=None,
):
    """
    Activation manuelle d'un abonnement par le super admin.
    Accepte plan classic (+ duration_months) ou alias historiques (loyalty→classic).
    """
    from schools.models import Subscription
    from schools.pricing import (
        PLAN_CLASSIC, add_months, normalize_duration, resolve_plan_alias,
    )

    plan, duration_months = resolve_plan_alias(plan, duration_months or 1)
    if plan != PLAN_CLASSIC:
        plan = PLAN_CLASSIC
    try:
        duration_months = normalize_duration(duration_months or 1, plan)
    except ValueError:
        duration_months = 1

    now = timezone.now()
    if duration_days is not None:
        delta_end = now + timedelta(days=duration_days)
    else:
        delta_end = add_months(now, duration_months)

    sub, created = Subscription.objects.get_or_create(
        school=school,
        defaults={
            'plan': plan,
            'duration_months': duration_months,
            'end_date': delta_end,
            'is_active': True,
        },
    )

    if not created:
        if duration_days is not None:
            if sub.is_currently_active:
                sub.end_date = sub.end_date + timedelta(days=duration_days)
            else:
                sub.end_date = now + timedelta(days=duration_days)
        else:
            base = sub.end_date if sub.is_currently_active else now
            sub.end_date = add_months(base, duration_months)
        sub.plan = plan
        sub.duration_months = duration_months
        sub.is_active = True

    who = getattr(activated_by, 'username', 'system')
    sub.notes = (
        f"{notes} [Activé manuellement par {who} "
        f"le {now.strftime('%d/%m/%Y')}]"
    )
    sub.save()

    logger.info(
        f"[SuperAdmin] Abonnement activé manuellement : {school.name} | "
        f"plan={plan} {duration_months}m | par={who}"
    )

    return {
        "school": school.name,
        "plan": plan,
        "duration_months": duration_months,
        "end_date": sub.end_date.isoformat(),
        "duration_days": duration_days or (duration_months * 30),
        "created": created,
        "message": (
            f"Abonnement {plan} ({duration_months} mois) actif "
            f"jusqu'au {sub.end_date.strftime('%d/%m/%Y')}"
        ),
    }


# ─────────────────────────────────────────────
# Backups
# ─────────────────────────────────────────────
def _resolve_backup_dir():
    """Retourne un répertoire de backup accessible en écriture (fallback sur BASE_DIR/backups)."""
    import os
    from django.conf import settings

    configured = getattr(settings, 'BACKUP_DIR', None)
    fallback = os.path.join(str(settings.BASE_DIR), 'backups')
    for candidate in (configured, fallback, '/tmp/educore_backups'):
        if not candidate:
            continue
        try:
            os.makedirs(candidate, exist_ok=True)
            if os.access(candidate, os.W_OK):
                return candidate
        except OSError:
            continue
    return fallback


def trigger_backup(backup_type='full'):
    """
    Déclenche une sauvegarde PostgreSQL via pg_dump.
    backup_type : 'full' | 'schools' | 'finances'

    Ne simule jamais un succès si pg_dump est absent ou échoue.
    """
    import os
    import shutil
    import subprocess
    from django.conf import settings

    now = timezone.now()
    timestamp = now.strftime('%Y%m%d_%H%M%S')
    backup_dir = _resolve_backup_dir()

    filename = f"educore_backup_{backup_type}_{timestamp}.sql"
    filepath = os.path.join(backup_dir, filename)

    db = settings.DATABASES['default']
    engine = db.get('ENGINE', '')
    if 'postgresql' not in engine and 'postgres' not in engine:
        return {
            "success": False,
            "filename": filename,
            "filepath": filepath,
            "size_bytes": 0,
            "timestamp": timestamp,
            "type": backup_type,
            "error": "Backup nécessite PostgreSQL (pg_dump). "
                     "La base courante n'est pas PostgreSQL.",
            "message": "Backup impossible sans PostgreSQL.",
        }

    # Cherche pg_dump dans le PATH, puis dans embedded_postgres / postgresql système
    extra_dirs = []
    try:
        import glob
        import embedded_postgres
        ep_bin = os.path.join(os.path.dirname(embedded_postgres.__file__), 'pginstall', 'bin')
        if os.path.isdir(ep_bin):
            extra_dirs.append(ep_bin)
    except Exception:
        pass
    try:
        import glob as _glob
        for d in sorted(_glob.glob('/usr/lib/postgresql/*/bin'), reverse=True):
            if os.path.isdir(d):
                extra_dirs.append(d)
    except Exception:
        pass

    base_path = os.environ.get('PATH', '')
    search_path = os.pathsep.join([p for p in [base_path, *extra_dirs] if p])
    pg_dump_bin = shutil.which('pg_dump', path=search_path)

    if not pg_dump_bin:
        return {
            "success": False,
            "filename": filename,
            "filepath": filepath,
            "size_bytes": 0,
            "timestamp": timestamp,
            "type": backup_type,
            "error": "pg_dump introuvable. Installez postgresql-client "
                     "sur le serveur avant de lancer un backup.",
            "message": "Backup échoué : pg_dump introuvable.",
        }

    env = os.environ.copy()
    env['PGPASSWORD'] = db.get('PASSWORD', '')
    pg_lib = os.path.join(os.path.dirname(os.path.dirname(pg_dump_bin)), 'lib')
    if os.path.isdir(pg_lib):
        existing_ld = env.get('LD_LIBRARY_PATH', '')
        env['LD_LIBRARY_PATH'] = f"{pg_lib}:{existing_ld}" if existing_ld else pg_lib

    cmd = [
        pg_dump_bin,
        '-h', db.get('HOST', 'localhost'),
        '-p', str(db.get('PORT', 5432)),
        '-U', db.get('USER', 'postgres'),
        '-d', db.get('NAME', 'educore_db'),
        '-f', filepath,
        '--no-password',
    ]

    if backup_type == 'finances':
        for table in ['finances_transaction', 'finances_feetype']:
            cmd += ['-t', table]
    elif backup_type == 'schools':
        for table in [
            'schools_school', 'schools_subscription',
            'schools_referral', 'accounts_customuser',
        ]:
            cmd += ['-t', table]

    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "filename": filename,
            "filepath": filepath,
            "size_bytes": 0,
            "timestamp": timestamp,
            "type": backup_type,
            "error": "Timeout — backup trop long",
            "message": "Backup échoué : timeout.",
        }

    success = result.returncode == 0 and os.path.exists(filepath) and os.path.getsize(filepath) > 0
    size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
    error = None if success else (result.stderr.strip() or result.stdout.strip() or 'pg_dump a échoué')

    if not success and os.path.exists(filepath) and size == 0:
        try:
            os.remove(filepath)
        except OSError:
            pass

    logger.info(
        f"[SuperAdmin] Backup {backup_type} : "
        f"{'OK' if success else 'ERREUR'} | {filename}"
    )

    payload = {
        "success": success,
        "filename": filename,
        "filepath": filepath if success else None,
        "size_bytes": size if success else 0,
        "timestamp": timestamp,
        "type": backup_type,
        "message": (
            f"Backup '{backup_type}' réussi : {filename}"
            if success
            else f"Backup '{backup_type}' échoué."
        ),
    }
    if error:
        payload['error'] = error
    return payload


def list_backups():
    """Liste les backups disponibles."""
    import os

    backup_dir = _resolve_backup_dir()
    if not os.path.exists(backup_dir):
        return []

    backups = []
    for f in sorted(os.listdir(backup_dir), reverse=True):
        if f.endswith('.sql'):
            fp = os.path.join(backup_dir, f)
            # Ignore empty / stub files from older simulated backups
            if os.path.getsize(fp) == 0:
                continue
            stat = os.stat(fp)
            backups.append({
                "filename": f,
                "size_bytes": stat.st_size,
                "created_at": timezone.datetime.fromtimestamp(
                    stat.st_mtime, tz=timezone.get_current_timezone()
                ).isoformat(),
            })
    return backups


# ─────────────────────────────────────────────
# Paiements d'abonnement plateforme (NotchPay)
# ─────────────────────────────────────────────

def _serialize_subscription_payment(payment):
    school = payment.school
    return {
        "id": payment.id,
        "reference": payment.reference,
        "purpose": payment.purpose,
        "purpose_display": payment.get_purpose_display(),
        "status": payment.status,
        "status_display": payment.get_status_display(),
        "plan": payment.plan,
        "duration_months": payment.duration_months,
        "currency": payment.currency,
        "amount": payment.amount,
        "notch_transaction": payment.notch_transaction or '',
        "processed_at": payment.processed_at.isoformat() if payment.processed_at else None,
        "created_at": payment.created_at.isoformat() if payment.created_at else None,
        "school": (
            {
                "id": school.id,
                "name": school.name,
                "subdomain": school.subdomain,
            }
            if school else None
        ),
    }


def get_platform_payments(search=None, school_id=None, status=None, page=1, page_size=50):
    """
    Liste paginée des intents/paiements NotchPay (inscription + renouvellement).
    Filtre optionnel par école, statut, ou recherche nom/référence.
    """
    from schools.models import SubscriptionPayment

    qs = (
        SubscriptionPayment.objects
        .select_related('school')
        .order_by('-created_at')
    )

    if school_id:
        qs = qs.filter(school_id=school_id)

    if status:
        qs = qs.filter(status=status)

    if search:
        qs = qs.filter(
            Q(reference__icontains=search)
            | Q(notch_transaction__icontains=search)
            | Q(school__name__icontains=search)
            | Q(school__subdomain__icontains=search)
        )

    total = qs.count()
    start = (page - 1) * page_size
    rows = qs[start:start + page_size]

    return {
        "total": total,
        "page": page,
        "pages": (total + page_size - 1) // page_size if page_size else 1,
        "results": [_serialize_subscription_payment(p) for p in rows],
    }


# ─────────────────────────────────────────────
# Rappels de renouvellement
# ─────────────────────────────────────────────

RENEWAL_REMINDER_DAYS = 7


def send_renewal_reminder(school, *, triggered_by=None, force=False):
    """
    Crée une notification in-app + envoie un e-mail de rappel de renouvellement.
    Retourne un dict {ok, message, emailed_to, notification_id}.
    """
    from schools.models import SchoolNotification, Subscription

    sub = getattr(school, 'subscription', None)
    if not sub:
        return {
            'ok': False,
            'message': "Cette école n'a pas d'abonnement.",
            'emailed_to': None,
            'notification_id': None,
        }

    days = sub.days_remaining
    if not force and days is not None and days > RENEWAL_REMINDER_DAYS:
        return {
            'ok': False,
            'message': f"L'abonnement expire dans {days} jour(s) (seuil : {RENEWAL_REMINDER_DAYS}).",
            'emailed_to': None,
            'notification_id': None,
        }

    end_label = sub.end_date.strftime('%d/%m/%Y') if sub.end_date else '—'
    days_txt = f" (dans {days} jour(s))" if days is not None else ''
    title = "Rappel de renouvellement EduCore"
    message = (
        f"Votre abonnement expire le {end_label}{days_txt}. "
        f"Renouvelez depuis Paramètres → Abonnement pour éviter une interruption "
        f"(période de grâce de {Subscription.GRACE_DAYS} jours après échéance)."
    )

    # Remplace les anciens rappels non lus pour éviter le spam
    SchoolNotification.objects.filter(
        school=school,
        code='RENEWAL_REMINDER',
        is_read=False,
    ).update(is_read=True)

    notif = SchoolNotification.objects.create(
        school=school,
        code='RENEWAL_REMINDER',
        type='warning',
        title=title,
        message=message,
        priority=2,
        created_by=triggered_by if getattr(triggered_by, 'pk', None) else None,
        expires_at=timezone.now() + timedelta(days=30),
    )

    recipients = []
    if school.email:
        recipients.append(school.email)
    for m in school.memberships.filter(
        is_active=True, role__in=['admin'],
    ).select_related('user'):
        if m.user.email and m.user.email not in recipients:
            recipients.append(m.user.email)

    emailed_to = None
    mail_note = ''
    if recipients:
        subject = f"[EduCore] Renouvellement — {school.name}"
        body = (
            f"Bonjour,\n\n"
            f"L'abonnement EduCore de l'établissement « {school.name} » "
            f"expire le {end_label}{days_txt}.\n\n"
            f"Merci de renouveler depuis votre espace école pour éviter une interruption de service "
            f"(période de grâce de {Subscription.GRACE_DAYS} jours après échéance).\n\n"
            f"— Équipe EduCore\n"
        )
        if triggered_by:
            body += f"\n(Rappel déclenché par {getattr(triggered_by, 'username', 'system')})\n"

        from core.email import send_transactional_email
        send_transactional_email(subject, body, recipients, fail_silently=False)
        emailed_to = recipients
        mail_note = f" E-mail envoyé à {', '.join(recipients)}."
    else:
        mail_note = " Aucun e-mail destinataire — notification in-app uniquement."

    sub.last_renewal_reminder_at = timezone.now()
    sub.save(update_fields=['last_renewal_reminder_at', 'updated_at'])

    return {
        'ok': True,
        'message': f"Rappel publié dans le tableau de bord de l'école.{mail_note}",
        'emailed_to': emailed_to,
        'notification_id': notif.id,
        'days_remaining': days,
    }


def send_due_renewal_reminders(*, within_days=RENEWAL_REMINDER_DAYS, min_hours_between=20):
    """
    Envoie automatiquement un rappel aux écoles dont l'abonnement
    expire dans `within_days` jours (et pas encore rappelées récemment).
    """
    from schools.models import School

    now = timezone.now()
    horizon = now + timedelta(days=within_days)
    cooldown = now - timedelta(hours=min_hours_between)

    qs = (
        School.objects.filter(is_active=True, subscription__isnull=False)
        .filter(subscription__is_active=True)
        .filter(subscription__end_date__gte=now, subscription__end_date__lte=horizon)
        .filter(
            Q(subscription__last_renewal_reminder_at__isnull=True)
            | Q(subscription__last_renewal_reminder_at__lt=cooldown)
        )
        .select_related('subscription')
        .prefetch_related('memberships__user')
    )

    sent = []
    skipped = []
    for school in qs:
        result = send_renewal_reminder(school, force=True)
        if result['ok']:
            sent.append({'school_id': school.id, 'name': school.name, **result})
        else:
            skipped.append({'school_id': school.id, 'name': school.name, **result})

    return {'sent': sent, 'skipped': skipped, 'count_sent': len(sent)}
