"""
EduCore – URLs Auth
"""
from django.urls import path

from .views import (
    ChangePasswordView,
    ImportUsersView,
    LoginView,
    LogoutView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    PlatformLoginView,
    SchoolRefreshView,
    SelectSchoolView,
    UserDetailView,
    UserListCreateView,
    UserSetPasswordView,
)

urlpatterns = [
    path('login/', LoginView.as_view(), name='auth-login'),
    path('platform-login/', PlatformLoginView.as_view(), name='auth-platform-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('refresh/', SchoolRefreshView.as_view(), name='auth-refresh'),
    path('select-school/', SelectSchoolView.as_view(), name='auth-select-school'),
    path('switch-school/', SelectSchoolView.as_view(), name='auth-switch-school'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='auth-password-reset'),
    path(
        'password-reset/confirm/',
        PasswordResetConfirmView.as_view(),
        name='auth-password-reset-confirm',
    ),

    path('me/', MeView.as_view(), name='auth-me'),
    path('me/password/', ChangePasswordView.as_view(), name='auth-change-password'),

    path('users/', UserListCreateView.as_view(), name='user-list-create'),
    path('users/import/', ImportUsersView.as_view(), name='user-import'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='user-detail'),
    path('users/<int:pk>/set-password/', UserSetPasswordView.as_view(), name='user-set-password'),
]
