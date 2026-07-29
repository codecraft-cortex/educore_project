from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display  = ['username', 'email', 'school', 'role', 'is_active']
    list_filter   = ['role', 'is_active', 'school']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    fieldsets = UserAdmin.fieldsets + (
        ('Gescole', {'fields': ('school', 'role', 'phone', 'is_verified')}),
    )
