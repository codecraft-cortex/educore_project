from django.contrib import admin
from .models import Attendance, AttendanceSession


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ['classe', 'date', 'recorded_by', 'is_complete', 'taux_presence']
    list_filter  = ['school', 'classe', 'is_complete']


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display  = ['student', 'classe', 'date', 'status', 'recorded_by']
    list_filter   = ['school', 'status', 'date']
    search_fields = ['student__nom', 'student__matricule']
