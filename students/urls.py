from django.urls import path
from .archive_views import (
    ArchiveStudentDossierView, ArchiveYearDetailView,
    ArchiveYearStudentsView, ArchiveYearsView,
)
from .views import (
    NiveauListCreateView, NiveauDetailView,
    SerieListCreateView, SerieDetailView,
    ClassCatalogView, SchoolClassOffersView,
    SubjectCatalogView, SchoolSubjectOffersView,
    ClasseSubjectsView, BulkAssignTeacherView,
    ClasseListCreateView, ClasseDetailView,
    MatiereListCreateView, MatiereDetailView,
    StudentListCreateView, StudentDetailView, StudentTransactionsView,
    ImportStudentsView, ExportStudentsView,
    ImportNotesView, ImportStructureView,
    ImportMatieresView, ImportPeriodesView,
    PeriodeListCreateView, PeriodeDetailView,
    NoteListCreateView, NoteDetailView, BulkNoteView,
    BulletinListView, GenerateBulletinView,
    DownloadBulletinView, BulkDownloadBulletinsView, SignBulletinView,
    HonorRollEligibleView, HonorRollIssueView,
    HonorRollListView, HonorRollDetailView, HonorRollDownloadView,
    BulkDownloadHonorRollView,
    StudentPhotoView,
    AcademicsStatsView,
    PromotionPreviewView, PromotionApplyView,
)

urlpatterns = [
    # Rubrique Archives (années terminées)
    path('archives/', ArchiveYearsView.as_view(), name='archive-years'),
    path('archives/<str:year>/', ArchiveYearDetailView.as_view(), name='archive-year-detail'),
    path('archives/<str:year>/students/', ArchiveYearStudentsView.as_view(), name='archive-year-students'),
    path('archives/<str:year>/students/<int:student_id>/', ArchiveStudentDossierView.as_view(), name='archive-student-dossier'),

    # Passage d'année scolaire
    path('promotion/preview/', PromotionPreviewView.as_view(), name='promotion-preview'),
    path('promotion/apply/',    PromotionApplyView.as_view(),    name='promotion-apply'),

    # Niveaux
    path('niveaux/',          NiveauListCreateView.as_view(),  name='niveau-list'),
    path('niveaux/<int:pk>/', NiveauDetailView.as_view(),      name='niveau-detail'),

    # Séries
    path('series/',           SerieListCreateView.as_view(),   name='serie-list'),
    path('series/<int:pk>/',  SerieDetailView.as_view(),       name='serie-detail'),

    # Catalogue / offres classes
    path('catalog/',          ClassCatalogView.as_view(),      name='class-catalog'),
    path('class-offers/',     SchoolClassOffersView.as_view(), name='class-offers'),

    # Catalogue / offres matières
    path('subject-catalog/',  SubjectCatalogView.as_view(),       name='subject-catalog'),
    path('subject-offers/',   SchoolSubjectOffersView.as_view(),  name='subject-offers'),
    path('matieres/assign-teacher/', BulkAssignTeacherView.as_view(), name='matiere-assign-teacher'),

    # Classes
    path('classes/',          ClasseListCreateView.as_view(),  name='classe-list'),
    path('classes/<int:pk>/', ClasseDetailView.as_view(),      name='classe-detail'),
    path('classes/<int:pk>/subjects/', ClasseSubjectsView.as_view(), name='classe-subjects'),

    # Matières
    path('matieres/',          MatiereListCreateView.as_view(), name='matiere-list'),
    path('matieres/<int:pk>/', MatiereDetailView.as_view(),     name='matiere-detail'),

    # Tableau d'honneur (avant les routes élèves <int:pk>/)
    path('honor-roll/eligible/',          HonorRollEligibleView.as_view(),  name='honor-roll-eligible'),
    path('honor-roll/issue/',             HonorRollIssueView.as_view(),     name='honor-roll-issue'),
    path('honor-roll/',                   HonorRollListView.as_view(),      name='honor-roll-list'),
    path('honor-roll/bulk-download/',     BulkDownloadHonorRollView.as_view(), name='honor-roll-bulk-download'),
    path('honor-roll/<int:pk>/',          HonorRollDetailView.as_view(),    name='honor-roll-detail'),
    path('honor-roll/<int:pk>/download/', HonorRollDownloadView.as_view(),  name='honor-roll-download'),

    # Élèves
    path('',                   StudentListCreateView.as_view(), name='student-list'),
    path('<int:pk>/',          StudentDetailView.as_view(),     name='student-detail'),
    path('<int:pk>/photo/',    StudentPhotoView.as_view(),      name='student-photo'),
    path('<int:pk>/paiements/', StudentTransactionsView.as_view(), name='student-transactions'),

    # Import / Export
    path('import/',  ImportStudentsView.as_view(),  name='student-import'),
    path('export/',  ExportStudentsView.as_view(),  name='student-export'),
    path('notes/import/',      ImportNotesView.as_view(),      name='note-import'),
    path('structure/import/',  ImportStructureView.as_view(),  name='structure-import'),
    path('matieres/import/',   ImportMatieresView.as_view(),   name='matiere-import'),
    path('periodes/import/',   ImportPeriodesView.as_view(),   name='periode-import'),

    # Périodes
    path('periodes/',          PeriodeListCreateView.as_view(), name='periode-list'),
    path('periodes/<int:pk>/', PeriodeDetailView.as_view(),     name='periode-detail'),

    # Notes
    path('notes/',          NoteListCreateView.as_view(), name='note-list'),
    path('notes/<int:pk>/', NoteDetailView.as_view(),     name='note-detail'),
    path('notes/bulk/',     BulkNoteView.as_view(),       name='note-bulk'),

    # Stats pédagogie
    path('academics/stats/', AcademicsStatsView.as_view(), name='academics-stats'),

    # Bulletins
    path('bulletins/',                    BulletinListView.as_view(),     name='bulletin-list'),
    path('bulletins/generate/',           GenerateBulletinView.as_view(), name='bulletin-generate'),
    path('bulletins/bulk-download/',      BulkDownloadBulletinsView.as_view(), name='bulletin-bulk-download'),
    path('bulletins/<int:pk>/download/',  DownloadBulletinView.as_view(), name='bulletin-download'),
    path('bulletins/<int:pk>/signer/',    SignBulletinView.as_view(),     name='bulletin-sign'),
]
