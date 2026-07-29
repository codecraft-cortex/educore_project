"""
Gescole – Vues (Views) Stocks
"""
from rest_framework import filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import IsAuthenticated
from core.api import SchoolScopedModelViewSet
from core.permissions import IsSchoolAdmin, IsAccountant
from .models import ArticleStock, MouvementStock
from .serializers import ArticleStockSerializer, MouvementStockSerializer


class ArticleStockViewSet(SchoolScopedModelViewSet):
    """
    CRUD pour les articles en stock.
    """
    model = ArticleStock
    permission_classes = [IsAuthenticated, IsAccountant]
    serializer_class = ArticleStockSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'reference', 'description']
    filterset_fields = ['categorie', 'is_active']
    ordering_fields = ['nom', 'quantite_actuelle']
    ordering = ['nom']


class MouvementStockViewSet(SchoolScopedModelViewSet):
    """
    CRUD pour les mouvements de stock.
    """
    model = MouvementStock
    permission_classes = [IsAuthenticated, IsAccountant]
    serializer_class = MouvementStockSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['article', 'type_mvt']
    ordering_fields = ['date_mvt']
    ordering = ['-date_mvt']

    def perform_create(self, serializer):
        # L'utilisateur courant est enregistré comme auteur du mouvement
        serializer.save(school=self.request.school, enregistre_par=self.request.user)
