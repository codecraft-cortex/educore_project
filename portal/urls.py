from django.urls import path

from .views import (
    PortalAttendanceView,
    PortalBulletinDownloadView,
    PortalBulletinsView,
    PortalGradesView,
    PortalInviteView,
    PortalLinkView,
    PortalMeView,
    PortalPaymentsView,
)

urlpatterns = [
    path('me/', PortalMeView.as_view(), name='portal-me'),
    path('grades/', PortalGradesView.as_view(), name='portal-grades'),
    path('attendance/', PortalAttendanceView.as_view(), name='portal-attendance'),
    path('payments/', PortalPaymentsView.as_view(), name='portal-payments'),
    path('bulletins/', PortalBulletinsView.as_view(), name='portal-bulletins'),
    path('bulletins/<int:pk>/download/', PortalBulletinDownloadView.as_view(), name='portal-bulletin-download'),
    path('link/', PortalLinkView.as_view(), name='portal-link'),
    path('invite/', PortalInviteView.as_view(), name='portal-invite'),
]
