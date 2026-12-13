"""
EduCore – URLs racine

L’UI React tourne sur Vite (ex. http://localhost:5173).
Ce process Django sert uniquement /admin/ et /api/*.
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.http import HttpResponse

from core.media import PublicLogoMediaView
from accounting.urls import platform_urlpatterns as accounting_platform_urlpatterns
from core.audit_views import SchoolAuditLogListView


def root(_request):
    """Évite un 404 opaque sur / — renvoie vers l’admin en DEBUG."""
    if settings.DEBUG:
        return redirect('/admin/')
    return HttpResponse(
        'EduCore API. Use the frontend app or /admin/.',
        content_type='text/plain',
        status=200,
    )


urlpatterns = [
    path('', root, name='root'),
    path('admin/', admin.site.urls),
    path('api/auth/',      include('accounts.urls')),
    path('api/schools/',   include('schools.urls')),
    path('api/payments/notchpay/', include('schools.payment_urls')),
    path('api/students/',  include('students.urls')),
    path('api/finances/',  include('finances.urls')),
    path('api/attendance/',include('attendance.urls')),
    path('api/verify/',    include('finances.urls_public')),
    path('api/health/',    include('core.urls')),
    path('api/core/',      include('core.urls')),
    path('api/audit-logs/', SchoolAuditLogListView.as_view(), name='school-audit-logs-root'),
    path('api/dashboard/', include('dashboard.urls')),
    path('api/superadmin/', include('superadmin.urls')),
    path('api/exams/', include('exams.urls')),
    path('api/hr/', include('hr.urls')),
    path('api/stock/', include('stock.urls')),
    path('api/portal/', include('portal.urls')),
    path('api/accounting/', include('accounting.urls')),
    path('api/superadmin/accounting/', include(accounting_platform_urlpatterns)),
    # Logos publics uniquement — photos élèves via /api/students/<id>/photo/
    re_path(
        r'^media/(?P<path>logos/.+)$',
        PublicLogoMediaView.as_view(),
        name='public-logo-media',
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
