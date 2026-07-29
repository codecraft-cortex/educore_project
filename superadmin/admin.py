"""
Gescole – Admin Django personnalisé pour le Super Admin
Interface enrichie avec toutes les infos clés
"""
import logging

from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.html import format_html
from django.db.models import Sum, Count
from django.utils import timezone
from schools.models import School, Subscription, Referral

logger = logging.getLogger('gescole')


# ─────────────────────────────────────────────
# Site admin personnalisé
# ─────────────────────────────────────────────
class GescoleAdminSite(AdminSite):
    site_header  = "Gescole — Administration Centrale"
    site_title   = "Gescole Admin"
    index_title  = "Tableau de bord Super Admin"

    def index(self, request, extra_context=None):
        """Surcharge de la page d'accueil admin avec des stats."""
        now = timezone.now()
        extra_context = extra_context or {}
        try:
            extra_context.update({
                'total_schools':  School.objects.filter(is_active=True).count(),
                'actives':        Subscription.objects.filter(
                                      is_active=True, end_date__gte=now
                                  ).count(),
                'mrr':            Subscription.objects.filter(
                                      is_active=True, end_date__gte=now,
                                      plan__in=('monthly_classic','monthly_loyalty')
                                  ).aggregate(t=Sum('amount_paid'))['t'] or 0,
                'early_slots':    max(0, 20 - School.objects.filter(is_early_adopter=True).count()),
            })
        except Exception:
            logger.exception("[SuperAdmin] Calcul des statistiques d'accueil impossible")
            extra_context['stats_error'] = (
                "Les statistiques n'ont pas pu être calculées — consultez les logs."
            )
        return super().index(request, extra_context)


gescole_admin = GescoleAdminSite(name='gescole_admin')


# ─────────────────────────────────────────────
# Admin School enrichi
# ─────────────────────────────────────────────
class SubscriptionInlineAdmin(admin.StackedInline):
    model       = Subscription
    extra       = 0
    can_delete  = False
    readonly_fields = [
        'is_currently_active', 'is_in_grace_period', 'is_expired',
        'days_remaining', 'grace_days_remaining',
        'renewal_count', 'last_renewed_at',
    ]
    fields = [
        'plan', 'start_date', 'end_date', 'is_active',
        'amount_paid', 'is_first_payment', 'loyalty_active', 'missed_month',
        'renewal_count', 'last_renewed_at',
        'is_currently_active', 'days_remaining', 'notes',
    ]


@admin.register(School, site=gescole_admin)
class SchoolAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'subdomain', 'city', 'is_active',
        'subscription_status_tag', 'plan_tag',
        'referral_code', 'referral_count', 'bonus_tag',
        'early_tag', 'created_at',
    ]
    list_filter   = ['is_active', 'is_early_adopter', 'has_referral_bonus',
                     'subscription__plan', 'city']
    search_fields = ['name', 'subdomain', 'email', 'referral_code']
    readonly_fields = ['referral_code', 'registration_order', 'referral_count',
                       'has_referral_bonus', 'is_early_adopter', 'created_at']
    inlines       = [SubscriptionInlineAdmin]
    list_per_page = 25
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Informations', {
            'fields': ('name', 'subdomain', 'city', 'phone', 'email', 'logo', 'is_active', 'current_year')
        }),
        ('Parrainage', {
            'fields': ('referral_code', 'referred_by', 'referral_count', 'has_referral_bonus'),
            'classes': ('collapse',),
        }),
        ('Statut promotionnel', {
            'fields': ('is_early_adopter', 'registration_order'),
            'classes': ('collapse',),
        }),
    )

    def subscription_status_tag(self, obj):
        sub = getattr(obj, 'subscription', None)
        if not sub:
            return format_html('<span style="color:gray">—</span>')
        if sub.is_currently_active:
            return format_html('<span style="color:green;font-weight:bold">✓ Actif ({} j)</span>', sub.days_remaining)
        if sub.is_in_grace_period:
            return format_html('<span style="color:orange;font-weight:bold">⚠ Grâce ({} j)</span>', sub.grace_days_remaining)
        return format_html('<span style="color:red;font-weight:bold">✗ Expiré</span>')
    subscription_status_tag.short_description = "Abonnement"

    def plan_tag(self, obj):
        sub = getattr(obj, 'subscription', None)
        if not sub: return '—'
        colors = {
            'monthly_classic': '#64748B',
            'monthly_loyalty': '#059669',
            'annual_standard': '#1B4FD8',
            'annual_promo':    '#7C3AED',
        }
        color = colors.get(sub.plan, '#64748B')
        return format_html(
            '<span style="background:{};color:white;padding:2px 6px;border-radius:4px;font-size:11px">{}</span>',
            color, sub.get_plan_display().split('—')[0].strip()
        )
    plan_tag.short_description = "Plan"

    def bonus_tag(self, obj):
        if obj.has_referral_bonus:
            return format_html('<span style="color:#7C3AED">🎁 Bonus</span>')
        return format_html('<span style="color:#CBD5E1">{}/3</span>', obj.referral_count)
    bonus_tag.short_description = "Parrainage"

    def early_tag(self, obj):
        if obj.is_early_adopter:
            return format_html('<span style="color:#D97706">⭐ #{}</span>', obj.registration_order or '?')
        return '—'
    early_tag.short_description = "Early"


@admin.register(Subscription, site=gescole_admin)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display  = ['school', 'plan_tag', 'end_date', 'is_active',
                     'status_tag', 'amount_paid', 'renewal_count', 'loyalty_active']
    list_filter   = ['plan', 'is_active', 'loyalty_active', 'is_first_payment']
    search_fields = ['school__name', 'school__subdomain']
    readonly_fields = [
        'is_currently_active', 'is_in_grace_period', 'is_expired',
        'days_remaining', 'grace_days_remaining',
        'renewal_count', 'last_renewed_at',
    ]
    list_per_page = 25

    def plan_tag(self, obj):
        colors = {
            'monthly_classic': '#64748B',
            'monthly_loyalty': '#059669',
            'annual_standard': '#1B4FD8',
            'annual_promo':    '#7C3AED',
        }
        color = colors.get(obj.plan, '#64748B')
        return format_html(
            '<span style="background:{};color:white;padding:2px 6px;border-radius:4px">{}</span>',
            color, obj.get_plan_display().split('—')[0].strip()
        )
    plan_tag.short_description = "Plan"

    def status_tag(self, obj):
        if obj.is_currently_active:
            return format_html('<b style="color:green">✓ Actif</b>')
        if obj.is_in_grace_period:
            return format_html('<b style="color:orange">⚠ Grâce</b>')
        return format_html('<b style="color:red">✗ Expiré</b>')
    status_tag.short_description = "Statut"


@admin.register(Referral, site=gescole_admin)
class ReferralAdmin(admin.ModelAdmin):
    list_display  = ['referrer', 'referred', 'is_valid', 'created_at']
    list_filter   = ['is_valid']
    search_fields = ['referrer__name', 'referred__name']
    readonly_fields = ['referrer', 'referred', 'created_at']
