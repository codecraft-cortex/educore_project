"""
Gescole – Serializers Schools/Subscription/Parrainage
"""
from rest_framework import serializers
from .models import School, Subscription, Referral


class ReferralProgressSerializer(serializers.Serializer):
    count     = serializers.IntegerField()
    target    = serializers.IntegerField()
    percent   = serializers.IntegerField()
    unlocked  = serializers.BooleanField()
    remaining = serializers.IntegerField()


class SchoolSerializer(serializers.ModelSerializer):
    referral_progress      = serializers.SerializerMethodField()
    eligible_for_promo_annual = serializers.BooleanField(read_only=True)
    has_active_subscription   = serializers.BooleanField(read_only=True)

    class Meta:
        model  = School
        fields = [
            'id', 'name', 'subdomain', 'city', 'phone', 'email',
            'logo', 'current_year', 'is_active',
            'referral_code', 'referral_count', 'has_referral_bonus',
            'is_early_adopter', 'registration_order',
            'referral_progress', 'eligible_for_promo_annual',
            'has_active_subscription', 'created_at',
        ]
        read_only_fields = [
            'id', 'subdomain', 'referral_code', 'referral_count',
            'has_referral_bonus', 'is_early_adopter', 'registration_order',
            'created_at',
        ]

    def get_referral_progress(self, obj):
        return obj.referral_progress


class SubscriptionSerializer(serializers.ModelSerializer):
    plan_display         = serializers.CharField(source='get_plan_display', read_only=True)
    is_currently_active  = serializers.BooleanField(read_only=True)
    is_in_grace_period   = serializers.BooleanField(read_only=True)
    is_expired           = serializers.BooleanField(read_only=True)
    days_remaining       = serializers.IntegerField(read_only=True)
    grace_days_remaining = serializers.IntegerField(read_only=True)
    is_monthly           = serializers.BooleanField(read_only=True)
    is_annual            = serializers.BooleanField(read_only=True)
    renewal_info         = serializers.SerializerMethodField()

    class Meta:
        model  = Subscription
        fields = [
            'id', 'plan', 'plan_display', 'start_date', 'end_date',
            'is_active', 'amount_paid', 'is_first_payment',
            'renewal_count', 'last_renewed_at',
            'loyalty_active', 'missed_month',
            'is_currently_active', 'is_in_grace_period', 'is_expired',
            'days_remaining', 'grace_days_remaining',
            'is_monthly', 'is_annual', 'renewal_info',
        ]
        read_only_fields = ['id', 'created_at']

    def get_renewal_info(self, obj):
        return obj.get_renewal_info()


class RenewSubscriptionSerializer(serializers.Serializer):
    plan           = serializers.ChoiceField(choices=Subscription.PLAN_CHOICES)
    payment_amount = serializers.IntegerField()
    payment_method = serializers.ChoiceField(choices=[
        ('mobile_money', 'Mobile Money (MTN/Orange)'),
        ('cash',         'Espèces'),
        ('bank',         'Virement'),
    ])
    transaction_ref = serializers.CharField(
        max_length=100, required=False, allow_blank=True
    )

    def validate(self, data):
        """Valider que le plan est disponible et le montant correct."""
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        if not school:
            return data

        sub = getattr(school, 'subscription', None)
        if not sub:
            raise serializers.ValidationError("Aucun abonnement trouvé.")

        available = sub.get_available_plans()
        plan      = data['plan']

        if plan not in available:
            raise serializers.ValidationError(f"Plan '{plan}' invalide.")

        if not available[plan]['available']:
            raise serializers.ValidationError(
                f"Plan non disponible : {available[plan].get('note', '')}"
            )

        expected = Subscription.PRICES[plan]
        if data['payment_amount'] != expected:
            raise serializers.ValidationError(
                f"Montant incorrect : attendu {expected:,} FCFA.".replace(',', ' ')
            )

        return data


class ApplyReferralSerializer(serializers.Serializer):
    referral_code = serializers.CharField(max_length=8, min_length=8)

    def validate_referral_code(self, value):
        return value.upper().strip()


class ReferralSerializer(serializers.ModelSerializer):
    referrer_name = serializers.CharField(source='referrer.name', read_only=True)
    referred_name = serializers.CharField(source='referred.name', read_only=True)

    class Meta:
        model  = Referral
        fields = ['id', 'referrer_name', 'referred_name', 'created_at', 'is_valid']
