"""
EduCore – Vues (Views) Stocks
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets, filters, status
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsAccountant
from .models import ArticleStock, MouvementStock
from .serializers import ArticleStockSerializer, MouvementStockSerializer
from .services import (
    apply_mouvement_create,
    apply_mouvement_update,
    apply_mouvement_delete,
)


def _validation_response(exc: DjangoValidationError):
    if hasattr(exc, 'messages'):
        detail = exc.messages
    else:
        detail = [str(exc)]
    return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)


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

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        mouvement = MouvementStock(
            school=request.school,
            enregistre_par=request.user,
            **serializer.validated_data,
        )
        try:
            apply_mouvement_create(mouvement)
        except DjangoValidationError as exc:
            return _validation_response(exc)
        out = self.get_serializer(mouvement)
        return Response(out.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        previous = {
            'article_id': instance.article_id,
            'type_mvt': instance.type_mvt,
            'quantite': instance.quantite,
        }
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        for attr, value in serializer.validated_data.items():
            setattr(instance, attr, value)
        try:
            apply_mouvement_update(instance, previous=previous)
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(self.get_serializer(instance).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            apply_mouvement_delete(instance)
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(status=status.HTTP_204_NO_CONTENT)
