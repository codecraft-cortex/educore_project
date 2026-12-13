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

    # Agrégats coûteux (12 mois, par type) → cache versionné (invalidé
    # à chaque paiement via dashboard.cache_keys).
    from dashboard.cache_keys import FIN_TTL_SECONDS, fin_cache_key
    from django.core.cache import cache

    fin_key = fin_cache_key(school.pk, 'admin_fin')
    fin = cache.get(fin_key)
    if fin is None:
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
        fin = {
            'total_encaisse': str(total_encaisse),
            'encaisse_ce_mois': str(encaisse_ce_mois),
            'nb_transactions': nb_transactions,
            'nb_transactions_mois': nb_transactions_mois,
            'encaissements_mois': [
                {
                    'mois': item['mois'].strftime('%Y-%m'),
                    'total': str(item['total']),
                    'count': item['count'],
                }
                for item in encaissements_mois
            ],
            'par_type_frais': [
                {
                    'type': item['fee_type__name'] or '',
                    'total': str(item['total']),
                    'count': item['count'],
                }
                for item in par_type_frais
            ],
        }
        cache.set(fin_key, fin, FIN_TTL_SECONDS)

    total_encaisse = float(fin['total_encaisse'])
    encaisse_ce_mois = float(fin['encaisse_ce_mois'])
    nb_transactions = fin['nb_transactions']
    nb_transactions_mois = fin['nb_transactions_mois']
    encaissements_mois_payload = fin['encaissements_mois']
    par_type_frais_payload = fin['par_type_frais']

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
            "total_encaisse":       total_encaisse,
            "encaisse_ce_mois":     encaisse_ce_mois,
            "nb_transactions":      nb_transactions,
            "nb_transactions_mois": nb_transactions_mois,
            "encaissements_par_mois": encaissements_mois_payload,
            "par_type_frais": par_type_frais_payload,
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
    Agrégats cachés (versionnés) ; transactions récentes TOUJOURS live.
    """
    now        = timezone.now()
    this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    from finances.models import Transaction, FeeType
    from dashboard.cache_keys import FIN_TTL_SECONDS, fin_cache_key
    from django.core.cache import cache

    tx_qs = Transaction.objects.for_school(school).confirmed_payments()

    # Transactions récentes (paiements nets — hors REVERSAL) — live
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

    key = fin_cache_key(school.pk, 'accountant')
    cached = cache.get(key)
    if cached is None:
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

        cached = {
            'annulees_mois': annulees_mois,
            'par_semaine': [
                {
                    'semaine': item['semaine'].strftime('%Y-%m-%d'),
                    'total': str(item['total']),
                    'count': item['count'],
                }
                for item in par_semaine
            ],
            'types_frais': [
                {
                    'id': item['id'],
                    'name': item['name'],
                    'montant_unitaire': str(item['amount']),
                    'nb_paiements': item['nb_paiements'],
                    'total_encaisse': str(item['total_encaisse'] or 0),
                }
                for item in types_actifs
            ],
            'resume': {
                'total_encaisse': str(
                    tx_qs.aggregate(t=Sum('amount'))['t'] or 0
                ),
                'encaisse_ce_mois': str(
                    tx_qs.filter(created_at__gte=this_month)
                    .aggregate(t=Sum('amount'))['t'] or 0
                ),
                'nb_transactions': tx_qs.count(),
                'annulees_ce_mois': annulees_mois,
            },
        }
        cache.set(key, cached, FIN_TTL_SECONDS)

    resume = cached['resume']
    return {
        "role": "accountant",
        "school": school.name,
        "generated_at": now.isoformat(),

        "resume": {
            "total_encaisse":    float(resume['total_encaisse']),
            "encaisse_ce_mois":  float(resume['encaisse_ce_mois']),
            "nb_transactions":   resume['nb_transactions'],
            "annulees_ce_mois":  resume['annulees_ce_mois'] or cached['annulees_mois'],
        },

        "transactions_recentes": [
            {
                **item,
                "amount":     float(item['amount']),
                "created_at": item['created_at'].isoformat(),
            }
            for item in recentes
        ],

        "encaissements_par_semaine": cached['par_semaine'],

        "types_frais": [
            {
                "id":            item['id'],
                "name":          item['name'],
                "montant_unitaire": float(item['montant_unitaire']),
                "nb_paiements":  item['nb_paiements'],
                "total_encaisse": float(item['total_encaisse']),
            }
            for item in cached['types_frais']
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
    """Calcule les créances (élèves avec montant encore exigible : inscription + échéances).

    Le cœur (comptage + somme, coûteux : grille résolue par classe) est
    caché sous une clé versionnée invalidée à chaque paiement / changement
    de grille de frais (voir dashboard.cache_keys)."""
    from decimal import Decimal

    from students.models import Student
    from finances.models import FeeType
    from finances.services.pension import (
        core_payable_fees,
        student_payment_snapshots,
    )
    from dashboard.cache_keys import FIN_TTL_SECONDS, fin_cache_key
    from django.core.cache import cache

    frais_racines = list(
        FeeType.objects.for_school(school).filter(
            is_active=True, is_recurring=False, parent__isnull=True,
        )
    )
    frais_obligatoires = sum(
        (Decimal(str(f.amount or 0)) for f in frais_racines),
        Decimal('0'),
    )

    eleves_ayant_paye = tx_qs_confirmed.values('student').distinct().count()

    par_eleve = list(
        tx_qs_confirmed
        .values('student__nom', 'student__prenom', 'student__matricule')
        .annotate(total_paye=Sum('amount'))
        .order_by('total_paye')[:5]
    )

    cache_key = fin_cache_key(school.pk, 'creances')
    cached = cache.get(cache_key)
    if cached is None:
        students = list(
            Student.objects.for_school(school)
            .filter(is_active=True)
            .select_related('classe')
        )
        fees = core_payable_fees(school)
        snapshots = student_payment_snapshots(school, students, fees=fees)

        eleves_creanciers = 0
        total_creances = Decimal('0')
        for student in students:
            snap = snapshots[student.id]
            if snap['is_debtor']:
                eleves_creanciers += 1
                total_creances += Decimal(str(snap['currently_due_remaining'] or 0))
        cached = {
            'eleves_sans_paiement': eleves_creanciers,
            'total_creances_estimees': str(total_creances),
        }
        cache.set(cache_key, cached, FIN_TTL_SECONDS)

    eleves_sans_paiement = cached['eleves_sans_paiement']
    total_creances = Decimal(cached['total_creances_estimees'])

    return {
        "eleves_ayant_paye": eleves_ayant_paye,
        "eleves_sans_paiement": eleves_sans_paiement,
        "frais_obligatoires_unitaire": float(frais_obligatoires),
        "total_creances_estimees": float(total_creances),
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
    elif sub.is_expired:
        status = "expired"
        urgent = True
    else:
        # end_date futur mais flag is_active=False → pas « expiré »
        status = "none"
        urgent = False

    return {
        "status":          status,
        "plan":            sub.plan,
        "end_date":        sub.end_date.isoformat(),
        "days_remaining":  sub.days_remaining,
        "grace_days_left": sub.grace_days_remaining,
        "urgent":          urgent,
        "renewal_price":   sub.get_available_plans(),
    }


def _get_recent_activity(school, days=7, limit=12):
    """
    Journal des actions récentes de l'école : qui a fait quoi (saisie de
    notes, pointage de présence, encaissements, génération de bulletins).
    Retourne des items au format alerte (type info, source 'activity').
    """
    from datetime import timedelta

    from django.utils import timezone
    from django.db.models import Q

    from finances.models import Transaction
    from students.models import Bulletin, Note

    since = timezone.now() - timedelta(days=days)
    items = []

    def _user_name(d):
        full = f"{d.get('first_name') or ''} {d.get('last_name') or ''}".strip()
        return full or d.get('username') or '—'

    def _add(code, title, message, sort_key):
        items.append({
            "type": "info",
            "code": code,
            "title": title,
            "message": message,
            "priority": 6,
            "source": "activity",
            "sort_key": sort_key,
        })

    # ── Notes saisies (groupées par utilisateur × période) ─────────
    note_groups = {}
    for row in (
        Note.objects.for_school(school)
        .filter(created_at__gte=since)
        .select_related('saisie_par', 'periode')
        .order_by('-created_at')
    ):
        key = (row.saisie_par_id, row.periode_id)
        if key not in note_groups:
            note_groups[key] = {
                'user': _user_name({
                    'first_name': row.saisie_par.first_name,
                    'last_name': row.saisie_par.last_name,
                    'username': row.saisie_par.username,
                }),
                'periode': row.periode.nom,
                'count': 0,
                'last': row.created_at,
            }
        note_groups[key]['count'] += 1
    for g in list(note_groups.values())[:4]:
        _add(
            'ACTIVITY_NOTES',
            f"Notes saisies par {g['user']}",
            f"{g['count']} note(s) — {g['periode']}",
            g['last'],
        )

    # ── Appels de présence (sessions) ──────────────────────────────
    from attendance.models import AttendanceSession
    att_groups = {}
    for row in (
        AttendanceSession.objects.for_school(school)
        .filter(created_at__gte=since)
        .select_related('recorded_by', 'classe')
        .order_by('-created_at')
    ):
        key = row.recorded_by_id
        if key not in att_groups:
            att_groups[key] = {
                'user': _user_name({
                    'first_name': row.recorded_by.first_name,
                    'last_name': row.recorded_by.last_name,
                    'username': row.recorded_by.username,
                }),
                'classes': [],
                'count': 0,
                'last': row.created_at,
            }
        g = att_groups[key]
        g['count'] += 1
        if row.classe.nom not in g['classes'] and len(g['classes']) < 3:
            g['classes'].append(row.classe.nom)
    for g in list(att_groups.values())[:4]:
        classes_txt = ' — '.join(g['classes']) if g['classes'] else ''
        _add(
            'ACTIVITY_ATTENDANCE',
            f"Pointage de présence par {g['user']}",
            f"{g['count']} appel(s){' — ' + classes_txt if classes_txt else ''}",
            g['last'],
        )

    # ── Encaissements (transactions) ───────────────────────────────
    tx_groups = {}
    for row in (
        Transaction.objects.for_school(school)
        .filter(created_at__gte=since)
        .select_related('recorded_by')
        .order_by('-created_at')
    ):
        key = row.recorded_by_id
        if key not in tx_groups:
            tx_groups[key] = {
                'user': _user_name({
                    'first_name': row.recorded_by.first_name,
                    'last_name': row.recorded_by.last_name,
                    'username': row.recorded_by.username,
                }),
                'count': 0,
                'total': 0,
                'last': row.created_at,
            }
        g = tx_groups[key]
        g['count'] += 1
        g['total'] += float(row.amount or 0)
    for g in list(tx_groups.values())[:4]:
        _add(
            'ACTIVITY_PAYMENT',
            f"Encaissements par {g['user']}",
            f"{g['count']} paiement(s) — {g['total']:,.0f} FCFA".replace(',', ' '),
            g['last'],
        )

    # ── Bulletins générés (par période) ────────────────────────────
    bulletins = (
        Bulletin.objects.for_school(school)
        .filter(created_at__gte=since)
        .select_related('periode')
    )
    if bulletins.exists():
        last_b = bulletins.order_by('-created_at').first()
        per_names = []
        for b in bulletins.order_by('periode__nom').values('periode__nom').distinct()[:2]:
            per_names.append(b['periode__nom'])
        _add(
            'ACTIVITY_BULLETINS',
            'Bulletins générés',
            f"{bulletins.count()} bulletin(s) — {' & '.join(n for n in per_names if n)}",
            last_b.created_at,
        )

    # Plus récents d'abord, plafonné
    items.sort(key=lambda x: x.pop('sort_key'), reverse=True)
    return items[:limit]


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

    # Journal d'activité récente : qui a fait quoi (notes, présence,
    # encaissements, bulletins) — visibles même sans être « à lire ».
    alertes.extend(_get_recent_activity(school))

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


# ─────────────────────────────────────────────
# KPI enseignants (taux de réussite par matière)
# ─────────────────────────────────────────────
def _display_name(user):
    if not user:
        return ''
    full = f'{(user.first_name or "").strip()} {(user.last_name or "").strip()}'.strip()
    return full or user.username or f'#{user.pk}'


def _note_sur_20(note, note_max):
    try:
        n = float(note)
        mx = float(note_max) if note_max is not None else 20.0
    except (TypeError, ValueError):
        return None
    if mx <= 0:
        return None
    if mx == 20.0:
        return n
    return round(n * 20.0 / mx, 2)


def get_teacher_performance_kpis(
    school,
    periode_id=None,
    classe_id=None,
    annee_scolaire=None,
    limit=50,
    min_notes=1,
):
    """
    Classement pédagogique basé sur le taux de réussite des notes
    (note_sur_20 ≥ seuil_admission de l'école), par matière × classe.

    - Une matière peut avoir plusieurs enseignants → tous sont listés.
    - Un même enseignant peut apparaître plusieurs fois (autres matières / classes).
    - Le « meilleur enseignant » agrège ses matières (moyenne pondérée par n_notes).
    """
    from collections import defaultdict

    from students.models import Matiere, Note, PeriodeEvaluation

    annee = (annee_scolaire or '').strip() or resolve_current_year(school)
    try:
        seuil = float(getattr(school, 'seuil_admission', None) or 10)
    except (TypeError, ValueError):
        seuil = 10.0

    try:
        limit = max(1, min(int(limit or 50), 200))
    except (TypeError, ValueError):
        limit = 50
    try:
        min_notes = max(1, int(min_notes or 1))
    except (TypeError, ValueError):
        min_notes = 1

    periode = None
    notes_qs = (
        Note.objects.for_school(school)
        .select_related('matiere', 'matiere__classe', 'periode')
        .filter(matiere__is_active=True, matiere__classe__is_active=True)
    )

    if periode_id:
        periode = PeriodeEvaluation.objects.for_school(school).filter(pk=periode_id).first()
        if not periode:
            return {
                'success': False,
                'error': 'Période introuvable.',
            }
        notes_qs = notes_qs.filter(periode=periode)
        annee = periode.annee_scolaire or annee
    else:
        notes_qs = notes_qs.filter(periode__annee_scolaire=annee)

    if classe_id:
        notes_qs = notes_qs.filter(matiere__classe_id=classe_id)

    # Agrégation par matière
    stats_by_matiere = defaultdict(lambda: {
        'n_notes': 0,
        'n_reussis': 0,
        'somme': 0.0,
    })
    matiere_meta = {}

    for row in notes_qs.values(
        'matiere_id',
        'note',
        'note_max',
        'matiere__nom',
        'matiere__code',
        'matiere__classe_id',
        'matiere__classe__nom',
    ):
        mid = row['matiere_id']
        n20 = _note_sur_20(row['note'], row['note_max'])
        if n20 is None:
            continue
        bucket = stats_by_matiere[mid]
        bucket['n_notes'] += 1
        bucket['somme'] += n20
        if n20 >= seuil:
            bucket['n_reussis'] += 1
        if mid not in matiere_meta:
            matiere_meta[mid] = {
                'matiere_id': mid,
                'matiere_nom': row['matiere__nom'] or '',
                'matiere_code': row['matiere__code'] or '',
                'classe_id': row['matiere__classe_id'],
                'classe_nom': row['matiere__classe__nom'] or '',
            }

    matiere_ids = [
        mid for mid, st in stats_by_matiere.items() if st['n_notes'] >= min_notes
    ]
    if not matiere_ids:
        empty = {
            'success': True,
            'seuil_admission': seuil,
            'annee_scolaire': annee,
            'periode': None,
            'classe_id': int(classe_id) if classe_id else None,
            'classement_matieres': [],
            'classement_enseignants': [],
            'meilleur_enseignant': None,
            'hint': (
                'Aucune note trouvée pour ces filtres. '
                'Saisissez des notes puis actualisez.'
            ),
        }
        if periode:
            empty['periode'] = {
                'id': periode.id,
                'nom': periode.nom,
                'type_periode': periode.type_periode,
                'annee_scolaire': periode.annee_scolaire,
            }
        return empty

    # Enseignants par matière (M2M + FK legacy)
    matieres = (
        Matiere.objects.for_school(school)
        .filter(pk__in=matiere_ids)
        .prefetch_related('enseignants')
        .select_related('enseignant')
    )
    teachers_by_matiere = {}
    for m in matieres:
        users = list(m.enseignants.all())
        if not users and m.enseignant_id:
            users = [m.enseignant]
        teachers_by_matiere[m.id] = [
            {
                'id': u.id,
                'username': u.username,
                'nom_complet': _display_name(u),
            }
            for u in users
            if u is not None
        ]

    classement_matieres = []
    for mid in matiere_ids:
        st = stats_by_matiere[mid]
        n = st['n_notes']
        taux = round(st['n_reussis'] / n * 100, 1) if n else 0.0
        moyenne = round(st['somme'] / n, 2) if n else 0.0
        meta = matiere_meta[mid]
        enseignants = teachers_by_matiere.get(mid, [])
        classement_matieres.append({
            **meta,
            'taux_reussite': taux,
            'moyenne': moyenne,
            'n_notes': n,
            'n_reussis': st['n_reussis'],
            'enseignants': enseignants,
            'enseignants_label': (
                ', '.join(e['nom_complet'] for e in enseignants)
                if enseignants
                else '— non assigné —'
            ),
            'multi_enseignants': len(enseignants) > 1,
        })

    classement_matieres.sort(
        key=lambda r: (-r['taux_reussite'], -r['moyenne'], -r['n_notes'], r['matiere_nom']),
    )
    for i, row in enumerate(classement_matieres, start=1):
        row['rang'] = i
    classement_matieres = classement_matieres[:limit]

    # Agrégat par enseignant (crédit partagé si co-enseignants)
    by_teacher = defaultdict(lambda: {
        'n_notes': 0,
        'n_reussis': 0,
        'somme_notes': 0.0,
        'matieres': [],
        'meta': None,
    })
    for row in classement_matieres:
        for ens in row['enseignants']:
            tid = ens['id']
            bucket = by_teacher[tid]
            if bucket['meta'] is None:
                bucket['meta'] = ens
            bucket['n_notes'] += row['n_notes']
            bucket['n_reussis'] += row['n_reussis']
            bucket['somme_notes'] += row['moyenne'] * row['n_notes']
            bucket['matieres'].append({
                'rang_matiere': row['rang'],
                'matiere_id': row['matiere_id'],
                'matiere_nom': row['matiere_nom'],
                'classe_id': row['classe_id'],
                'classe_nom': row['classe_nom'],
                'taux_reussite': row['taux_reussite'],
                'moyenne': row['moyenne'],
                'n_notes': row['n_notes'],
                'co_enseignants': [
                    e for e in row['enseignants'] if e['id'] != tid
                ],
            })

    classement_enseignants = []
    for tid, st in by_teacher.items():
        n = st['n_notes']
        taux = round(st['n_reussis'] / n * 100, 1) if n else 0.0
        moyenne = round(st['somme_notes'] / n, 2) if n else 0.0
        mats = sorted(
            st['matieres'],
            key=lambda m: (-m['taux_reussite'], -m['moyenne']),
        )
        classement_enseignants.append({
            'enseignant_id': tid,
            'username': st['meta']['username'],
            'nom_complet': st['meta']['nom_complet'],
            'taux_reussite': taux,
            'moyenne': moyenne,
            'n_notes': n,
            'n_reussis': st['n_reussis'],
            'n_matieres': len(mats),
            'matieres': mats,
        })

    classement_enseignants.sort(
        key=lambda r: (-r['taux_reussite'], -r['moyenne'], -r['n_notes'], r['nom_complet']),
    )
    for i, row in enumerate(classement_enseignants, start=1):
        row['rang'] = i

    meilleur = classement_enseignants[0] if classement_enseignants else None

    result = {
        'success': True,
        'seuil_admission': seuil,
        'annee_scolaire': annee,
        'periode': None,
        'classe_id': int(classe_id) if str(classe_id or '').isdigit() else None,
        'classement_matieres': classement_matieres,
        'classement_enseignants': classement_enseignants,
        'meilleur_enseignant': meilleur,
        'hint': (
            f'Réussite = note ≥ {seuil:g}/20 (seuil d’admission de l’école). '
            'Une matière partagée crédite tous ses enseignants.'
        ),
    }
    if periode:
        result['periode'] = {
            'id': periode.id,
            'nom': periode.nom,
            'type_periode': periode.type_periode,
            'annee_scolaire': periode.annee_scolaire,
        }
    return result
