from django.urls import path
from .views import (
    PublicVerifyReceiptView,
    PublicVerifyLookupView,
    PublicKeyView,
)
from .views_receipt import PublicDownloadReceiptView

urlpatterns = [
    # Clé publique (audit hors-ligne) — avant les routes UUID
    path('public-key/', PublicKeyView.as_view(), name='public-key'),
    # Lookup flexible : ?q=n° reçu | uuid | URL
    path('lookup/', PublicVerifyLookupView.as_view(), name='public-verify-lookup'),
    # QR code → UUID
    path('<uuid:uuid>/', PublicVerifyReceiptView.as_view(), name='public-verify'),
    path('<uuid:uuid>/pdf/', PublicDownloadReceiptView.as_view(), name='public-verify-pdf'),
]
