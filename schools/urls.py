from django.urls import path
from .views import (
    SchoolProfileView,
    SubscriptionStatusView,
    RenewSubscriptionView,
    ReferralStatusView,
    ApplyReferralView,
    ValidateReferralView,
    PublicPricingView,
    SchoolRegisterView,
)

urlpatterns = [
    # École
    path('profile/',            SchoolProfileView.as_view(),      name='school-profile'),

    # Abonnement
    path('subscription/',       SubscriptionStatusView.as_view(), name='subscription-status'),
    path('subscription/renew/', RenewSubscriptionView.as_view(),  name='subscription-renew'),

    # Parrainage
    path('referral/',           ReferralStatusView.as_view(),     name='referral-status'),
    path('referral/apply/',     ApplyReferralView.as_view(),      name='referral-apply'),
    path('referral/validate/',  ValidateReferralView.as_view(),   name='referral-validate'),

    # Public
    path('pricing/',            PublicPricingView.as_view(),      name='public-pricing'),
    path('register/',           SchoolRegisterView.as_view(),     name='school-register'),
]
