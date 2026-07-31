"""
EduCore – Serializers Super Admin
"""
from rest_framework import serializers
from schools.models import Subscription


class ManualActivationSerializer(serializers.Serializer):
    """Activation manuelle d'un abonnement par le super admin."""
    plan = serializers.ChoiceField(choices=Subscription.PLAN_CHOICES)
    duration_days = serializers.IntegerField(min_value=1, max_value=730)
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default='')

    def validate_duration_days(self, value):
        if value not in [30, 60, 90, 180, 365, 425, 730]:
            # Valeurs standards mais on accepte tout entre 1 et 730
            pass
        return value


class BackupSerializer(serializers.Serializer):
    backup_type = serializers.ChoiceField(
        choices=['full', 'schools', 'finances'],
        default='full'
    )
