"""
EduCore – Vues (Views) Stocks
"""
import logging
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from rest_framework import viewsets, filters, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from core.filters import CappedSearchFilter
from core.permissions import AdminWriteAccountantReadMixin, IsSchoolAdmin
from core.serializers import ImportExcelFileSerializer
from .models import ArticleStock, MouvementStock
from .serializers import ArticleStockSerializer, MouvementStockSerializer
from .excel_import import generate_stock_articles_template, import_stock_articles_from_file
from .services import (
    apply_mouvement_create,
    apply_mouvement_update,
    apply_mouvement_delete,
)

logger = logging.getLogger('educore')


def _validation_response(exc: DjangoValidationError):
    if hasattr(exc, 'messages'):
        detail = exc.messages
    else:
        detail = [str(exc)]
    return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)


class ArticleStockViewSet(AdminWriteAccountantReadMixin, viewsets.ModelViewSet):
    """
    Articles en stock — lecture comptable ; écriture admin.
    """
    serializer_class = ArticleStockSerializer
    filter_backends = [DjangoFilterBackend, CappedSearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'reference', 'description']
    filterset_fields = ['categorie', 'is_active']
    ordering_fields = ['nom', 'quantite_actuelle', 'prix_vente', 'created_at']
    ordering = ['nom']

    def get_queryset(self):
        return ArticleStock.objects.for_school(self.request.school)

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)


class MouvementStockViewSet(AdminWriteAccountantReadMixin, viewsets.ModelViewSet):
    """
    Mouvements de stock — lecture comptable (ventes / revenus) ; écriture admin.
    """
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
        data = dict(serializer.validated_data)
        student_id = request.data.get('student_id')
        fee_type_id = request.data.get('fee_type_id')
        link_finance = str(request.data.get('link_finance', '')).lower() in (
            '1', 'true', 'yes',
        )

        mouvement = MouvementStock(
            school=request.school,
            enregistre_par=request.user,
            **data,
        )
        try:
            apply_mouvement_create(mouvement)
        except DjangoValidationError as exc:
            return _validation_response(exc)

        finance_warning = None
        if (
            link_finance
            and mouvement.type_mvt == 'sortie'
            and student_id
            and fee_type_id
            and not mouvement.transaction_liee_id
        ):
            try:
                from finances.models import FeeType
                from finances.services.transaction_service import TransactionService
                from students.models import Student

                student = Student.objects.for_school(request.school).get(pk=student_id)
                fee_type = FeeType.objects.for_school(request.school).get(
                    pk=fee_type_id, is_active=True,
                )
                unit = Decimal(str(mouvement.article.prix_vente or 0))
                amount = unit * Decimal(mouvement.quantite)
                if amount <= 0:
                    amount = Decimal(str(fee_type.amount))
                tx = TransactionService.create(
                    school=request.school,
                    student=student,
                    fee_type=fee_type,
                    amount=amount,
                    payment_method=request.data.get('payment_method') or 'cash',
                    recorded_by=request.user,
                    notes=(
                        f"Vente stock: {mouvement.article.nom} × {mouvement.quantite}"
                        + (f" — {mouvement.motif}" if mouvement.motif else '')
                    ),
                )
                mouvement.transaction_liee = tx
                mouvement.save(update_fields=['transaction_liee', 'updated_at'])
            except Student.DoesNotExist:
                finance_warning = 'Élève introuvable pour la liaison finance.'
            except FeeType.DoesNotExist:
                finance_warning = 'Type de frais introuvable.'
            except Exception as exc:
                logger.exception('[Stock] Liaison finance échouée: %s', exc)
                finance_warning = f'Paiement non enregistré: {exc}'

        out = self.get_serializer(mouvement)
        payload = out.data
        if finance_warning:
            payload = {**payload, 'finance_warning': finance_warning}
        return Response(payload, status=status.HTTP_201_CREATED)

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


class ImportStockArticlesView(APIView):
    """Import Excel articles stock — admin."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        result = import_stock_articles_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            maj_existants=maj,
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        excel_bytes = generate_stock_articles_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_stock_articles.xlsx"'
        return response
