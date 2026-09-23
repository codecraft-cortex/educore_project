from django.contrib import admin
from accounting.models import LedgerEntry


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ['entry_date', 'scope', 'kind', 'label', 'amount', 'school', 'category']
    list_filter = ['scope', 'kind', 'entry_date']
    search_fields = ['label', 'category', 'notes']
