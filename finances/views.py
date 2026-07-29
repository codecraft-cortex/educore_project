"""
Gescole – Vues Finances
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status
from django.db.models import Sum, Count, Q

from core.params import parse_int_param
from core.permissions import IsAccountant, IsSchoolAdmin
from .models import FeeType, Transaction
from .serializers import (
    FeeTypeSerializer,
    TransactionListSerializer,
    TransactionDetailSerializer,
    CreateTransactionSerializer,
    CancelTransactionSerializer,
)

logger = logging.getLogger('gescole')


# ─────────────────────────────────────────────
# Types de frais
# ─────────────────────────────────────────────
class FeeTypeListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        qs = FeeType.objects.for_school(request.school)
        active = request.query_params.get('active')
        if active is not None:
            qs = qs.filter(is_active=active.lower() == 'true')
        return Response(FeeTypeSerializer(qs, many=True).data)

    def post(self, request):
        serializer = FeeTypeSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        serializer.save(school=request.school)
        return Response(serializer.data, status=201)


class FeeTypeDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def _get(self, pk, school):
        try:
            return FeeType.objects.for_school(school).get(pk=pk)
        except FeeType.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Type de frais introuvable."}, status=404)
        return Response(FeeTypeSerializer(obj).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Type de frais introuvable."}, status=404)
        serializer = FeeTypeSerializer(obj, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Type de frais introuvable."}, status=404)
        if obj.transactions.exists():
            # Ne pas supprimer, juste désactiver
            obj.is_active = False
            obj.save()
            return Response({"message": "Type de frais désactivé (des transactions existent)."})
        obj.delete()
        return Response(status=204)


# ─────────────────────────────────────────────
# Transactions
# ─────────────────────────────────────────────
class TransactionListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        qs = Transaction.objects.for_school(request.school).select_related(
            'student', 'fee_type', 'recorded_by'
        )

        # Filtres
        student_id = request.query_params.get('student')
        if student_id:
            qs = qs.filter(student_id=student_id)

        fee_type_id = request.query_params.get('fee_type')
        if fee_type_id:
            qs = qs.filter(fee_type_id=fee_type_id)

        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        year = request.query_params.get('year', request.school.current_year)
        qs = qs.filter(academic_year=year)

        date_from = request.query_params.get('date_from')
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)

        date_to = request.query_params.get('date_to')
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)

        # Statistiques globales
        stats = qs.filter(status='confirmed').aggregate(
            total_amount=Sum('amount'),
            total_count=Count('id'),
        )

        # Pagination
        page      = parse_int_param(request.query_params.get('page'), 1, 'page')
        page_size = parse_int_param(
            request.query_params.get('page_size'), 25, 'page_size', maximum=200
        )
        total     = qs.count()
        start     = (page - 1) * page_size

        return Response({
            'count':        total,
            'page':         page,
            'pages':        (total + page_size - 1) // page_size,
            'total_amount': stats['total_amount'] or 0,
            'total_count':  stats['total_count'] or 0,
            'results':      TransactionListSerializer(qs[start:start+page_size], many=True).data,
        })

    def post(self, request):
        serializer = CreateTransactionSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        data = serializer.validated_data

        # Vérifier la déduplication hors-ligne
        offline_uuid = data.get('offline_uuid')
        if offline_uuid:
            existing = Transaction.objects.for_school(request.school).filter(
                offline_uuid=offline_uuid
            ).first()
            if existing:
                return Response(
                    TransactionDetailSerializer(existing).data,
                    status=409  # Conflict → déjà synchronisé
                )

        # Importer le service de traçabilité (étape 5)
        from finances.services import SignatureUnavailable, TransactionService
        from students.models import Student

        student  = Student.objects.for_school(request.school).get(pk=data['student_id'])
        fee_type = FeeType.objects.for_school(request.school).get(pk=data['fee_type_id'])

        try:
            tx = TransactionService.create(
                school          = request.school,
                student         = student,
                fee_type        = fee_type,
                amount          = data['amount'],
                payment_method  = data['payment_method'],
                recorded_by     = request.user,
                notes           = data.get('notes', ''),
                offline_uuid    = offline_uuid,
            )
        except SignatureUnavailable as e:
            logger.error(f"[Finance] Transaction refusée (signature indisponible) : {e}")
            return Response(
                {"error": "Signature des transactions indisponible — contactez l'administrateur."},
                status=503,
            )

        logger.info(f"[Finance] Transaction créée : {tx.receipt_number} | {request.school.name}")
        return Response(TransactionDetailSerializer(tx).data, status=201)


class TransactionDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def _get(self, pk, school):
        try:
            return Transaction.objects.for_school(school).select_related(
                'student', 'fee_type', 'recorded_by'
            ).get(pk=pk)
        except Transaction.DoesNotExist:
            return None

    def get(self, request, pk):
        tx = self._get(pk, request.school)
        if not tx:
            return Response({"error": "Transaction introuvable."}, status=404)
        return Response(TransactionDetailSerializer(tx).data)


class CancelTransactionView(APIView):
    """Annulation d'une transaction (crée une transaction corrective)."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request, pk):
        try:
            tx = Transaction.objects.for_school(request.school).get(pk=pk)
        except Transaction.DoesNotExist:
            return Response({"error": "Transaction introuvable."}, status=404)

        if tx.status == 'cancelled':
            return Response({"error": "Cette transaction est déjà annulée."}, status=400)

        serializer = CancelTransactionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        from finances.services import TransactionService
        try:
            corrective = TransactionService.cancel(
                original_tx  = tx,
                cancelled_by = request.user,
                reason       = serializer.validated_data.get('reason', ''),
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        logger.info(f"[Finance] Transaction annulée : {tx.receipt_number} | {request.school.name}")
        return Response({
            "message":        f"Transaction #{tx.receipt_number} annulée avec succès.",
            "corrective_tx":  TransactionDetailSerializer(corrective).data,
        })


# ─────────────────────────────────────────────
# Vérification publique (QR code)
# ─────────────────────────────────────────────
class PublicVerifyReceiptView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, uuid):
        from finances.services import TransactionService
        result = TransactionService.verify_single(uuid)
        code   = 200 if result.get('valid') else 404
        return Response(result, status=code)


class VerifyChainView(APIView):
    """Vérification complète de la chaîne — admin école seulement."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        from finances.services import TransactionService
        result = TransactionService.verify_chain(request.school)
        return Response(result)


# ─────────────────────────────────────────────
# Tableau de bord financier
# ─────────────────────────────────────────────
class FinanceDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        year = request.query_params.get('year', request.school.current_year)
        qs   = Transaction.objects.for_school(request.school).filter(
            academic_year=year, status='confirmed'
        )

        # Total par type de frais
        by_fee_type = qs.values('fee_type__name').annotate(
            total=Sum('amount'), count=Count('id')
        ).order_by('-total')

        # Total par mois
        from django.db.models.functions import TruncMonth
        by_month = qs.annotate(month=TruncMonth('created_at')).values('month').annotate(
            total=Sum('amount'), count=Count('id')
        ).order_by('month')

        return Response({
            'year':          year,
            'total_collected': qs.aggregate(t=Sum('amount'))['t'] or 0,
            'total_count':     qs.count(),
            'by_fee_type':     list(by_fee_type),
            'by_month':        [
                {
                    'month': item['month'].strftime('%Y-%m') if item['month'] else None,
                    'total': item['total'],
                    'count': item['count'],
                }
                for item in by_month
            ],
        })
