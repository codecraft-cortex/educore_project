from django.urls import path
from .views import (
    NiveauListCreateView, NiveauDetailView,
    SerieListCreateView,
    ClassCatalogView, SchoolClassOffersView,
    SubjectCatalogView, SchoolSubjectOffersView,
    ClasseSubjectsView, BulkAssignTeacherView,
    ClasseListCreateView, ClasseDetailView,
    MatiereListCreateView, MatiereDetailView,
    StudentListCreateView, StudentDetailView, StudentTransactionsView,
    ImportStudentsView, ExportStudentsView,
    PeriodeListCreateView,
    NoteListCreateView, BulkNoteView,
    BulletinListView, GenerateBulletinView,
    DownloadBulletinView, SignBulletinView,
)

urlpatterns = [
    # Niveaux
    path('niveaux/',          NiveauListCreateView.as_view(),  name='niveau-list'),
    path('niveaux/<int:pk>/', NiveauDetailView.as_view(),      name='niveau-detail'),

    # Séries
    path('series/',           SerieListCreateView.as_view(),   name='serie-list'),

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

    # Élèves
    path('',                   StudentListCreateView.as_view(), name='student-list'),
    path('<int:pk>/',          StudentDetailView.as_view(),     name='student-detail'),
    path('<int:pk>/paiements/', StudentTransactionsView.as_view(), name='student-transactions'),

    # Import / Export
    path('import/',  ImportStudentsView.as_view(),  name='student-import'),
    path('export/',  ExportStudentsView.as_view(),  name='student-export'),

    # Périodes
    path('periodes/', PeriodeListCreateView.as_view(), name='periode-list'),

    # Notes
    path('notes/',       NoteListCreateView.as_view(), name='note-list'),
    path('notes/bulk/',  BulkNoteView.as_view(),       name='note-bulk'),

    # Bulletins
    path('bulletins/',                    BulletinListView.as_view(),     name='bulletin-list'),
    path('bulletins/generate/',           GenerateBulletinView.as_view(), name='bulletin-generate'),
    path('bulletins/<int:pk>/download/',  DownloadBulletinView.as_view(), name='bulletin-download'),
    path('bulletins/<int:pk>/signer/',    SignBulletinView.as_view(),     name='bulletin-sign'),
]
