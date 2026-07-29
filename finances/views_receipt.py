"""
Gescole – Vues de génération de reçus PDF
"""
import logging
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny

from core.permissions import IsAccountant
from .models import Transaction
from .receipt import generate_receipt_pdf

logger = logging.getLogger('gescole')


class DownloadReceiptView(APIView):
    """Télécharger le reçu PDF d'une transaction."""
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request, pk):
        try:
            tx = Transaction.objects.for_school(request.school).select_related(
                'student', 'student__classe',
                'fee_type', 'school', 'recorded_by'
            ).get(pk=pk)
        except Transaction.DoesNotExist:
            from rest_framework.response import Response
            return Response({"error": "Transaction introuvable."}, status=404)

        pdf_bytes = generate_receipt_pdf(tx)

        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = (
            f'attachment; filename="recu_{tx.receipt_number}.pdf"'
        )
        logger.info(f"[Receipt] PDF téléchargé : {tx.receipt_number}")
        return response


class PublicDownloadReceiptView(APIView):
    """Télécharger un reçu PDF publiquement via UUID (depuis QR code)."""
    permission_classes = [AllowAny]
    throttle_scope     = 'public'

    def get(self, request, uuid):
        try:
            tx = Transaction.objects.select_related(
                'student', 'student__classe',
                'fee_type', 'school', 'recorded_by'
            ).get(uuid=uuid)
        except Transaction.DoesNotExist:
            from rest_framework.response import Response
            return Response({"error": "Reçu introuvable."}, status=404)

        pdf_bytes = generate_receipt_pdf(tx)

        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = (
            f'inline; filename="recu_{tx.receipt_number}.pdf"'
        )
        return response
