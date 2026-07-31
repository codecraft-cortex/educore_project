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
    subs = Subscription.objects.all()

    mrr = subs.filter(
        is_active=True,
        end_date__gte=now,
        plan__in=('monthly_classic', 'monthly_loyalty')
    ).aggregate(t=Sum('amount_paid'))['t'] or 0

    arr = subs.filter(
        is_active=True,
        end_date__gte=now,
        plan__in=('annual_standard', 'annual_promo')
    ).aggregate(t=Sum('amount_paid'))['t'] or 0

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

    # ── Plans ─────────────────────────────────
    par_plan = list(
        subs.filter(is_active=True, end_date__gte=now)
        .values('plan')
        .annotate(count=Count('id'), total=Sum('amount_paid'))
        .order_by('-count')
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
                "plan":  item['plan'],
                "count": item['count'],
                "total": float(item['total']),
            }
            for item in par_plan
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
def activate_subscription_manually(school, plan, duration_days, activated_by, notes=''):
    """
    Activation manuelle d'un abonnement par le super admin.
    Utile en phase 1 avant intégration CinetPay.
    """
    from schools.models import Subscription

    now     = timezone.now()
    sub, created = Subscription.objects.get_or_create(
        school=school,
        defaults={
            'plan':     plan,
            'end_date': now + timedelta(days=duration_days),
            'is_active': True,
        }
    )

    if not created:
        # Mettre à jour l'abonnement existant
        if sub.is_currently_active:
            # Prolonger depuis la fin actuelle
            sub.end_date = sub.end_date + timedelta(days=duration_days)
        else:
            # Réactiver depuis maintenant
            sub.end_date = now + timedelta(days=duration_days)
        sub.plan      = plan
        sub.is_active = True

    sub.notes = f"{notes} [Activé manuellement par {activated_by.username} le {now.strftime('%d/%m/%Y')}]"
    sub.save()

    logger.info(
        f"[SuperAdmin] Abonnement activé manuellement : {school.name} | "
        f"plan={plan} | durée={duration_days}j | par={activated_by.username}"
    )

    return {
        "school":       school.name,
        "plan":         plan,
        "end_date":     sub.end_date.isoformat(),
        "duration_days": duration_days,
        "created":      created,
        "message":      f"Abonnement {plan} activé jusqu'au {sub.end_date.strftime('%d/%m/%Y')}",
    }


# ─────────────────────────────────────────────
# Backups
# ─────────────────────────────────────────────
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
    backup_dir = getattr(settings, 'BACKUP_DIR', '/tmp/educore_backups')
    os.makedirs(backup_dir, exist_ok=True)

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

    if not shutil.which('pg_dump'):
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

    cmd = [
        'pg_dump',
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
    from django.conf import settings

    backup_dir = getattr(settings, 'BACKUP_DIR', '/tmp/educore_backups')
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
