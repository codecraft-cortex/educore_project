from django.urls import path
from .views import HealthCheckView, VerifyAdminPasswordView
from .audit_views import SchoolAuditLogListView, PlatformAuditLogListView
from .task_views import TaskStatusView

urlpatterns = [
    path('', HealthCheckView.as_view(), name='health-check'),
    path('audit-logs/', SchoolAuditLogListView.as_view(), name='school-audit-logs'),
    path('verify-admin-password/', VerifyAdminPasswordView.as_view(), name='verify-admin-password'),
    path('tasks/<str:task_id>/', TaskStatusView.as_view(), name='task-status'),
]
