from datetime import datetime
import logging

from django.http import HttpResponse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_audit
from core.permissions import IsAccountant, IsSchoolAdmin
from superadmin.permissions import IsSuperAdmin
from accounting.models import LedgerEntry
from accounting.serializers import LedgerEntrySerializer
from accounting.services import platform_accounting_summary, school_accounting_summary
from accounting.exports import (
    export_accounting_excel,
    export_accounting_pdf,
    export_accounting_word,
)

logger = logging.getLogger('educore')


def _parse_dates(request):
    raw_from = request.query_params.get('date_from') or request.data.get('date_from')
    raw_to = request.query_params.get('date_to') or request.data.get('date_to')
    date_from = date_to = None
    try:
        if raw_from:
            date_from = datetime.strptime(str(raw_from)[:10], '%Y-%m-%d').date()
        if raw_to:
            date_to = datetime.strptime(str(raw_to)[:10], '%Y-%m-%d').date()
    except (ValueError, TypeError) as exc:
        raise ValidationError({'error': 'Format de date invalide (attendu : YYYY-MM-DD).'}) from exc
    return date_from, date_to


class SchoolAccountingSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        date_from, date_to = _parse_dates(request)
        summary = school_accounting_summary(request.school, date_from, date_to)
        return Response(summary)


class SchoolLedgerListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        date_from, date_to = _parse_dates(request)
        qs = LedgerEntry.objects.filter(
            school=request.school, scope=LedgerEntry.SCOPE_SCHOOL,
        ).order_by('-entry_date', '-id')
        if date_from:
            qs = qs.filter(entry_date__gte=date_from)
        if date_to:
            qs = qs.filter(entry_date__lte=date_to)
        return Response(LedgerEntrySerializer(qs[:500], many=True).data)

    def post(self, request):
        if not IsSchoolAdmin().has_permission(request, self):
            # comptable peut aussi saisir
            pass
        ser = LedgerEntrySerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=400)
        entry = ser.save(
            school=request.school,
            scope=LedgerEntry.SCOPE_SCHOOL,
            created_by=request.user,
        )
        return Response(LedgerEntrySerializer(entry).data, status=201)


class SchoolLedgerDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def delete(self, request, pk):
        try:
            entry = LedgerEntry.objects.get(
                pk=pk, school=request.school, scope=LedgerEntry.SCOPE_SCHOOL,
            )
        except LedgerEntry.DoesNotExist:
            return Response({'error': 'Écriture introuvable.'}, status=404)
        log_audit(
            action='ledger_entry_delete',
            actor=request.user,
            school=request.school,
            entity_type='ledger_entry',
            entity_id=entry.id,
            summary=f'Deleted ledger entry #{entry.id} ({entry.amount})',
            request=request,
        )
        entry.delete()
        return Response(status=204)


class SchoolAccountingExportView(APIView):
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        fmt = (request.query_params.get('format') or 'excel').lower()
        date_from, date_to = _parse_dates(request)
        summary = school_accounting_summary(request.school, date_from, date_to)
        qs = LedgerEntry.objects.filter(
            school=request.school, scope=LedgerEntry.SCOPE_SCHOOL,
        ).order_by('-entry_date')
        if date_from:
            qs = qs.filter(entry_date__gte=date_from)
        if date_to:
            qs = qs.filter(entry_date__lte=date_to)
        entries = list(qs[:500])
        title = f"Comptabilité — {request.school.name}"
        try:
            if fmt == 'pdf':
                payload = export_accounting_pdf(summary, entries, title=title, school=request.school)
                ctype = 'application/pdf'
                filename = 'comptabilite.pdf'
            elif fmt in ('word', 'docx'):
                payload = export_accounting_word(summary, entries, title=title, school=request.school)
                ctype = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                filename = 'comptabilite.docx'
            else:
                payload = export_accounting_excel(summary, entries, title=title)
                ctype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                filename = 'comptabilite.xlsx'
        except Exception as exc:
            logger.exception("Échec de l'export comptable école: %s", exc)
            return Response(
                {'error': "Échec lors de la génération de l'export comptable."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        response = HttpResponse(payload, content_type=ctype)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class PlatformAccountingSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        date_from, date_to = _parse_dates(request)
        return Response(platform_accounting_summary(date_from, date_to))


class PlatformLedgerListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        date_from, date_to = _parse_dates(request)
        qs = LedgerEntry.objects.filter(
            scope=LedgerEntry.SCOPE_PLATFORM, school__isnull=True,
        ).order_by('-entry_date', '-id')
        if date_from:
            qs = qs.filter(entry_date__gte=date_from)
        if date_to:
            qs = qs.filter(entry_date__lte=date_to)
        return Response(LedgerEntrySerializer(qs[:500], many=True).data)

    def post(self, request):
        ser = LedgerEntrySerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=400)
        entry = ser.save(
            school=None,
            scope=LedgerEntry.SCOPE_PLATFORM,
            created_by=request.user,
        )
        return Response(LedgerEntrySerializer(entry).data, status=201)


class PlatformLedgerDetailView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def delete(self, request, pk):
        try:
            entry = LedgerEntry.objects.get(
                pk=pk, scope=LedgerEntry.SCOPE_PLATFORM, school__isnull=True,
            )
        except LedgerEntry.DoesNotExist:
            return Response({'error': 'Écriture introuvable.'}, status=404)
        log_audit(
            action='platform_ledger_delete',
            actor=request.user,
            entity_type='ledger_entry',
            entity_id=entry.id,
            summary=f'Deleted platform ledger entry #{entry.id}',
            request=request,
        )
        entry.delete()
        return Response(status=204)


class PlatformAccountingExportView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        fmt = (request.query_params.get('format') or 'excel').lower()
        date_from, date_to = _parse_dates(request)
        summary = platform_accounting_summary(date_from, date_to)
        qs = LedgerEntry.objects.filter(
            scope=LedgerEntry.SCOPE_PLATFORM, school__isnull=True,
        ).order_by('-entry_date')
        if date_from:
            qs = qs.filter(entry_date__gte=date_from)
        if date_to:
            qs = qs.filter(entry_date__lte=date_to)
        entries = list(qs[:500])
        title = 'Comptabilité plateforme EduCore'
        try:
            if fmt == 'pdf':
                payload = export_accounting_pdf(summary, entries, title=title)
                ctype = 'application/pdf'
                filename = 'comptabilite_plateforme.pdf'
            elif fmt in ('word', 'docx'):
                payload = export_accounting_word(summary, entries, title=title)
                ctype = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                filename = 'comptabilite_plateforme.docx'
            else:
                payload = export_accounting_excel(summary, entries, title=title)
                ctype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                filename = 'comptabilite_plateforme.xlsx'
        except Exception as exc:
            logger.exception("Échec de l'export comptable plateforme: %s", exc)
            return Response(
                {'error': "Échec lors de la génération de l'export comptable."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        response = HttpResponse(payload, content_type=ctype)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
