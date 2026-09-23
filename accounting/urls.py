from django.urls import path
from accounting import views

# École — /api/accounting/
urlpatterns = [
    path('summary/', views.SchoolAccountingSummaryView.as_view(), name='accounting-summary'),
    path('entries/', views.SchoolLedgerListCreateView.as_view(), name='accounting-entries'),
    path('entries/<int:pk>/', views.SchoolLedgerDetailView.as_view(), name='accounting-entry-detail'),
    path('export/', views.SchoolAccountingExportView.as_view(), name='accounting-export'),
]

# Plateforme — monté sous /api/superadmin/accounting/
platform_urlpatterns = [
    path('summary/', views.PlatformAccountingSummaryView.as_view(), name='sa-accounting-summary'),
    path('entries/', views.PlatformLedgerListCreateView.as_view(), name='sa-accounting-entries'),
    path('entries/<int:pk>/', views.PlatformLedgerDetailView.as_view(), name='sa-accounting-entry-detail'),
    path('export/', views.PlatformAccountingExportView.as_view(), name='sa-accounting-export'),
]
