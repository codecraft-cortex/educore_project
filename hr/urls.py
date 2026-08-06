"""
EduCore – URLs RH
"""
from rest_framework.routers import SimpleRouter
from .views import (
    PersonnelViewSet,
    ContratViewSet,
    AbsencePersonnelViewSet,
    FichePaieViewSet,
    HeureEnseigneeViewSet,
)

router = SimpleRouter()
router.register(r'personnel', PersonnelViewSet, basename='personnel')
router.register(r'contrats', ContratViewSet, basename='contrat')
router.register(r'absences', AbsencePersonnelViewSet, basename='absence')
router.register(r'paie', FichePaieViewSet, basename='fichepaie')
router.register(r'heures', HeureEnseigneeViewSet, basename='heureenseignee')

urlpatterns = router.urls
