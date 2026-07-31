from django.urls import path
from .views import (
    GlobalStatsView,
    SchoolsListView,
    SchoolDetailView,
    ManualActivationView,
    BackupView,
    EarlyAdopterView,
    GlobalUsersView,
)

urlpatterns = [
    # Stats globales
    path('stats/',                          GlobalStatsView.as_view(),      name='superadmin-stats'),

    # Gestion écoles
    path('schools/',                        SchoolsListView.as_view(),      name='superadmin-schools'),
    path('schools/<int:pk>/',               SchoolDetailView.as_view(),     name='superadmin-school-detail'),
    path('schools/<int:pk>/activate/',      ManualActivationView.as_view(), name='superadmin-activate'),

    # Utilisateurs
    path('users/',                          GlobalUsersView.as_view(),      name='superadmin-users'),

    # Early adopters
    path('early-adopters/',                 EarlyAdopterView.as_view(),     name='superadmin-early-adopters'),
    path('early-adopters/<int:pk>/',        EarlyAdopterView.as_view(),     name='superadmin-early-adopter-action'),

    # Backups
    path('backups/',                        BackupView.as_view(),           name='superadmin-backups'),
]
