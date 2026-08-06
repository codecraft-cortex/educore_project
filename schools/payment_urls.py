from django.urls import path

from .views import NotchPayVerifyView, NotchPayWebhookView

urlpatterns = [
    path('webhook/', NotchPayWebhookView.as_view(), name='notchpay-webhook'),
    path('verify/', NotchPayVerifyView.as_view(), name='notchpay-verify'),
]
