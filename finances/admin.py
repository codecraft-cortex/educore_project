from django.contrib import admin
from .models import FeeType, Transaction


@admin.register(FeeType)
class FeeTypeAdmin(admin.ModelAdmin):
    list_display  = ['name', 'amount', 'school', 'is_active', 'is_recurring']
    list_filter   = ['school', 'is_active']
    search_fields = ['name']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display  = ['receipt_number', 'student', 'fee_type', 'amount', 'payment_method', 'status', 'signed_at']
    list_filter   = ['school', 'status', 'payment_method']
    search_fields = ['receipt_number', 'student__nom', 'student__matricule']
    readonly_fields = ['uuid', 'hash', 'signature', 'previous_hash', 'payload_json', 'signed_at']

    def has_delete_permission(self, request, obj=None):
        return False  # ⚠️ Jamais supprimer une transaction

    def has_change_permission(self, request, obj=None):
        return False  # ⚠️ Jamais modifier une transaction
