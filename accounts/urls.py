"""
Gescole – URLs Auth
"""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    LoginView,
    LogoutView,
    MeView,
    ChangePasswordView,
    UserListCreateView,
    UserDetailView,
)

urlpatterns = [
    # Auth JWT
    path('login/',           LoginView.as_view(),         name='auth-login'),
    path('logout/',          LogoutView.as_view(),         name='auth-logout'),
    path('refresh/',         TokenRefreshView.as_view(),   name='auth-refresh'),

    # Profil
    path('me/',              MeView.as_view(),             name='auth-me'),
    path('me/password/',     ChangePasswordView.as_view(), name='auth-change-password'),

    # Gestion utilisateurs (admin école)
    path('users/',           UserListCreateView.as_view(), name='user-list-create'),
    path('users/<int:pk>/',  UserDetailView.as_view(),     name='user-detail'),
]
