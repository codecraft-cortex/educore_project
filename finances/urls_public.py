from django.urls import path
from .views import PublicVerifyReceiptView
from .views_receipt import PublicDownloadReceiptView

urlpatterns = [
    path('<uuid:uuid>/',     PublicVerifyReceiptView.as_view(),   name='public-verify'),
    path('<uuid:uuid>/pdf/', PublicDownloadReceiptView.as_view(), name='public-verify-pdf'),
]
