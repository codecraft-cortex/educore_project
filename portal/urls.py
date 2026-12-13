from django.urls import path

from .views import (
    PortalAttendanceView,
    PortalArchiveDossierView, PortalArchiveHonorRollDownloadView,
    PortalArchiveStudentsView, PortalArchiveYearsView,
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
    path('archives/', PortalArchiveYearsView.as_view(), name='portal-archive-years'),
    path('archives/<str:year>/students/', PortalArchiveStudentsView.as_view(), name='portal-archive-students'),
    path('archives/<str:year>/', PortalArchiveDossierView.as_view(), name='portal-archive-dossier'),
    path('archives/honor-roll/<int:pk>/download/', PortalArchiveHonorRollDownloadView.as_view(), name='portal-archive-honor-roll-download'),
    path('link/', PortalLinkView.as_view(), name='portal-link'),
    path('invite/', PortalInviteView.as_view(), name='portal-invite'),
]
