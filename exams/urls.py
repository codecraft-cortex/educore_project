from django.urls import path
from .views import (
    SalleListCreateView, SalleDetailView,
    ExamSessionListCreateView, ExamSessionDetailView,
    EpreuveListCreateView, EpreuveDetailView,
    ConvocationView, ConflictsView,
    EmploiDuTempsListCreateView, EmploiDuTempsDetailView,
    ExportEmploiDuTempsView,
)

urlpatterns = [
    # Salles
    path('salles/',           SalleListCreateView.as_view(),       name='salle-list'),
    path('salles/<int:pk>/',  SalleDetailView.as_view(),           name='salle-detail'),

    # Sessions d'examen
    path('sessions/',           ExamSessionListCreateView.as_view(), name='session-list'),
    path('sessions/<int:pk>/',  ExamSessionDetailView.as_view(),     name='session-detail'),

    # Épreuves
    path('epreuves/',           EpreuveListCreateView.as_view(),     name='epreuve-list'),
    path('epreuves/<int:pk>/',  EpreuveDetailView.as_view(),         name='epreuve-detail'),

    # Convocations PDF
    path('epreuves/<int:epreuve_id>/convocation/<int:student_id>/',
         ConvocationView.as_view(), name='convocation'),

    # Détection conflits
    path('conflicts/', ConflictsView.as_view(), name='conflicts'),

    # Emploi du temps
    path('emploi-du-temps/',           EmploiDuTempsListCreateView.as_view(), name='edt-list'),
    path('emploi-du-temps/<int:pk>/',  EmploiDuTempsDetailView.as_view(),     name='edt-detail'),
    path('emploi-du-temps/export/',    ExportEmploiDuTempsView.as_view(),     name='edt-export'),
]
