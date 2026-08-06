"""
EduCore – Services Dashboard & Statistiques
Indicateurs par rôle, graphiques, alertes
"""
import logging
from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum, Count, Avg, Q
from django.db.models.functions import TruncMonth, TruncWeek

from schools.academic_year import resolve_current_year

logger = logging.getLogger('educore')


# ─────────────────────────────────────────────
# Dashboard Admin
# ─────────────────────────────────────────────
def get_admin_dashboard(school):
    """
    Indicateurs complets pour le rôle admin/directeur.
    """
    now        = timezone.now()
    today      = now.date()
    this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    annee      = resolve_current_year(school)

    from students.models import Student, Classe, Bulletin
    from finances.models import Transaction, FeeType
    from attendance.models import Attendance

    # ── Élèves ────────────────────────────────
    total_students  = Student.objects.for_school(school).filter(is_active=True).count()
    nouveaux_mois   = Student.objects.for_school(school).filter(
        is_active=True, created_at__gte=this_month
    ).count()
    repartition_sexe = Student.objects.for_school(school).filter(
        is_active=True
    ).values('sexe').annotate(count=Count('id'))

    # ── Finances ──────────────────────────────
    tx_qs = Transaction.objects.for_school(school).confirmed_payments()

    total_encaisse      = tx_qs.aggregate(t=Sum('amount'))['t'] or 0
    encaisse_ce_mois    = tx_qs.filter(created_at__gte=this_month).aggregate(t=Sum('amount'))['t'] or 0
    nb_transactions     = tx_qs.count()
    nb_transactions_mois = tx_qs.filter(created_at__gte=this_month).count()

    # Encaissements par mois (12 derniers mois)
    encaissements_mois = list(
        tx_qs.filter(created_at__gte=now - timedelta(days=365))
        .annotate(mois=TruncMonth('created_at'))
        .values('mois')
        .annotate(total=Sum('amount'), count=Count('id'))
        .order_by('mois')
    )

    # Encaissements par type de frais
    par_type_frais = list(
        tx_qs.values('fee_type__name')
        .annotate(total=Sum('amount'), count=Count('id'))
        .order_by('-total')[:10]
    )

    # ── Présences du jour ─────────────────────
    try:
        presences_today = Attendance.objects.for_school(school).filter(date=today)
        present_today   = presences_today.filter(status='present').count()
        absent_today    = presences_today.filter(status='absent').count()
        retard_today    = presences_today.filter(status='late').count()
        taux_presence   = round(present_today / max(total_students, 1) * 100, 1)
    except Exception:
        present_today = absent_today = retard_today = taux_presence = 0

    # ── Créances (élèves avec solde négatif) ──
    # Calcul simplifié : total attendu - total encaissé
    # (à affiner selon les types de frais configurés)
    creances_data = _get_creances(school, tx_qs, total_students)

    # ── Abonnement ────────────────────────────
    sub_info = _get_subscription_alert(school)

    # ── Classes ───────────────────────────────
    total_classes = Classe.objects.for_school(school).filter(is_active=True).count()

    repartition_classes = list(
        Student.objects.for_school(school)
        .filter(is_active=True, classe__isnull=False)
        .values('classe__niveau__nom', 'classe__niveau__ordre')
        .annotate(value=Count('id'))
        .order_by('classe__niveau__ordre')
    )
    repartition_classes = [
        {
            'name': item['classe__niveau__nom'] or 'Autres',
            'value': item['value'],
        }
        for item in repartition_classes
    ]

    from accounts.models import UserSchool
    total_profs = UserSchool.objects.filter(
        school=school, is_active=True, role='teacher', user__is_active=True,
    ).count()

    progress = school.referral_progress
    return {
        "role": "admin",
        "school": school.name,
        "annee_scolaire": annee,
        "generated_at": now.isoformat(),

        "referral": {
            "code": progress and school.referral_code,
            "progress": progress,
            "has_bonus": school.has_referral_bonus,
            "eligible_promo": school.eligible_for_promo_annual,
            "can_claim": progress.get("ready_to_claim", False),
            "can_enjoy": school.has_referral_bonus or progress.get("ready_to_claim", False),
        },

        "eleves": {
            "total":           total_students,
            "nouveaux_ce_mois": nouveaux_mois,
            "total_classes":   total_classes,
            "repartition_sexe": {
                item['sexe']: item['count'] for item in repartition_sexe
            },
            "repartition_classes": repartition_classes,
        },

        "professeurs": {
            "total": total_profs,
        },

        "finances": {
            "total_encaisse":       float(total_encaisse),
            "encaisse_ce_mois":     float(encaisse_ce_mois),
            "nb_transactions":      nb_transactions,
            "nb_transactions_mois": nb_transactions_mois,
            "encaissements_par_mois": [
                {
                    "mois":  item['mois'].strftime('%Y-%m'),
                    "total": float(item['total']),
                    "count": item['count'],
                }
                for item in encaissements_mois
            ],
            "par_type_frais": [
                {
                    "type":  item['fee_type__name'],
                    "total": float(item['total']),
                    "count": item['count'],
                }
                for item in par_type_frais
            ],
        },

        "presences": {
            "date":          today.isoformat(),
            "present":       present_today,
            "absent":        absent_today,
            "retard":        retard_today,
            "taux_presence": taux_presence,
        },

        "creances":     creances_data,
        "abonnement":   sub_info,
        "alertes":      _get_alertes(school, sub_info, creances_data),
    }


# ─────────────────────────────────────────────
# Dashboard Comptable
# ─────────────────────────────────────────────
def get_accountant_dashboard(school):
    """
    Indicateurs financiers détaillés pour le comptable.
    """
    now        = timezone.now()
    this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    from finances.models import Transaction, FeeType

    tx_qs = Transaction.objects.for_school(school).confirmed_payments()

    # Transactions récentes (paiements nets — hors REVERSAL)
    recentes = list(
        tx_qs.select_related('student', 'fee_type', 'recorded_by')
        .order_by('-created_at')[:10]
        .values(
            'id', 'receipt_number', 'amount',
            'student__nom', 'student__prenom',
            'fee_type__name', 'payment_method',
            'created_at', 'status',
        )
    )

    # Transactions annulées ce mois
    annulees_mois = Transaction.objects.for_school(school).filter(
        status='cancelled', created_at__gte=this_month
    ).count()

    # Encaissements par semaine (8 dernières semaines)
    par_semaine = list(
        tx_qs.filter(created_at__gte=now - timedelta(weeks=8))
        .annotate(semaine=TruncWeek('created_at'))
        .values('semaine')
        .annotate(total=Sum('amount'), count=Count('id'))
        .order_by('semaine')
    )

    # Types de frais actifs
    types_actifs = list(
        FeeType.objects.for_school(school)
        .filter(is_active=True)
        .values('id', 'name', 'amount')
        .annotate(
            nb_paiements=Count(
                'transactions',
                filter=Q(
                    transactions__status='confirmed',
                    transactions__tx_type=Transaction.TX_TYPE_PAYMENT,
                ),
            ),
            total_encaisse=Sum(
                'transactions__amount',
                filter=Q(
                    transactions__status='confirmed',
                    transactions__tx_type=Transaction.TX_TYPE_PAYMENT,
                ),
            ),
        )
        .order_by('-total_encaisse')
    )

    encaisse_mois  = tx_qs.filter(created_at__gte=this_month).aggregate(t=Sum('amount'))['t'] or 0
    encaisse_total = tx_qs.aggregate(t=Sum('amount'))['t'] or 0

    return {
        "role": "accountant",
        "school": school.name,
        "generated_at": now.isoformat(),

        "resume": {
            "total_encaisse":    float(encaisse_total),
            "encaisse_ce_mois":  float(encaisse_mois),
            "nb_transactions":   tx_qs.count(),
            "annulees_ce_mois":  annulees_mois,
        },

        "transactions_recentes": [
            {
                **item,
                "amount":     float(item['amount']),
                "created_at": item['created_at'].isoformat(),
            }
            for item in recentes
        ],

        "encaissements_par_semaine": [
            {
                "semaine": item['semaine'].strftime('%Y-%m-%d'),
                "total":   float(item['total']),
                "count":   item['count'],
            }
            for item in par_semaine
        ],

        "types_frais": [
            {
                "id":            item['id'],
                "name":          item['name'],
                "montant_unitaire": float(item['amount']),
                "nb_paiements":  item['nb_paiements'],
                "total_encaisse": float(item['total_encaisse'] or 0),
            }
            for item in types_actifs
        ],
    }


# ─────────────────────────────────────────────
# Dashboard Enseignant
# ─────────────────────────────────────────────
def get_teacher_dashboard(school, user):
    """
    Indicateurs pour l'enseignant : ses classes, présences, notes.
    """
    now   = timezone.now()
    today = now.date()

    from students.models import Classe, Student, Note, Matiere
    from attendance.models import Attendance, AttendanceSession

    # Matières enseignées (FK legacy ou co-enseignants M2M)
    mes_matieres = Matiere.objects.for_school(school).filter(
        is_active=True,
    ).filter(
        Q(enseignant=user) | Q(enseignants=user)
    ).select_related('classe').distinct()

    # Classes de cet enseignant uniquement : titulaire OU classe d'une matière qu'il enseigne
    classe_ids_matieres = mes_matieres.values_list('classe_id', flat=True)
    mes_classes = (
        Classe.objects.for_school(school)
        .filter(is_active=True)
        .filter(Q(titulaire=user) | Q(id__in=classe_ids_matieres))
        .annotate(nb_eleves=Count('students'))
        .distinct()
    )

    # Présences aujourd'hui pour ses classes
    presences_aujourd_hui = []
    for classe in mes_classes:
        session = AttendanceSession.objects.for_school(school).filter(
            classe=classe, date=today
        ).first()
        presences_aujourd_hui.append({
            "classe":       classe.nom,
            "classe_id":    classe.id,
            "nb_eleves":    classe.nb_eleves,
            "appel_fait":   session.is_complete if session else False,
            "taux_presence": session.taux_presence if session else None,
        })

    # Notes récentes saisies par cet enseignant
    notes_recentes = list(
        Note.objects.for_school(school)
        .filter(saisie_par=user)
        .select_related('student', 'matiere', 'periode')
        .order_by('-created_at')[:5]
        .values(
            'student__nom', 'student__prenom',
            'matiere__nom', 'note', 'note_max',
            'periode__nom', 'created_at',
        )
    )

    return {
        "role": "teacher",
        "school": school.name,
        "generated_at": now.isoformat(),

        "mes_classes": [
            {
                "id":       c.id,
                "nom":      c.nom,
                "nb_eleves": c.nb_eleves,
            }
            for c in mes_classes
        ],

        "mes_matieres": [
            {
                "id":      m.id,
                "nom":     m.nom,
                "classe":  m.classe.nom,
                "coefficient": float(m.coefficient),
            }
            for m in mes_matieres
        ],

        "presences_aujourd_hui": presences_aujourd_hui,

        "notes_recentes": [
            {
                **item,
                "note":       float(item['note']),
                "note_max":   float(item['note_max']),
                "created_at": item['created_at'].isoformat(),
            }
            for item in notes_recentes
        ],
    }


# ─────────────────────────────────────────────
# Helpers privés
# ─────────────────────────────────────────────
def _get_creances(school, tx_qs_confirmed, total_students):
    """Calcule les créances (élèves n'ayant pas payé tous leurs frais)."""
    from students.models import Student
    from finances.models import FeeType

    # Total des frais non récurrents attendus
    frais_obligatoires = FeeType.objects.for_school(school).filter(
        is_active=True, is_recurring=False
    ).aggregate(total=Sum('amount'))['total'] or 0

    # Élèves avec au moins un paiement
    eleves_ayant_paye = tx_qs_confirmed.values('student').distinct().count()
    eleves_sans_paiement = max(0, total_students - eleves_ayant_paye)

    # Somme des montants encaissés par élève
    par_eleve = list(
        tx_qs_confirmed
        .values('student__nom', 'student__prenom', 'student__matricule')
        .annotate(total_paye=Sum('amount'))
        .order_by('total_paye')[:5]  # Les 5 plus mauvais payeurs
    )

    return {
        "eleves_sans_paiement": eleves_sans_paiement,
        "frais_obligatoires_unitaire": float(frais_obligatoires),
        "total_creances_estimees": float(frais_obligatoires * eleves_sans_paiement),
        "mauvais_payeurs": [
            {
                "nom":       f"{item['student__nom']} {item['student__prenom']}",
                "matricule": item['student__matricule'],
                "total_paye": float(item['total_paye']),
            }
            for item in par_eleve
        ],
    }


def _get_subscription_alert(school):
    """Infos d'alerte sur l'abonnement."""
    sub = getattr(school, 'subscription', None)
    if not sub:
        return {"status": "none", "message": "Aucun abonnement"}

    if sub.is_currently_active:
        status = "active"
        urgent = sub.days_remaining <= 7
    elif sub.is_in_grace_period:
        status = "grace"
        urgent = True
    else:
        status = "expired"
        urgent = True

    return {
        "status":          status,
        "plan":            sub.plan,
        "end_date":        sub.end_date.isoformat(),
        "days_remaining":  sub.days_remaining,
        "grace_days_left": sub.grace_days_remaining,
        "urgent":          urgent,
        "renewal_price":   sub.get_available_plans(),
    }


def _get_alertes(school, sub_info, creances_data):
    """Génère la liste des alertes prioritaires (+ notifications in-app)."""
    from django.db.models import Q
    from django.utils import timezone
    from schools.models import SchoolNotification

    alertes = []

    # Alerte abonnement
    if sub_info['status'] == 'expired':
        alertes.append({
            "type":     "danger",
            "code":     "SUBSCRIPTION_EXPIRED",
            "title":    "Abonnement expiré",
            "message":  "Votre abonnement a expiré. Renouvelez immédiatement.",
            "priority": 1,
        })
    elif sub_info['status'] == 'grace':
        alertes.append({
            "type":     "warning",
            "code":     "SUBSCRIPTION_GRACE",
            "title":    f"Abonnement — Période de grâce ({sub_info['grace_days_left']} j)",
            "message":  "Pensez à renouveler votre abonnement.",
            "priority": 2,
        })
    elif sub_info.get('urgent'):
        alertes.append({
            "type":     "warning",
            "code":     "SUBSCRIPTION_EXPIRING",
            "title":    f"Abonnement expire dans {sub_info['days_remaining']} jour(s)",
            "message":  "Pensez à renouveler votre abonnement.",
            "priority": 3,
        })

    # Alerte créances
    if creances_data['eleves_sans_paiement'] > 0:
        alertes.append({
            "type":     "info",
            "code":     "UNPAID_STUDENTS",
            "title":    f"{creances_data['eleves_sans_paiement']} élève(s) sans paiement",
            "message":  f"Créances estimées : {creances_data['total_creances_estimees']:,.0f} FCFA".replace(',', ' '),
            "priority": 4,
        })

    # Notifications in-app (rappels superadmin, etc.)
    now = timezone.now()
    for n in SchoolNotification.objects.filter(
        school=school,
        is_read=False,
    ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))[:20]:
        alertes.append({
            "type":     n.type,
            "code":     n.code,
            "title":    n.title,
            "message":  n.message,
            "priority": n.priority,
            "id":       n.id,
            "source":   "notification",
        })

    return sorted(alertes, key=lambda x: x['priority'])


# ─────────────────────────────────────────────
# Statistiques avancées (graphiques)
# ─────────────────────────────────────────────
def get_finance_chart_data(school, periode='month', annees=1):
    """
    Données pour les graphiques d'encaissements.
    periode : 'week' | 'month'
    """
    from finances.models import Transaction

    now   = timezone.now()
    since = now - timedelta(days=365 * annees)

    tx_qs = (
        Transaction.objects.for_school(school)
        .confirmed_payments()
        .filter(created_at__gte=since)
    )

    if periode == 'week':
        data = list(
            tx_qs.annotate(period=TruncWeek('created_at'))
            .values('period')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('period')
        )
        fmt = '%Y-%m-%d'
    else:
        data = list(
            tx_qs.annotate(period=TruncMonth('created_at'))
            .values('period')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('period')
        )
        fmt = '%Y-%m'

    # Données par type de frais pour graphique empilé
    par_type = list(
        tx_qs.values('fee_type__name')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )

    return {
        "periode":    periode,
        "depuis":     since.isoformat(),
        "series": [
            {
                "label": item['period'].strftime(fmt),
                "total": float(item['total']),
                "count": item['count'],
            }
            for item in data
        ],
        "par_type_frais": [
            {"label": item['fee_type__name'], "total": float(item['total'])}
            for item in par_type
        ],
        "total_periode": float(tx_qs.aggregate(t=Sum('amount'))['t'] or 0),
    }


def get_attendance_stats(school, classe_id=None, date_from=None, date_to=None):
    """Statistiques de présence par classe et par période."""
    from attendance.models import Attendance
    from students.models import Classe

    now      = timezone.now()
    date_from = date_from or (now - timedelta(days=30)).date()
    date_to   = date_to or now.date()

    qs = Attendance.objects.for_school(school).filter(
        date__gte=date_from, date__lte=date_to
    )

    if classe_id:
        qs = qs.filter(classe_id=classe_id)

    total        = qs.count()
    present      = qs.filter(status='present').count()
    absent       = qs.filter(status='absent').count()
    late         = qs.filter(status='late').count()
    excused      = qs.filter(status='excused').count()
    taux_presence = round(present / max(total, 1) * 100, 1)

    # Par classe
    par_classe = list(
        qs.values('classe__nom')
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status='present')),
            absent=Count('id', filter=Q(status='absent')),
        )
        .order_by('classe__nom')
    )

    return {
        "periode":       {"de": str(date_from), "a": str(date_to)},
        "global":        {"total": total, "present": present, "absent": absent, "late": late, "excused": excused, "taux_presence": taux_presence},
        "par_classe": [
            {
                "classe":  item['classe__nom'],
                "total":   item['total'],
                "present": item['present'],
                "absent":  item['absent'],
                "taux":    round(item['present'] / max(item['total'], 1) * 100, 1),
            }
            for item in par_classe
        ],
    }
