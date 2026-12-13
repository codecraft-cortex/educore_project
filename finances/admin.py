from django.contrib import admin
from .models import (
    FeeType, FeeTypeClassAmount, FeeTypeNiveauAmount, FeeTypeSerieAmount, Transaction,
    FeeAuditLog,
)


@admin.register(FeeAuditLog)
class FeeAuditLogAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'fee_name', 'action', 'target', 'old_value', 'new_value', 'changed_by', 'school']
    list_filter = ['school', 'action']
    search_fields = ['fee_name', 'target']
    raw_id_fields = ['fee_type']
    readonly_fields = ['fee_type', 'fee_name', 'action', 'target', 'target_id', 'old_value', 'new_value', 'changed_by']

    def has_add_permission(self, request):
        return False  # écrit uniquement via services

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FeeType)
class FeeTypeAdmin(admin.ModelAdmin):
    list_display  = ['name', 'category', 'parent', 'amount', 'sort_order', 'school', 'is_active', 'is_recurring']
    list_filter   = ['school', 'category', 'is_active']
    search_fields = ['name']
    raw_id_fields = ['parent']


@admin.register(FeeTypeNiveauAmount)
class FeeTypeNiveauAmountAdmin(admin.ModelAdmin):
    list_display = ['fee_type', 'niveau', 'amount', 'school']
    list_filter = ['school', 'fee_type']
    raw_id_fields = ['fee_type', 'niveau']


@admin.register(FeeTypeSerieAmount)
class FeeTypeSerieAmountAdmin(admin.ModelAdmin):
    list_display = ['fee_type', 'serie', 'amount', 'school']
    list_filter = ['school', 'fee_type']
    raw_id_fields = ['fee_type', 'serie']


@admin.register(FeeTypeClassAmount)
class FeeTypeClassAmountAdmin(admin.ModelAdmin):
    list_display = ['fee_type', 'classe', 'amount', 'school']
    list_filter = ['school', 'fee_type']
    raw_id_fields = ['fee_type', 'classe']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display  = ['receipt_number', 'tx_type', 'student', 'fee_type', 'amount', 'payment_method', 'status', 'signed_at']
    list_filter   = ['school', 'status', 'tx_type', 'payment_method']
    search_fields = ['receipt_number', 'student__nom', 'student__matricule']
    readonly_fields = [
        'uuid', 'tx_type', 'reverses_tx', 'cancelled_by_tx',
        'hash', 'signature', 'previous_hash', 'payload_json', 'signed_at',
    ]

    def has_delete_permission(self, request, obj=None):
        return False  # ⚠️ Jamais supprimer une transaction

    def has_change_permission(self, request, obj=None):
        return False  # ⚠️ Jamais modifier une transaction
