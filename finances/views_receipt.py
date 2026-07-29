"""
Gescole – Vues de génération de reçus PDF
"""
import logging
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny

from core.api import error_response, get_tenant_object
from core.http import pdf_response
from core.permissions import IsAccountant
from .models import Transaction
from .receipt import generate_receipt_pdf

logger = logging.getLogger('gescole')


class DownloadReceiptView(APIView):
    """Télécharger le reçu PDF d'une transaction."""
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request, pk):
        tx = get_tenant_object(
            Transaction, request.school, pk=pk,
            select_related=('student', 'student__classe',
                            'fee_type', 'school', 'recorded_by'),
        )
        if not tx:
            return error_response("Transaction introuvable.", 404)

        pdf_bytes = generate_receipt_pdf(tx)
        logger.info(f"[Receipt] PDF téléchargé : {tx.receipt_number}")
        return pdf_response(pdf_bytes, f"recu_{tx.receipt_number}.pdf")


class PublicDownloadReceiptView(APIView):
    """Télécharger un reçu PDF publiquement via UUID (depuis QR code)."""
    permission_classes = [AllowAny]

    def get(self, request, uuid):
        try:
            tx = Transaction.objects.select_related(
                'student', 'student__classe',
                'fee_type', 'school', 'recorded_by'
            ).get(uuid=uuid)
        except Transaction.DoesNotExist:
            return error_response("Reçu introuvable.", 404)

        pdf_bytes = generate_receipt_pdf(tx)
        return pdf_response(pdf_bytes, f"recu_{tx.receipt_number}.pdf", inline=True)
