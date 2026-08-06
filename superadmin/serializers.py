"""
EduCore – Serializers Super Admin
"""
from rest_framework import serializers
from schools.models import Subscription, School

from .models import Ticket


class ManualActivationSerializer(serializers.Serializer):
    """Activation manuelle d'un abonnement par le super admin."""
    plan = serializers.CharField()
    duration_months = serializers.IntegerField(required=False, default=1)
    duration_days = serializers.IntegerField(min_value=1, max_value=730, required=False)
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default='')

    def validate_plan(self, value):
        legacy = {
            'monthly_classic', 'monthly_loyalty', 'annual_standard', 'annual_promo',
            'classic', 'loyalty', 'sandbox',
        }
        v = (value or '').lower().strip()
        if v not in legacy:
            raise serializers.ValidationError('Plan invalide.')
        return v


class BackupSerializer(serializers.Serializer):
    backup_type = serializers.ChoiceField(
        choices=['full', 'schools', 'finances'],
        default='full'
    )


class TicketSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source='school.name', read_only=True, default=None)

    class Meta:
        model = Ticket
        fields = [
            'id', 'school', 'school_name', 'subject', 'message',
            'status', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'school_name']

    def validate_school(self, value):
        if value is None:
            return value
        if not School.objects.filter(pk=value.pk).exists():
            raise serializers.ValidationError('École introuvable.')
        return value
