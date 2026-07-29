from django.urls import path
from .views import (
    AttendanceSessionListView,
    BulkAttendanceView,
    AttendanceDetailView,
)

urlpatterns = [
    path('',        BulkAttendanceView.as_view(),      name='attendance-bulk'),
    path('sessions/', AttendanceSessionListView.as_view(), name='attendance-sessions'),
    path('detail/', AttendanceDetailView.as_view(),    name='attendance-detail'),
]
