from django.urls import path

from .views import NotchPayProcessView, NotchPayVerifyView, NotchPayWebhookView

urlpatterns = [
    path('webhook/', NotchPayWebhookView.as_view(), name='notchpay-webhook'),
    path('verify/', NotchPayVerifyView.as_view(), name='notchpay-verify'),
    path('process/', NotchPayProcessView.as_view(), name='notchpay-process'),
]
