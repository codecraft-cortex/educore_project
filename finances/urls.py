from django.urls import path
from .views import (
    FeeTypeListCreateView, FeeTypeDetailView,
    FeeGridAuditView,
    RecurringFeesChecklistView, StudentFeeBalancesView,
    TransactionListCreateView, TransactionDetailView,
    CancelTransactionView, VerifyChainView,
    FinanceDashboardView, ImportFeeTypesView,
)
from .views_receipt import DownloadReceiptView

urlpatterns = [
    # Types de frais
    path('fees/',           FeeTypeListCreateView.as_view(), name='fee-list'),
    # Journal d'audit de la grille (lecture admin)
    path('fees/audit/',    FeeGridAuditView.as_view(), name='fee-audit'),
    path('fees/import/',    ImportFeeTypesView.as_view(),    name='fee-import'),
    path('fees/recurring-checklist/', RecurringFeesChecklistView.as_view(), name='fee-recurring-checklist'),
    path('fees/balances/<int:student_id>/', StudentFeeBalancesView.as_view(), name='fee-balances'),
    path('fees/<int:pk>/',  FeeTypeDetailView.as_view(),     name='fee-detail'),

    # Transactions
    path('transactions/',              TransactionListCreateView.as_view(), name='transaction-list'),
    path('transactions/<int:pk>/',     TransactionDetailView.as_view(),     name='transaction-detail'),
    path('transactions/<int:pk>/cancel/', CancelTransactionView.as_view(), name='transaction-cancel'),
    path('transactions/<int:pk>/recu/',   DownloadReceiptView.as_view(),   name='transaction-receipt'),

    # Vérification chaîne complète
    path('chain/verify/', VerifyChainView.as_view(), name='chain-verify'),

    # Tableau de bord
    path('dashboard/',    FinanceDashboardView.as_view(), name='finance-dashboard'),
]
