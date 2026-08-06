from django.urls import path
from .views import (
    AttendanceSessionListView,
    BulkAttendanceView,
    AttendanceDetailView,
    AttendanceExportView,
    ImportAttendanceView,
)

urlpatterns = [
    path('',        BulkAttendanceView.as_view(),      name='attendance-bulk'),
    path('import/', ImportAttendanceView.as_view(),   name='attendance-import'),
    path('sessions/', AttendanceSessionListView.as_view(), name='attendance-sessions'),
    path('detail/', AttendanceDetailView.as_view(),    name='attendance-detail'),
    path('export/', AttendanceExportView.as_view(),    name='attendance-export'),
]
