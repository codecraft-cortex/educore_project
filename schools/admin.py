from django import forms
from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from datetime import timedelta

from accounts.models import CustomUser, UserSchool
from .models import (
    PendingRegistration, School, Subscription, SubscriptionPayment, Referral,
    AcademicYearCatalog, SchoolAcademicYear, SchoolNotification,
)
from .services import split_contact_name, _username_from_contact


class SubscriptionInline(admin.StackedInline):
    model = Subscription
    extra = 0
    # Properties are exposed via admin methods (null-safe for unsaved rows)
    readonly_fields = [
        'status_active', 'status_grace', 'status_expired',
        'days_remaining_display', 'grace_days_display', 'renewal_count',
        'last_renewed_at', 'loyalty_active', 'missed_month',
    ]
    fields = [
        'plan', 'duration_months', 'start_date', 'end_date', 'is_active', 'amount_paid',
        'is_first_payment', 'loyalty_active', 'missed_month',
        'status_active', 'status_grace', 'status_expired',
        'days_remaining_display', 'grace_days_display',
        'renewal_count', 'last_renewed_at', 'notes',
    ]

    @admin.display(boolean=True, description='Actif (période)')
    def status_active(self, obj):
        return bool(obj and obj.pk and obj.is_currently_active)

    @admin.display(boolean=True, description='Période de grâce')
    def status_grace(self, obj):
        return bool(obj and obj.pk and obj.is_in_grace_period)

    @admin.display(boolean=True, description='Expiré')
    def status_expired(self, obj):
        return bool(obj and obj.pk and obj.is_expired)

    @admin.display(description='Jours restants')
    def days_remaining_display(self, obj):
        if not obj or not obj.pk:
            return '—'
        return obj.days_remaining

    @admin.display(description='Jours de grâce restants')
    def grace_days_display(self, obj):
        if not obj or not obj.pk:
            return '—'
        return obj.grace_days_remaining


class ReferralInline(admin.TabularInline):
    model = Referral
    fk_name = 'referrer'
    extra = 0
    readonly_fields = ['referred', 'created_at', 'is_valid']
    can_delete = False


class UserSchoolInline(admin.TabularInline):
    model = UserSchool
    extra = 0
    autocomplete_fields = ['user']
    fields = ['user', 'role', 'is_active', 'created_at']
    readonly_fields = ['created_at']


class SchoolAdminForm(forms.ModelForm):
    admin_contact_name = forms.CharField(
        required=False, label="Nom du responsable",
    )
    admin_username = forms.CharField(
        required=False, label="Identifiant admin",
    )
    admin_email = forms.EmailField(
        required=False, label="E-mail admin",
    )
    admin_password = forms.CharField(
        required=False, label="Mot de passe admin",
        widget=forms.PasswordInput(render_value=False),
    )
    admin_plan = forms.ChoiceField(
        required=False,
        choices=[('', '—')] + list(Subscription.PLAN_CHOICES),
        label="Plan abonnement (création)",
        initial='classic',
    )

    class Meta:
        model = School
        fields = '__all__'


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    form = SchoolAdminForm
    list_display = [
        'name', 'subdomain', 'city', 'country', 'is_active',
        'referral_code', 'referral_count', 'has_referral_bonus',
        'is_early_adopter', 'subscription_status', 'created_at',
    ]
    list_filter = ['is_active', 'is_early_adopter', 'has_referral_bonus']
    search_fields = ['name', 'subdomain', 'email', 'referral_code']
    inlines = [SubscriptionInline, UserSchoolInline, ReferralInline]
    readonly_fields = [
        'referral_code', 'registration_order', 'referral_count',
        'has_referral_bonus', 'is_early_adopter',
    ]
    prepopulated_fields = {'subdomain': ('name',)}

    fieldsets = (
        ('Informations', {
            'fields': (
                'name', 'subdomain', 'city', 'country', 'phone', 'email',
                'logo', 'is_active', 'current_year', 'theme_color',
            ),
        }),
        ('Compte admin à la création', {
            'description': (
                'Si aucun administrateur n’existe encore, renseignez ces champs '
                'pour créer le compte du responsable (rôle admin école).'
            ),
            'fields': (
                'admin_contact_name', 'admin_username', 'admin_email',
                'admin_password', 'admin_plan',
            ),
            'classes': ('collapse',),
        }),
        ('Parrainage', {
            'fields': (
                'referral_code', 'referred_by', 'referral_count', 'has_referral_bonus',
            ),
            'classes': ('collapse',),
        }),
        ('Statut promotionnel', {
            'fields': ('is_early_adopter', 'registration_order'),
            'classes': ('collapse',),
        }),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change:
            return
        password = form.cleaned_data.get('admin_password')
        if not password:
            return
        if UserSchool.objects.filter(school=obj, role='admin', is_active=True).exists():
            return

        from django.contrib.auth.password_validation import validate_password

        email = form.cleaned_data.get('admin_email') or obj.email or ''
        contact = form.cleaned_data.get('admin_contact_name') or ''
        username = form.cleaned_data.get('admin_username') or None
        plan = form.cleaned_data.get('admin_plan') or 'classic'

        validate_password(password)
        if not username:
            username = _username_from_contact(email, contact, obj.name)
        first, last = split_contact_name(contact)
        user = CustomUser(
            username=username,
            email=email,
            first_name=first,
            last_name=last,
            phone=obj.phone or '',
            role='readonly',
        )
        user.set_password(password)
        user.save()
        UserSchool.objects.create(user=user, school=obj, role='admin', is_active=True)

        if not hasattr(obj, 'subscription') or not Subscription.objects.filter(school=obj).exists():
            now = timezone.now()
            from schools.pricing import add_months, PLAN_CLASSIC, PLAN_LOYALTY
            resolved = plan if plan in (PLAN_CLASSIC, PLAN_LOYALTY) else PLAN_CLASSIC
            months = 1
            Subscription.objects.create(
                school=obj,
                plan=resolved,
                duration_months=months,
                start_date=now,
                end_date=add_months(now, months),
                is_active=True,
                notes=f'Créé via admin par {request.user.username}',
            )

    @admin.display(description='Abonnement')
    def subscription_status(self, obj):
        sub = getattr(obj, 'subscription', None)
        if not sub:
            return format_html('<span style="color:gray">{}</span>', 'Aucun')
        if sub.is_currently_active:
            return format_html(
                '<span style="color:green">✓ {} ({} j)</span>',
                sub.get_plan_display(), sub.days_remaining,
            )
        if sub.is_in_grace_period:
            return format_html(
                '<span style="color:orange">⚠ Grâce ({} j)</span>',
                sub.grace_days_remaining,
            )
        return format_html('<span style="color:red">{}</span>', '✗ Expiré')


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = [
        'school', 'plan', 'end_date', 'is_active',
        'loyalty_active', 'missed_month', 'renewal_count', 'amount_paid', 'status_tag',
    ]
    list_filter = ['plan', 'is_active', 'loyalty_active', 'is_first_payment']
    search_fields = ['school__name']
    autocomplete_fields = ['school']
    readonly_fields = [
        'status_active', 'status_grace', 'status_expired',
        'days_remaining_display', 'grace_days_display',
        'renewal_count', 'last_renewed_at',
    ]

    @admin.display(boolean=True, description='Actif (période)')
    def status_active(self, obj):
        return bool(obj and obj.is_currently_active)

    @admin.display(boolean=True, description='Période de grâce')
    def status_grace(self, obj):
        return bool(obj and obj.is_in_grace_period)

    @admin.display(boolean=True, description='Expiré')
    def status_expired(self, obj):
        return bool(obj and obj.is_expired)

    @admin.display(description='Jours restants')
    def days_remaining_display(self, obj):
        return obj.days_remaining if obj else 0

    @admin.display(description='Jours de grâce restants')
    def grace_days_display(self, obj):
        return obj.grace_days_remaining if obj else 0

    @admin.display(description='Statut')
    def status_tag(self, obj):
        # Django 6+: format_html requires at least one arg/kwarg
        if obj.is_currently_active:
            return format_html('<span style="color:green">{}</span>', '✓ Actif')
        if obj.is_in_grace_period:
            return format_html('<span style="color:orange">{}</span>', '⚠ Grâce')
        return format_html('<span style="color:red">{}</span>', '✗ Expiré')


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ['referrer', 'referred', 'is_valid', 'created_at']
    list_filter = ['is_valid']
    search_fields = ['referrer__name', 'referred__name']
    autocomplete_fields = ['referrer', 'referred']
    readonly_fields = ['created_at']
    fields = ['referrer', 'referred', 'is_valid', 'created_at']


@admin.register(PendingRegistration)
class PendingRegistrationAdmin(admin.ModelAdmin):
    list_display = [
        'school_name', 'email', 'plan', 'currency', 'status',
        'expires_at', 'created_school', 'created_at',
    ]
    list_filter = ['status', 'plan', 'currency']
    search_fields = ['school_name', 'email', 'phone', 'username']
    readonly_fields = ['password_hash', 'created_at', 'updated_at']
    autocomplete_fields = ['created_school']


@admin.register(SubscriptionPayment)
class SubscriptionPaymentAdmin(admin.ModelAdmin):
    list_display = [
        'reference', 'purpose', 'plan', 'amount', 'currency',
        'status', 'school', 'processed_at', 'created_at',
    ]
    list_filter = ['purpose', 'status', 'currency', 'plan']
    search_fields = ['reference', 'notch_transaction', 'school__name']
    readonly_fields = [
        'reference', 'notch_transaction', 'authorization_url',
        'raw_payload', 'processed_at', 'created_at', 'updated_at',
    ]
    autocomplete_fields = ['school', 'pending_registration']


@admin.register(AcademicYearCatalog)
class AcademicYearCatalogAdmin(admin.ModelAdmin):
    list_display = ['label', 'is_active', 'start_date', 'end_date']
    list_filter = ['is_active']
    search_fields = ['label']


@admin.register(SchoolAcademicYear)
class SchoolAcademicYearAdmin(admin.ModelAdmin):
    list_display = ['school', 'label', 'source', 'is_current']
    list_filter = ['source', 'is_current']
    search_fields = ['school__name', 'label']
    autocomplete_fields = ['school', 'catalog']


@admin.register(SchoolNotification)
class SchoolNotificationAdmin(admin.ModelAdmin):
    list_display = ['school', 'code', 'type', 'title', 'is_read', 'created_at']
    list_filter = ['type', 'code', 'is_read']
    search_fields = ['school__name', 'title', 'message']
    autocomplete_fields = ['school', 'created_by']
    readonly_fields = ['created_at']
