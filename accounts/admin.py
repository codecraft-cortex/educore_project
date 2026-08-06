from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser, PasswordResetTicket, UserSchool


class UserSchoolInline(admin.TabularInline):
    model = UserSchool
    extra = 1
    autocomplete_fields = ['school']
    fields = ['school', 'role', 'is_active']
    verbose_name = "Affiliation école"
    verbose_name_plural = "Affiliations écoles"


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'is_active']
    list_filter = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    fieldsets = UserAdmin.fieldsets + (
        ('EduCore', {'fields': ('role', 'phone', 'is_verified')}),
    )
    inlines = [UserSchoolInline]


@admin.register(UserSchool)
class UserSchoolAdmin(admin.ModelAdmin):
    list_display = ['user', 'school', 'role', 'is_active', 'created_at']
    list_filter = ['role', 'is_active', 'school']
    search_fields = ['user__username', 'school__name', 'school__subdomain']
    autocomplete_fields = ['user', 'school']


@admin.register(PasswordResetTicket)
class PasswordResetTicketAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'identifier', 'user', 'status', 'created_at', 'resolved_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['identifier', 'email', 'reason', 'user__username']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['user', 'resolved_by']
    actions = ['mark_resolved_and_notify']

    @admin.action(description='Marquer résolu + e-mail confirmation (sans MDP)')
    def mark_resolved_and_notify(self, request, queryset):
        from django.utils import timezone
        from core.email import send_password_reset_done_email

        now = timezone.now()
        count = 0
        for ticket in queryset.filter(status=PasswordResetTicket.STATUS_PENDING):
            ticket.status = PasswordResetTicket.STATUS_RESOLVED
            ticket.resolved_at = now
            ticket.resolved_by = request.user
            ticket.save(update_fields=[
                'status', 'resolved_at', 'resolved_by', 'updated_at',
            ])
            if ticket.user_id:
                send_password_reset_done_email(
                    to_email=ticket.email or ticket.user.email,
                    username=ticket.user.username,
                )
            count += 1
        self.message_user(request, f'{count} demande(s) marquées résolues.')


def _educore_admin_has_permission(request):
    """Django /admin/ réservé au superadmin plateforme."""
    user = request.user
    return bool(
        user.is_active
        and user.is_authenticated
        and user.is_staff
        and getattr(user, 'role', None) == 'super_admin'
    )


admin.site.has_permission = _educore_admin_has_permission
