from django.urls import path
from .views import (
    GlobalStatsView,
    SchoolsListView,
    SchoolDetailView,
    ManualActivationView,
    RenewalReminderView,
    PlatformPaymentsView,
    BackupView,
    EarlyAdopterView,
    GlobalUsersView,
    AcademicYearCatalogView,
    TicketListCreateView,
    TicketDetailView,
    PasswordResetTicketListView,
    PasswordResetTicketDetailView,
)
from core.audit_views import PlatformAuditLogListView

urlpatterns = [
    path('stats/', GlobalStatsView.as_view(), name='superadmin-stats'),
    path('schools/', SchoolsListView.as_view(), name='superadmin-schools'),
    path('schools/<int:pk>/', SchoolDetailView.as_view(), name='superadmin-school-detail'),
    path('schools/<int:pk>/activate/', ManualActivationView.as_view(), name='superadmin-activate'),
    path('schools/<int:pk>/remind-renewal/', RenewalReminderView.as_view(), name='superadmin-remind-renewal'),
    path('schools/<int:pk>/payments/', PlatformPaymentsView.as_view(), name='superadmin-school-payments'),
    path('payments/', PlatformPaymentsView.as_view(), name='superadmin-payments'),
    path('reminders/renewal/', RenewalReminderView.as_view(), name='superadmin-remind-renewal-batch'),
    path('users/', GlobalUsersView.as_view(), name='superadmin-users'),
    path('academic-years/', AcademicYearCatalogView.as_view(), name='superadmin-academic-years'),
    path('early-adopters/', EarlyAdopterView.as_view(), name='superadmin-early-adopters'),
    path('early-adopters/<int:pk>/', EarlyAdopterView.as_view(), name='superadmin-early-adopter-action'),
    path('backups/', BackupView.as_view(), name='superadmin-backups'),
    path('tickets/', TicketListCreateView.as_view(), name='superadmin-tickets'),
    path('tickets/<int:pk>/', TicketDetailView.as_view(), name='superadmin-ticket-detail'),
    path('password-resets/', PasswordResetTicketListView.as_view(), name='superadmin-password-resets'),
    path('password-resets/<int:pk>/', PasswordResetTicketDetailView.as_view(), name='superadmin-password-reset-detail'),
    path('audit-logs/', PlatformAuditLogListView.as_view(), name='superadmin-audit-logs'),
]
