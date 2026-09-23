from django.urls import path
from .views import (
    DashboardView,
    AdminDashboardView,
    AccountantDashboardView,
    TeacherDashboardView,
    FinanceChartView,
    AttendanceStatsView,
    TeacherPerformanceStatsView,
    AlertesView,
)

urlpatterns = [
    # Dashboard principal (adaptatif selon rôle)
    path('',                  DashboardView.as_view(),            name='dashboard'),

    # Dashboards spécifiques par rôle
    path('admin/',            AdminDashboardView.as_view(),        name='dashboard-admin'),
    path('comptable/',        AccountantDashboardView.as_view(),   name='dashboard-accountant'),
    path('enseignant/',       TeacherDashboardView.as_view(),      name='dashboard-teacher'),

    # Graphiques
    path('charts/finances/',  FinanceChartView.as_view(),          name='chart-finances'),
    path('stats/presences/',  AttendanceStatsView.as_view(),       name='stats-presences'),
    path('stats/enseignants/', TeacherPerformanceStatsView.as_view(), name='stats-enseignants'),

    # Alertes
    path('alertes/',          AlertesView.as_view(),               name='alertes'),
]
