"""
EduCore – Vues Super Admin Central
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .permissions import IsSuperAdmin
from .serializers import ManualActivationSerializer, BackupSerializer, TicketSerializer
from .services import (
    get_global_stats,
    get_schools_list,
    get_platform_payments,
    activate_subscription_manually,
    trigger_backup,
    list_backups,
    send_renewal_reminder,
    send_due_renewal_reminders,
)

logger = logging.getLogger('educore')


class GlobalStatsView(APIView):
    """Statistiques agrégées de toutes les écoles."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        return Response(get_global_stats())


class SchoolsListView(APIView):
    """Liste paginée de toutes les écoles avec filtres."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from core.security import safe_int
        data = get_schools_list(
            search    = request.query_params.get('search'),
            status    = request.query_params.get('status'),
            plan      = request.query_params.get('plan'),
            page      = safe_int(request.query_params.get('page', 1), default=1, min_val=1, max_val=10000),
            page_size = safe_int(request.query_params.get('page_size', 20), default=20, min_val=1, max_val=200),
        )
        return Response(data)


class SchoolDetailView(APIView):
    """Détail complet d'une école spécifique."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request, pk):
        from schools.models import School
        try:
            school = School.objects.select_related(
                'subscription', 'referred_by'
            ).get(pk=pk)
        except School.DoesNotExist:
            return Response({"error": "École introuvable."}, status=404)

        from students.models import Student
        from finances.models import Transaction
        from django.db.models import Sum, Count

        nb_students = Student.objects.filter(school=school, is_active=True).count()
        nb_users    = school.memberships.filter(
            is_active=True, user__is_active=True,
        ).count()
        total_tx    = (
            Transaction.objects.filter(school=school)
            .confirmed_payments()
            .aggregate(total=Sum('amount'), count=Count('id'))
        )

        sub = getattr(school, 'subscription', None)

        return Response({
            "id":              school.id,
            "name":            school.name,
            "subdomain":       school.subdomain,
            "city":            school.city,
            "email":           school.email,
            "phone":           school.phone,
            "is_active":       school.is_active,
            "current_year":    school.current_year,
            "referral_code":   school.referral_code,
            "referral_count":  school.referral_count,
            "has_bonus":       school.has_referral_bonus,
            "is_early_adopter": school.is_early_adopter,
            "referred_by":     school.referred_by.name if school.referred_by else None,
            "created_at":      school.created_at.isoformat(),
            "stats": {
                "nb_eleves":        nb_students,
                "nb_utilisateurs":  nb_users,
                "total_encaisse":   float(total_tx['total'] or 0),
                "nb_transactions":  total_tx['count'] or 0,
            },
            "subscription": {
                "plan":           sub.plan if sub else None,
                "plan_display":   sub.get_plan_display() if sub else None,
                "end_date":       sub.end_date.isoformat() if sub else None,
                "is_active":      sub.is_currently_active if sub else False,
                "is_in_grace":    sub.is_in_grace_period if sub else False,
                "is_expired":     sub.is_expired if sub else True,
                "days_remaining": sub.days_remaining if sub else 0,
                "amount_paid":    float(sub.amount_paid) if sub else 0,
                "renewal_count":  sub.renewal_count if sub else 0,
                "is_first":       sub.is_first_payment if sub else True,
            } if sub else None,
        })

    def patch(self, request, pk):
        """Modifier les infos de base d'une école."""
        from schools.models import School
        try:
            school = School.objects.get(pk=pk)
        except School.DoesNotExist:
            return Response({"error": "École introuvable."}, status=404)

        allowed = ['name', 'city', 'phone', 'email', 'is_active', 'current_year']
        for field in allowed:
            if field in request.data:
                setattr(school, field, request.data[field])
        school.save()

        logger.info(f"[SuperAdmin] École modifiée : {school.name} par {request.user.username}")
        return Response({"message": f"École '{school.name}' mise à jour.", "id": school.id})


class ManualActivationView(APIView):
    """Activation manuelle d'un abonnement (Phase 1 avant CinetPay)."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request, pk):
        """Prévisualiser l'état d'abonnement d'une école."""
        from schools.models import School
        try:
            school = School.objects.select_related('subscription').get(pk=pk)
        except School.DoesNotExist:
            return Response({"error": "École introuvable."}, status=404)

        from schools.pricing import CLASSIC_PRICES
        sub = getattr(school, 'subscription', None)
        return Response({
            "school":       school.name,
            "has_sub":      sub is not None,
            "current_plan": sub.plan if sub else None,
            "end_date":     sub.end_date.isoformat() if sub else None,
            "is_active":    sub.is_currently_active if sub else False,
            "plans_disponibles": [
                {
                    "plan": "classic",
                    "duration_months": months,
                    "label": f"Classique {months} mois — {price:,} FCFA".replace(',', ' '),
                    "duration": 365 if months == 12 else months * 30,
                }
                for months, price in sorted(CLASSIC_PRICES.items())
            ],
        })

    def post(self, request, pk):
        """Activer ou prolonger l'abonnement d'une école."""
        from schools.models import School
        try:
            school = School.objects.get(pk=pk)
        except School.DoesNotExist:
            return Response({"error": "École introuvable."}, status=404)

        s = ManualActivationSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)

        result = activate_subscription_manually(
            school        = school,
            plan          = s.validated_data['plan'],
            duration_days = s.validated_data.get('duration_days'),
            duration_months = s.validated_data.get('duration_months'),
            activated_by  = request.user,
            notes         = s.validated_data.get('notes', ''),
        )
        return Response(result, status=200)


class RenewalReminderView(APIView):
    """Rappel de renouvellement — une école ou batch (≤ 7 jours)."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk=None):
        if pk is None:
            result = send_due_renewal_reminders()
            logger.info(
                "[SuperAdmin] Rappels auto : %s envoyé(s) par %s",
                result['count_sent'],
                request.user.username,
            )
            return Response(result)

        from schools.models import School
        try:
            school = School.objects.select_related('subscription').prefetch_related(
                'memberships__user',
            ).get(pk=pk)
        except School.DoesNotExist:
            return Response({"error": "École introuvable."}, status=404)

        force = bool(request.data.get('force', True))
        result = send_renewal_reminder(
            school,
            triggered_by=request.user,
            force=force,
        )
        code = 200 if result['ok'] else 400
        logger.info(
            "[SuperAdmin] Rappel renouvellement %s → %s (%s)",
            school.name,
            result.get('emailed_to'),
            request.user.username,
        )
        return Response(result, status=code)


class PlatformPaymentsView(APIView):
    """Paiements d'abonnement plateforme (NotchPay) — liste ou filtre école."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request, pk=None):
        school_id = pk or request.query_params.get('school_id')
        if school_id is not None:
            try:
                school_id = int(school_id)
            except (TypeError, ValueError):
                return Response({"error": "school_id invalide."}, status=400)

        from core.security import safe_int
        data = get_platform_payments(
            search=request.query_params.get('search'),
            school_id=school_id,
            status=request.query_params.get('status'),
            page=safe_int(request.query_params.get('page', 1), default=1, min_val=1, max_val=10000),
            page_size=safe_int(request.query_params.get('page_size', 50), default=50, min_val=1, max_val=200),
        )
        return Response(data)


class BackupView(APIView):
    """Déclencher et lister les sauvegardes."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        """Lister les backups disponibles."""
        return Response({
            "backups": list_backups(),
            "types_disponibles": [
                {"type": "full",     "description": "Sauvegarde complète de la base"},
                {"type": "schools",  "description": "Écoles et utilisateurs uniquement"},
                {"type": "finances", "description": "Transactions financières uniquement"},
            ],
        })

    def post(self, request):
        """Déclencher une sauvegarde."""
        s = BackupSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)

        result = trigger_backup(backup_type=s.validated_data['backup_type'])
        code   = 200 if result['success'] else 500
        return Response(result, status=code)


class GlobalUsersView(APIView):
    """Liste des comptes plateforme + affiliations école."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from accounts.models import CustomUser

        from core.security import capped_search

        search = capped_search(request.query_params.get('search'))
        qs = CustomUser.objects.prefetch_related(
            'memberships__school',
        ).order_by('-date_joined')

        if search:
            from django.db.models import Q
            qs = qs.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
            )

        page = max(1, int(request.query_params.get('page', 1)))
        page_size = min(100, max(1, int(request.query_params.get('page_size', 50))))
        total = qs.count()
        start = (page - 1) * page_size
        rows = []
        for u in qs[start:start + page_size]:
            rows.append({
                'id': u.id,
                'username': u.username,
                'email': u.email,
                'first_name': u.first_name,
                'last_name': u.last_name,
                'role': u.role,
                'is_active': u.is_active,
                'is_superuser': u.is_superuser,
                'is_platform_admin': u.is_platform_admin,
                'date_joined': u.date_joined.isoformat(),
                'memberships': [
                    {
                        'school_id': m.school_id,
                        'school_name': m.school.name,
                        'role': m.role,
                        'is_active': m.is_active,
                    }
                    for m in u.memberships.all()
                ],
            })

        return Response({
            'total': total,
            'page': page,
            'page_size': page_size,
            'results': rows,
        })


class EarlyAdopterView(APIView):
    """Gérer le statut early adopter d'une école."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        """Liste des early adopters et slots restants."""
        from schools.models import School
        early = School.objects.filter(is_early_adopter=True).order_by('registration_order')
        return Response({
            "total_slots":     20,
            "used_slots":      early.count(),
            "remaining_slots": max(0, 20 - early.count()),
            "early_adopters": [
                {
                    "id":    s.id,
                    "name":  s.name,
                    "order": s.registration_order,
                    "date":  s.created_at.strftime('%d/%m/%Y'),
                }
                for s in early
            ],
        })

    def post(self, request, pk):
        """Attribuer ou retirer le statut early adopter."""
        from schools.models import School
        try:
            school = School.objects.get(pk=pk)
        except School.DoesNotExist:
            return Response({"error": "École introuvable."}, status=404)

        action = request.data.get('action', 'grant')
        if action == 'grant':
            count = School.objects.filter(is_early_adopter=True).count()
            if count >= 20:
                return Response({"error": "Les 20 slots early adopter sont déjà utilisés."}, status=400)
            school.is_early_adopter   = True
            school.registration_order = count + 1
            school.save()
            msg = f"Statut early adopter attribué à {school.name}"
        else:
            school.is_early_adopter   = False
            school.registration_order = None
            school.save()
            msg = f"Statut early adopter retiré de {school.name}"

        logger.info(f"[SuperAdmin] {msg} par {request.user.username}")
        return Response({"message": msg})


class AcademicYearCatalogView(APIView):
    """CRUD catalogue d'années scolaires plateforme."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from schools.models import AcademicYearCatalog
        rows = AcademicYearCatalog.objects.all()
        return Response({
            'results': [
                {
                    'id': c.id,
                    'label': c.label,
                    'start_date': c.start_date.isoformat() if c.start_date else None,
                    'end_date': c.end_date.isoformat() if c.end_date else None,
                    'is_active': c.is_active,
                }
                for c in rows
            ],
        })

    def post(self, request):
        import re
        from schools.models import AcademicYearCatalog
        label = (request.data.get('label') or '').strip()
        if not re.match(r'^\d{4}-\d{4}$', label):
            return Response(
                {"error": "Libellé invalide. Format : AAAA-AAAA."},
                status=400,
            )
        c, created = AcademicYearCatalog.objects.get_or_create(
            label=label,
            defaults={
                'is_active': request.data.get('is_active', True),
                'start_date': request.data.get('start_date') or None,
                'end_date': request.data.get('end_date') or None,
            },
        )
        if not created:
            if 'is_active' in request.data:
                c.is_active = bool(request.data['is_active'])
            c.save()
        return Response({
            'id': c.id,
            'label': c.label,
            'is_active': c.is_active,
            'created': created,
        }, status=201 if created else 200)

    def patch(self, request):
        from schools.models import AcademicYearCatalog
        pk = request.data.get('id')
        try:
            c = AcademicYearCatalog.objects.get(pk=pk)
        except AcademicYearCatalog.DoesNotExist:
            return Response({"error": "Introuvable."}, status=404)
        if 'is_active' in request.data:
            c.is_active = bool(request.data['is_active'])
        if 'start_date' in request.data:
            c.start_date = request.data['start_date'] or None
        if 'end_date' in request.data:
            c.end_date = request.data['end_date'] or None
        c.save()
        return Response({
            'id': c.id,
            'label': c.label,
            'is_active': c.is_active,
        })


class TicketListCreateView(APIView):
    """Liste et création de tickets support (super admin)."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from .models import Ticket

        qs = Ticket.objects.select_related('school').all()
        status = request.query_params.get('status')
        if status in ('open', 'closed'):
            qs = qs.filter(status=status)
        school_id = request.query_params.get('school')
        if school_id:
            qs = qs.filter(school_id=school_id)
        return Response(TicketSerializer(qs[:200], many=True).data)

    def post(self, request):
        s = TicketSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        ticket = s.save()
        return Response(TicketSerializer(ticket).data, status=201)


class TicketDetailView(APIView):
    """Détail / mise à jour d'un ticket."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def _get(self, pk):
        from .models import Ticket
        try:
            return Ticket.objects.select_related('school').get(pk=pk)
        except Ticket.DoesNotExist:
            return None

    def get(self, request, pk):
        ticket = self._get(pk)
        if not ticket:
            return Response({"error": "Ticket introuvable."}, status=404)
        return Response(TicketSerializer(ticket).data)

    def patch(self, request, pk):
        ticket = self._get(pk)
        if not ticket:
            return Response({"error": "Ticket introuvable."}, status=404)
        allowed = {'subject', 'message', 'status', 'school'}
        data = {k: v for k, v in request.data.items() if k in allowed}
        s = TicketSerializer(ticket, data=data, partial=True)
        if not s.is_valid():
            return Response(s.errors, status=400)
        ticket = s.save()
        return Response(TicketSerializer(ticket).data)

    def delete(self, request, pk):
        ticket = self._get(pk)
        if not ticket:
            return Response({"error": "Ticket introuvable."}, status=404)
        ticket.delete()
        return Response(status=204)


class PasswordResetTicketListView(APIView):
    """Liste des demandes de reset MDP (super admin)."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from accounts.models import PasswordResetTicket
        from accounts.serializers import PasswordResetTicketSerializer

        qs = PasswordResetTicket.objects.select_related('user', 'resolved_by').all()
        status_q = request.query_params.get('status')
        if status_q in (
            PasswordResetTicket.STATUS_PENDING,
            PasswordResetTicket.STATUS_RESOLVED,
            PasswordResetTicket.STATUS_REJECTED,
        ):
            qs = qs.filter(status=status_q)

        pending_count = PasswordResetTicket.objects.filter(
            status=PasswordResetTicket.STATUS_PENDING,
        ).count()

        if request.query_params.get('summary') in ('1', 'true', 'True'):
            return Response({'pending_count': pending_count})

        return Response({
            'pending_count': pending_count,
            'results': PasswordResetTicketSerializer(qs[:200], many=True).data,
        })


class PasswordResetTicketDetailView(APIView):
    """Mise à jour statut / note d'une demande reset MDP."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def _get(self, pk):
        from accounts.models import PasswordResetTicket
        try:
            return PasswordResetTicket.objects.select_related(
                'user', 'resolved_by',
            ).get(pk=pk)
        except PasswordResetTicket.DoesNotExist:
            return None

    def get(self, request, pk):
        from accounts.serializers import PasswordResetTicketSerializer
        ticket = self._get(pk)
        if not ticket:
            return Response({"error": "Demande introuvable."}, status=404)
        return Response(PasswordResetTicketSerializer(ticket).data)

    def patch(self, request, pk):
        from django.utils import timezone
        from accounts.models import PasswordResetTicket
        from accounts.serializers import PasswordResetTicketSerializer
        from core.email import send_password_reset_done_email

        ticket = self._get(pk)
        if not ticket:
            return Response({"error": "Demande introuvable."}, status=404)

        status_val = request.data.get('status')
        admin_note = request.data.get('admin_note')
        notify = bool(request.data.get('notify_user'))

        if admin_note is not None:
            ticket.admin_note = str(admin_note)[:5000]

        if status_val in (
            PasswordResetTicket.STATUS_PENDING,
            PasswordResetTicket.STATUS_RESOLVED,
            PasswordResetTicket.STATUS_REJECTED,
        ):
            prev = ticket.status
            ticket.status = status_val
            if status_val != PasswordResetTicket.STATUS_PENDING:
                ticket.resolved_at = timezone.now()
                ticket.resolved_by = request.user
            elif prev != PasswordResetTicket.STATUS_PENDING:
                ticket.resolved_at = None
                ticket.resolved_by = None

        ticket.save()

        if (
            notify
            and ticket.status == PasswordResetTicket.STATUS_RESOLVED
            and ticket.user_id
        ):
            send_password_reset_done_email(
                to_email=ticket.email or ticket.user.email,
                username=ticket.user.username,
            )

        return Response(PasswordResetTicketSerializer(ticket).data)
