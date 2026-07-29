from django.urls import path
from .views import (
    NiveauListCreateView, NiveauDetailView,
    SerieListCreateView,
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

    # Classes
    path('classes/',          ClasseListCreateView.as_view(),  name='classe-list'),
    path('classes/<int:pk>/', ClasseDetailView.as_view(),      name='classe-detail'),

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
