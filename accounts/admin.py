from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser, UserSchool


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
