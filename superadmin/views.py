"""
EduCore – Vues Super Admin Central
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .permissions import IsSuperAdmin
from .serializers import ManualActivationSerializer, BackupSerializer
from .services import (
    get_global_stats,
    get_schools_list,
    activate_subscription_manually,
    trigger_backup,
    list_backups,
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
        data = get_schools_list(
            search    = request.query_params.get('search'),
            status    = request.query_params.get('status'),
            plan      = request.query_params.get('plan'),
            page      = int(request.query_params.get('page', 1)),
            page_size = int(request.query_params.get('page_size', 20)),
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
        total_tx    = Transaction.objects.filter(
            school=school, status='confirmed'
        ).aggregate(total=Sum('amount'), count=Count('id'))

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

        sub = getattr(school, 'subscription', None)
        return Response({
            "school":       school.name,
            "has_sub":      sub is not None,
            "current_plan": sub.plan if sub else None,
            "end_date":     sub.end_date.isoformat() if sub else None,
            "is_active":    sub.is_currently_active if sub else False,
            "plans_disponibles": [
                {"plan": "monthly_classic", "label": "Mensuel Classique — 20 000 FCFA", "duration": 30},
                {"plan": "monthly_loyalty", "label": "Mensuel Fidélité — 15 000 FCFA",  "duration": 30},
                {"plan": "annual_standard", "label": "Annuel Standard — 120 000 FCFA",  "duration": 365},
                {"plan": "annual_promo",    "label": "Annuel Promo — 100 000 FCFA",     "duration": 365},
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
            duration_days = s.validated_data['duration_days'],
            activated_by  = request.user,
            notes         = s.validated_data.get('notes', ''),
        )
        return Response(result, status=200)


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

        search = (request.query_params.get('search') or '').strip()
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
