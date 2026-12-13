from django.urls import path
from .views import (
    SchoolProfileView,
    SubscriptionStatusView,
    RenewSubscriptionView,
    SubscriptionCheckoutView,
    ReferralStatusView,
    ApplyReferralView,
    ClaimReferralBonusView,
    ValidateReferralView,
    PublicPricingView,
    SchoolRegisterView,
)
from .academic_year_views import (
    SchoolAcademicYearListView,
    SchoolAcademicYearDetailView,
    SchoolAcademicYearArchiveView,
)
from .notification_views import (
    SchoolNotificationListView,
    SchoolNotificationDetailView,
    SchoolNotificationMarkAllReadView,
)
from .backup_views import (
    SchoolBackupListCreateView,
    SchoolBackupDownloadView,
    SchoolBackupRestorePreviewView,
)

urlpatterns = [
    # École
    path('profile/',            SchoolProfileView.as_view(),      name='school-profile'),
    path('academic-years/',     SchoolAcademicYearListView.as_view(), name='school-academic-years'),
    path('academic-years/<int:pk>/', SchoolAcademicYearDetailView.as_view(), name='school-academic-year-detail'),
    path('academic-years/<int:pk>/archive/', SchoolAcademicYearArchiveView.as_view(), name='school-academic-year-archive'),

    # Notifications in-app
    path('notifications/',                  SchoolNotificationListView.as_view(),         name='school-notifications'),
    path('notifications/mark-all-read/',  SchoolNotificationMarkAllReadView.as_view(),  name='school-notifications-mark-all'),
    path('notifications/<int:pk>/',         SchoolNotificationDetailView.as_view(),       name='school-notification-detail'),

    # Backups école
    path('backups/', SchoolBackupListCreateView.as_view(), name='school-backups'),
    path('backups/download/', SchoolBackupDownloadView.as_view(), name='school-backup-download'),
    path('backups/restore-preview/', SchoolBackupRestorePreviewView.as_view(), name='school-backup-restore-preview'),

    # Abonnement
    path('subscription/',         SubscriptionStatusView.as_view(),   name='subscription-status'),
    path('subscription/renew/',   RenewSubscriptionView.as_view(),    name='subscription-renew'),
    path('subscription/checkout/', SubscriptionCheckoutView.as_view(), name='subscription-checkout'),

    # Parrainage
    path('referral/',           ReferralStatusView.as_view(),     name='referral-status'),
    path('referral/apply/',     ApplyReferralView.as_view(),      name='referral-apply'),
    path('referral/claim/',     ClaimReferralBonusView.as_view(), name='referral-claim'),
    path('referral/validate/',  ValidateReferralView.as_view(),   name='referral-validate'),

    # Public
    path('pricing/',            PublicPricingView.as_view(),      name='public-pricing'),
    path('register/',           SchoolRegisterView.as_view(),     name='school-register'),
]
