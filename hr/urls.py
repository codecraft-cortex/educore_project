"""
Gescole – URLs RH
"""
from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import (
    PersonnelViewSet,
    ContratViewSet,
    AbsencePersonnelViewSet,
    FichePaieViewSet
)

router = SimpleRouter()
router.register(r'personnel', PersonnelViewSet, basename='personnel')
router.register(r'contrats', ContratViewSet, basename='contrat')
router.register(r'absences', AbsencePersonnelViewSet, basename='absence')
router.register(r'paie', FichePaieViewSet, basename='fichepaie')

urlpatterns = router.urls
