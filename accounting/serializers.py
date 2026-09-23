from rest_framework import serializers
from accounting.models import LedgerEntry


class LedgerEntrySerializer(serializers.ModelSerializer):
    kind_display = serializers.CharField(source='get_kind_display', read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = LedgerEntry
        fields = [
            'id', 'school', 'scope', 'kind', 'kind_display', 'label', 'category',
            'amount', 'entry_date', 'notes', 'created_by', 'created_by_name',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'school', 'scope', 'created_by', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        if not obj.created_by_id:
            return ''
        return obj.created_by.get_full_name() or obj.created_by.username
