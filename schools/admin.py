from django.contrib import admin
from django.utils.html import format_html
from .models import School, Subscription, Referral


class SubscriptionInline(admin.StackedInline):
    model = Subscription
    extra = 0
    readonly_fields = [
        'is_currently_active', 'is_in_grace_period', 'is_expired',
        'days_remaining', 'grace_days_remaining', 'renewal_count',
        'last_renewed_at', 'loyalty_active', 'missed_month',
    ]


class ReferralInline(admin.TabularInline):
    model         = Referral
    fk_name       = 'referrer'
    extra         = 0
    readonly_fields = ['referred', 'created_at', 'is_valid']
    can_delete    = False


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display  = [
        'name', 'subdomain', 'city', 'is_active',
        'referral_code', 'referral_count', 'has_referral_bonus',
        'is_early_adopter', 'subscription_status', 'created_at'
    ]
    list_filter   = ['is_active', 'is_early_adopter', 'has_referral_bonus']
    search_fields = ['name', 'subdomain', 'email', 'referral_code']
    inlines       = [SubscriptionInline, ReferralInline]
    readonly_fields = ['referral_code', 'registration_order', 'referral_count',
                       'has_referral_bonus', 'is_early_adopter']
    prepopulated_fields = {'subdomain': ('name',)}

    def subscription_status(self, obj):
        sub = getattr(obj, 'subscription', None)
        if not sub:
            return format_html('<span style="color:gray">Aucun</span>')
        if sub.is_currently_active:
            return format_html(
                '<span style="color:green">✓ {} ({} j)</span>',
                sub.get_plan_display(), sub.days_remaining
            )
        if sub.is_in_grace_period:
            return format_html(
                '<span style="color:orange">⚠ Grâce ({} j)</span>',
                sub.grace_days_remaining
            )
        return format_html('<span style="color:red">✗ Expiré</span>')
    subscription_status.short_description = "Abonnement"


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display  = [
        'school', 'plan', 'end_date', 'is_active',
        'loyalty_active', 'missed_month', 'renewal_count', 'amount_paid', 'status_tag'
    ]
    list_filter   = ['plan', 'is_active', 'loyalty_active', 'is_first_payment']
    search_fields = ['school__name']
    readonly_fields = [
        'is_currently_active', 'is_in_grace_period', 'is_expired',
        'days_remaining', 'grace_days_remaining', 'renewal_count', 'last_renewed_at',
    ]

    def status_tag(self, obj):
        if obj.is_currently_active:
            return format_html('<span style="color:green">✓ Actif</span>')
        if obj.is_in_grace_period:
            return format_html('<span style="color:orange">⚠ Grâce</span>')
        return format_html('<span style="color:red">✗ Expiré</span>')
    status_tag.short_description = "Statut"


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display  = ['referrer', 'referred', 'is_valid', 'created_at']
    list_filter   = ['is_valid']
    search_fields = ['referrer__name', 'referred__name']
    readonly_fields = ['referrer', 'referred', 'created_at']
