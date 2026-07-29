"""
Gescole – URLs racine
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/',      include('accounts.urls')),
    path('api/schools/',   include('schools.urls')),
    path('api/students/',  include('students.urls')),
    path('api/finances/',  include('finances.urls')),
    path('api/attendance/',include('attendance.urls')),
    path('api/verify/',    include('finances.urls_public')),
    path('api/health/',    include('core.urls')),
    path('api/dashboard/', include('dashboard.urls')),
    path('api/superadmin/', include('superadmin.urls')),
    path('api/exams/', include('exams.urls')),
    path('api/hr/', include('hr.urls')),
    path('api/stock/', include('stock.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,  document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
