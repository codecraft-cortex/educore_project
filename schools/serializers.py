"""
EduCore – Serializers Schools/Subscription/Parrainage
"""
import logging
import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import School, Subscription, Referral

logger = logging.getLogger('educore')
from .pricing import (
    PLAN_CLASSIC,
    PLAN_SANDBOX,
    SUPPORTED_CURRENCIES,
    normalize_currency,
    normalize_duration,
    resolve_plan_alias,
    sandbox_plan_enabled,
)

HEX_COLOR_RE = re.compile(r'^#[0-9A-Fa-f]{6}$')


def _validate_hex_color(value):
    if not value or not HEX_COLOR_RE.match(str(value).strip()):
        raise serializers.ValidationError(
            "Couleur invalide — utilisez un code hexadécimal (#RRGGBB)."
        )
    return str(value).strip().upper()


def _coerce_plan_fields(data):
    """Normalise plan + duration (accepte alias historiques, dont loyalty→classic)."""
    plan, months = resolve_plan_alias(
        data.get('plan') or PLAN_CLASSIC,
        data.get('duration_months', 1),
    )
    data['plan'] = plan
    data['duration_months'] = normalize_duration(months, plan)
    return data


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
    logo_url = serializers.SerializerMethodField()
    clear_logo = serializers.BooleanField(write_only=True, required=False, default=False)
    # FileField (pas ImageField) : le filtrage/format est géré par
    # process_school_logo (extension + décodage + ré-encodage PNG sécurisé).
    # ImageField rejetterait les HEIC/AVIF avant même notre processeur.
    logo = serializers.FileField(
        required=False, allow_null=True, write_only=False,
        error_messages={
            'invalid': (
                "Fichier logo invalide. Formats acceptés : JPG, PNG, WebP, "
                "HEIC, GIF, BMP, TIFF (≤ 10 Mo)."
            ),
        },
    )

    class Meta:
        model  = School
        fields = [
            'id', 'name', 'subdomain', 'city', 'country', 'phone', 'email',
            'logo', 'logo_url', 'clear_logo', 'theme_color', 'theme_color_secondary',
            'motto', 'honor_roll_template', 'honor_roll_seal',
            'current_year', 'education_system', 'form4_mode', 'class_group_naming', 'mode_paie',
            'mode_bulletin', 'seuil_admission', 'is_active',
            'referral_code', 'referral_count', 'has_referral_bonus',
            'is_early_adopter', 'registration_order', 'has_used_trial',
            'referral_progress', 'eligible_for_promo_annual',
            'has_active_subscription', 'created_at',
        ]
        read_only_fields = [
            'id', 'subdomain', 'referral_code', 'referral_count',
            'has_referral_bonus', 'is_early_adopter', 'registration_order',
            'has_used_trial', 'created_at', 'logo_url',
        ]
        extra_kwargs = {
            'logo': {'required': False, 'allow_null': True},
        }

    def validate_theme_color(self, value):
        return _validate_hex_color(value)

    def validate_theme_color_secondary(self, value):
        return _validate_hex_color(value)

    def get_referral_progress(self, obj):
        return obj.referral_progress


    def get_logo_url(self, obj):
        if not obj.logo:
            return None
        request = self.context.get('request')
        url = obj.logo.url
        if request is not None:
            return request.build_absolute_uri(url)
        return url

    def update(self, instance, validated_data):
        from .logo_processing import LogoProcessingError, process_school_logo

        clear_logo = validated_data.pop('clear_logo', False)
        logo_file = validated_data.pop('logo', serializers.empty)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if clear_logo:
            if instance.logo:
                instance.logo.delete(save=False)
            instance.logo = None
        elif logo_file is not serializers.empty and logo_file is not None:
            try:
                processed = process_school_logo(
                    logo_file,
                    filename=getattr(logo_file, 'name', '') or 'logo.png',
                )
            except LogoProcessingError as exc:
                raise serializers.ValidationError({'logo': [str(exc)]}) from exc
            except Exception as exc:
                # Ne jamais laisser fuiter un 500 : message clair + log complet
                logger.exception(
                    "Traitement logo imprévu (école #%s) : %s", instance.pk, exc,
                )
                raise serializers.ValidationError({'logo': [
                    "Le traitement du logo a échoué de façon inattendue. "
                    "Essayez une image JPG ou PNG (≤ 10 Mo).",
                ]}) from exc
            try:
                # Remplacer l'ancien fichier
                if instance.logo:
                    instance.logo.delete(save=False)
                instance.logo.save(processed.name, processed, save=False)
            except Exception as exc:
                logger.exception(
                    "Stockage logo imprévu (école #%s) : %s", instance.pk, exc,
                )
                raise serializers.ValidationError({'logo': [
                    "L'enregistrement du logo a échoué (stockage). "
                    "Vérifiez l'espace disque et réessayez.",
                ]}) from exc

        instance.save()
        return instance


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
            'id', 'plan', 'plan_display', 'duration_months',
            'start_date', 'end_date',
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


class SubscriptionCheckoutSerializer(serializers.Serializer):
    """Initie un checkout NotchPay pour renouvellement."""

    plan = serializers.CharField()
    duration_months = serializers.IntegerField(required=False, default=1)
    currency = serializers.ChoiceField(
        choices=[(c, c) for c in SUPPORTED_CURRENCIES],
        required=False,
        default='XAF',
    )
    # Idempotence : clé générée par le client et conservée entre les retries
    # réseau. La même clé → la même intention de paiement (jamais un débit
    # en double).
    idempotency_key = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default='',
    )

    def validate_currency(self, value):
        return normalize_currency(value)

    def validate(self, data):
        try:
            data = _coerce_plan_fields(data)
        except ValueError as exc:
            raise serializers.ValidationError({'duration_months': str(exc)}) from exc

        if data['plan'] not in dict(Subscription.PLAN_CHOICES):
            raise serializers.ValidationError({'plan': 'Plan invalide.'})

        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not school:
            return data

        sub = getattr(school, 'subscription', None)
        if not sub:
            raise serializers.ValidationError("Aucun abonnement trouvé.")

        available = sub.get_available_plans()
        key = f"classic_{data['duration_months']}"

        if key not in available:
            raise serializers.ValidationError(f"Plan '{data['plan']}' invalide.")

        if not available[key]['available']:
            raise serializers.ValidationError(
                f"Plan non disponible : {available[key].get('note') or available[key].get('reason') or ''}"
            )

        return data


class ApplyReferralSerializer(serializers.Serializer):
    referral_code = serializers.CharField(max_length=8, min_length=8)

    def validate_referral_code(self, value):
        return value.upper().strip()


class SchoolRegisterSerializer(serializers.Serializer):
    """Inscription publique : pending + checkout NotchPay (école après paiement)."""

    school_name = serializers.CharField(max_length=255)
    contact_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    country = serializers.CharField(max_length=100, required=False, allow_blank=True)
    plan = serializers.CharField(required=False, default=PLAN_CLASSIC)
    duration_months = serializers.IntegerField(required=False, default=1)
    currency = serializers.ChoiceField(
        choices=[(c, c) for c in SUPPORTED_CURRENCIES],
        required=False,
        default='XAF',
    )
    referral_code = serializers.CharField(max_length=12, required=False, allow_blank=True)
    username = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)
    early_promo = serializers.BooleanField(required=False, default=False)
    plan_id = serializers.CharField(required=False, allow_blank=True, max_length=40)
    security_trap_hp = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, data):
        if data.get('security_trap_hp'):
            raise serializers.ValidationError("Tentative d'inscription automatisée détectée.")
        if data['password'] != data['password2']:
            raise serializers.ValidationError(
                {"password2": "Les mots de passe ne correspondent pas."}
            )
        if not (data.get('email') or '').strip() and not (data.get('phone') or '').strip():
            raise serializers.ValidationError(
                "Indiquez un e-mail ou un numéro de téléphone."
            )
        try:
            data = _coerce_plan_fields(data)
        except ValueError as exc:
            raise serializers.ValidationError({'duration_months': str(exc)}) from exc
        if data['plan'] not in dict(Subscription.PLAN_CHOICES):
            raise serializers.ValidationError({'plan': 'Plan invalide.'})
        if data['plan'] == PLAN_SANDBOX and not sandbox_plan_enabled():
            raise serializers.ValidationError(
                {'plan': 'Le plan test 100 FCFA est indisponible hors mode debug.'}
            )
        try:
            validate_password(data['password'])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return data

    def validate_email(self, value):
        return (value or '').strip().lower()

    def validate_currency(self, value):
        return normalize_currency(value)

    def validate_referral_code(self, value):
        return (value or '').upper().strip()


class ReferralSerializer(serializers.ModelSerializer):
    referrer_name = serializers.CharField(source='referrer.name', read_only=True)
    referred_name = serializers.CharField(source='referred.name', read_only=True)

    class Meta:
        model  = Referral
        fields = ['id', 'referrer_name', 'referred_name', 'created_at', 'is_valid']
