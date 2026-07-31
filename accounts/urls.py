"""
EduCore – URLs Auth
"""
from django.urls import path

from .views import (
    ChangePasswordView,
    LoginView,
    LogoutView,
    MeView,
    SchoolRefreshView,
    SelectSchoolView,
    UserDetailView,
    UserListCreateView,
)

urlpatterns = [
    path('login/', LoginView.as_view(), name='auth-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('refresh/', SchoolRefreshView.as_view(), name='auth-refresh'),
    path('select-school/', SelectSchoolView.as_view(), name='auth-select-school'),
    path('switch-school/', SelectSchoolView.as_view(), name='auth-switch-school'),

    path('me/', MeView.as_view(), name='auth-me'),
    path('me/password/', ChangePasswordView.as_view(), name='auth-change-password'),

    path('users/', UserListCreateView.as_view(), name='user-list-create'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='user-detail'),
]
