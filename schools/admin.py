from django import forms
from django.contrib import admin
from django.db.models import Count, Q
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
        'last_renewed_at',
    ]
    fields = [
        'plan', 'duration_months', 'start_date', 'end_date', 'is_active', 'amount_paid',
        'is_first_payment',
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


class ReferredInline(admin.TabularInline):
    """Parrainages REÇUS : sur la fiche d'une école parrainée, montre son parrain."""
    model = Referral
    fk_name = 'referred'
    extra = 0
    readonly_fields = ['referrer', 'created_at', 'is_valid']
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
        choices=[
            ('', '—'),
            ('classic', 'Offre Classique'),
            ('sandbox', 'Test paiement (100 FCFA)'),
        ],
        label="Plan abonnement (création)",
        initial='classic',
    )

    class Meta:
        model = School
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .pricing import early_adopter_slots
        slots = early_adopter_slots()
        if 'is_early_adopter' in self.fields:
            self.fields['is_early_adopter'].help_text = (
                f"Promo « 20 premières écoles » — "
                f"{slots['remaining_slots']}/{slots['total_slots']} place(s) restante(s). "
                "Cochez pour attribuer (ou décochez pour refuser même s’il reste des places)."
            )
            if not self.instance.pk and slots['available']:
                self.fields['is_early_adopter'].initial = True

    def save(self, commit=True):
        instance = super().save(commit=False)
        # Empêche le save() modèle de forcer early adopter si l’admin a décoché
        instance._early_adopter_explicit = True
        if commit:
            instance.save()
            self.save_m2m()
        return instance


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    form = SchoolAdminForm
    list_display = [
        'name', 'subdomain', 'city', 'country', 'education_system', 'is_active',
        'referral_code', 'referral_count_display', 'has_referral_bonus',
        'is_early_adopter', 'registration_order', 'subscription_status', 'created_at',
    ]
    list_filter = ['is_active', 'education_system', 'is_early_adopter', 'has_referral_bonus', 'has_used_trial']
    search_fields = ['name', 'subdomain', 'email', 'referral_code']
    inlines = [SubscriptionInline, UserSchoolInline, ReferralInline, ReferredInline]
    autocomplete_fields = ['referred_by']
    readonly_fields = [
        'referral_code', 'registration_order', 'referral_count',
        'has_referral_bonus',
    ]
    prepopulated_fields = {'subdomain': ('name',)}

    fieldsets = (
        ('Informations', {
            'fields': (
                'name', 'subdomain', 'city', 'country', 'phone', 'email',
                'logo', 'education_system', 'is_active', 'deleted_at', 'current_year',
            ),
        }),
        ('Promo early adopter (20 premières écoles)', {
            'description': (
                'Cochez « Fait partie des 20 premières écoles » pour attribuer '
                'le tarif promo annuel. L’ordre d’inscription est calculé automatiquement.'
            ),
            'fields': ('is_early_adopter', 'registration_order'),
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
        ('Offre de bienvenue (2 mois)', {
            'fields': ('has_used_trial',),
            'description': (
                'Cochez si les 2 mois offerts ont déjà été accordés '
                '(ex. end_date déjà prolongée de 2 mois à la création manuelle). '
                'Évite un second bonus au prochain renouvellement NotchPay.'
            ),
        }),
        ('Parrainage', {
            'fields': (
                'referral_code', 'referred_by', 'referral_count', 'has_referral_bonus',
            ),
            'classes': ('collapse',),
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _live_referrals=Count(
                'referral_sent',
                filter=Q(referral_sent__is_valid=True),
            ),
        )

    @admin.display(description="Nombre d'écoles parrainées", ordering='_live_referrals')
    def referral_count_display(self, obj):
        live = getattr(obj, '_live_referrals', None)
        if live is None:
            live = obj.count_valid_referrals()
        if obj.referral_count != live:
            School.objects.filter(pk=obj.pk).update(referral_count=live)
            obj.referral_count = live
        return live

    def save_model(self, request, obj, form, change):
        obj._early_adopter_explicit = True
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
            from schools.pricing import add_months, PLAN_CLASSIC, PLAN_SANDBOX, resolve_plan_alias
            resolved, months = resolve_plan_alias(plan, 1)
            if resolved not in (PLAN_CLASSIC, PLAN_SANDBOX):
                resolved, months = PLAN_CLASSIC, 1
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
        'school', 'plan', 'duration_months', 'end_date', 'is_active',
        'renewal_count', 'amount_paid', 'status_tag',
    ]
    list_filter = ['plan', 'is_active', 'is_first_payment']
    search_fields = ['school__name']
    autocomplete_fields = ['school']
    readonly_fields = [
        'status_active', 'status_grace', 'status_expired',
        'days_remaining_display', 'grace_days_display',
        'renewal_count', 'last_renewed_at',
    ]
    exclude = ['loyalty_active', 'missed_month']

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

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.referrer_id:
            obj.referrer.sync_referral_count(save=True)

    def delete_model(self, request, obj):
        referrer = obj.referrer
        super().delete_model(request, obj)
        if referrer:
            referrer.sync_referral_count(save=True)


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
