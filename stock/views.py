"""
Gescole – Vues (Views) Stocks
"""
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsSchoolAdmin, IsAccountant
from .models import ArticleStock, MouvementStock
from .serializers import ArticleStockSerializer, MouvementStockSerializer


class ArticleStockViewSet(viewsets.ModelViewSet):
    """
    CRUD pour les articles en stock.
    """
    permission_classes = [IsAuthenticated, IsAccountant]
    serializer_class = ArticleStockSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'reference', 'description']
    filterset_fields = ['categorie', 'is_active']
    ordering_fields = ['nom', 'quantite_actuelle']
    ordering = ['nom']

    def get_queryset(self):
        return ArticleStock.objects.for_school(self.request.school)

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)


class MouvementStockViewSet(viewsets.ModelViewSet):
    """
    CRUD pour les mouvements de stock.
    """
    permission_classes = [IsAuthenticated, IsAccountant]
    serializer_class = MouvementStockSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['article', 'type_mvt']
    ordering_fields = ['date_mvt']
    ordering = ['-date_mvt']

    def get_queryset(self):
        return MouvementStock.objects.for_school(self.request.school)

    def perform_create(self, serializer):
        # L'utilisateur courant est enregistré comme auteur du mouvement
        serializer.save(school=self.request.school, enregistre_par=self.request.user)
