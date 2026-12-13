"""
EduCore – Vues Dashboard & Statistiques
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from core.permissions import IsSchoolAdmin, IsAccountant, IsTeacherOrAbove, IsSameSchool
from .services import (
    get_admin_dashboard,
    get_accountant_dashboard,
    get_teacher_dashboard,
    get_finance_chart_data,
    get_attendance_stats,
    get_teacher_performance_kpis,
)

logger = logging.getLogger('educore')


class DashboardView(APIView):
    """
    Dashboard principal — retourne les indicateurs selon le rôle de l'utilisateur.
    Un seul endpoint, réponse différente selon le rôle.
    """
    permission_classes = [IsAuthenticated, IsSameSchool]

    def get(self, request):
        school = request.school
        user   = request.user

        if not school:
            return Response({"error": "Aucune école détectée."}, status=400)

        from core.permissions import active_role, _is_platform_admin
        # Rôle école = JWT active_role uniquement (pas CustomUser.role)
        role = active_role(request) or (
            'super_admin' if getattr(user, 'role', None) == 'super_admin' else None
        )

        if role in ('student', 'parent'):
            return Response(
                {
                    "error": "Utilisez le portail parent/élève.",
                    "code": "portal_only",
                },
                status=403,
            )

        if _is_platform_admin(user) or role == 'admin':
            data = get_admin_dashboard(school)
        elif role == 'accountant':
            data = get_accountant_dashboard(school)
        elif role == 'teacher':
            data = get_teacher_dashboard(school, user)
        elif role == 'surveillant':
            data = get_teacher_dashboard(school, user)
            data['role'] = 'surveillant'
        elif role == 'readonly':
            data = get_admin_dashboard(school)
            data.pop('creances', None)
            data.pop('alertes', None)
        else:
            return Response(
                {"error": "Rôle non autorisé pour ce dashboard.", "code": "role_forbidden"},
                status=403,
            )

        return Response(data)


class AdminDashboardView(APIView):
    """Dashboard admin forcé (même pour un super_admin)."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        return Response(get_admin_dashboard(request.school))


class AccountantDashboardView(APIView):
    """Dashboard comptable."""
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        return Response(get_accountant_dashboard(request.school))


class TeacherDashboardView(APIView):
    """Dashboard enseignant."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        return Response(get_teacher_dashboard(request.school, request.user))


class FinanceChartView(APIView):
    """
    Données pour les graphiques d'encaissements.
    Query params : periode=month|week, annees=1|2|3
    """
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        periode = request.query_params.get('periode', 'month')
        annees  = int(request.query_params.get('annees', 1))

        if periode not in ('month', 'week'):
            return Response({"error": "periode doit être 'month' ou 'week'."}, status=400)
        if annees not in (1, 2, 3):
            annees = 1

        data = get_finance_chart_data(request.school, periode=periode, annees=annees)
        return Response(data)


class AttendanceStatsView(APIView):
    """
    Statistiques de présence.
    Query params : classe_id, date_from (YYYY-MM-DD), date_to (YYYY-MM-DD)
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        from datetime import date

        classe_id  = request.query_params.get('classe_id')
        date_from  = request.query_params.get('date_from')
        date_to    = request.query_params.get('date_to')

        # Parser les dates
        def parse_date(val):
            if not val:
                return None
            try:
                return date.fromisoformat(val)
            except ValueError:
                return None

        data = get_attendance_stats(
            school     = request.school,
            classe_id  = classe_id,
            date_from  = parse_date(date_from),
            date_to    = parse_date(date_to),
        )
        return Response(data)


class TeacherPerformanceStatsView(APIView):
    """
    KPI enseignants : taux de réussite par matière × classe.
    Query params : periode_id, classe_id, annee_scolaire, limit, min_notes
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        data = get_teacher_performance_kpis(
            school=request.school,
            periode_id=request.query_params.get('periode_id'),
            classe_id=request.query_params.get('classe_id'),
            annee_scolaire=request.query_params.get('annee_scolaire'),
            limit=request.query_params.get('limit', 50),
            min_notes=request.query_params.get('min_notes', 1),
        )
        if data.get('success') is False:
            return Response(data, status=400)
        return Response(data)


class AlertesView(APIView):
    """
    Liste des alertes actives pour l'école.
    Abonnement, créances, présences anormalement basses.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        from .services import _get_subscription_alert, _get_alertes, _get_creances
        from finances.models import Transaction
        from students.models import Student
        from django.db.models import Sum

        school    = request.school
        tx_qs     = Transaction.objects.for_school(school).confirmed_payments()
        nb_eleves = Student.objects.for_school(school).filter(is_active=True).count()

        sub_info     = _get_subscription_alert(school)
        creances     = _get_creances(school, tx_qs, nb_eleves)
        alertes      = _get_alertes(school, sub_info, creances)

        return Response({
            "alertes":    alertes,
            "abonnement": sub_info,
            "creances":   creances,
        })
