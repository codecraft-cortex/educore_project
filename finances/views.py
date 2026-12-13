"""
EduCore – Vues Finances
"""
import calendar
import logging
from datetime import date

from django.http import HttpResponse
from django.db import IntegrityError
from django.db.models import Sum, Count, Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework import status

from core.permissions import IsAccountant, IsSchoolAdmin
from core.security import capped_search, safe_int
from core.serializers import ImportExcelFileSerializer
from schools.academic_year import resolve_current_year
from students.models import Student
from .models import FeeType, Transaction
from .services import ensure_default_fee_types
from .services.pension import (
    payable_fee_types_qs,
    student_fee_balances,
)
from .excel_import import generate_fee_types_template, import_fee_types_from_file
from .serializers import (
    FeeTypeSerializer,
    TransactionListSerializer,
    TransactionDetailSerializer,
    CreateTransactionSerializer,
    CancelTransactionSerializer,
)

logger = logging.getLogger('educore')


# ─────────────────────────────────────────────
# Types de frais
# ─────────────────────────────────────────────
class FeeTypeListCreateView(APIView):
    """GET : comptable+ ; POST : admin uniquement."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsAccountant()]

    def get(self, request):
        # Admin / comptable : amorcer des types de frais si l'école n'en a aucun
        # (sinon impossible d'enregistrer un paiement).
        if not FeeType.objects.for_school(request.school).exists():
            ensure_default_fee_types(request.school)

        payable = request.query_params.get('payable')
        if payable is not None and payable.lower() == 'true':
            qs = payable_fee_types_qs(request.school, active_only=False)
        else:
            # Liste admin : racines uniquement (+ tranches via nested installments)
            qs = (
                FeeType.objects.for_school(request.school)
                .filter(parent__isnull=True)
                .prefetch_related(
                    'installments',
                    'class_amounts',
                    'class_amounts__classe',
                    'niveau_amounts',
                    'niveau_amounts__niveau',
                )
            )

        active = request.query_params.get('active')
        if active is not None:
            qs = qs.filter(is_active=active.lower() == 'true')
            if payable is None or payable.lower() != 'true':
                # Prefetch already loaded; filter installments in serializer if needed
                pass

        return Response(FeeTypeSerializer(qs, many=True).data)

    def post(self, request):
        serializer = FeeTypeSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        serializer.save(school=request.school)
        return Response(serializer.data, status=201)


class FeeGridAuditView(APIView):
    """Journal d'audit de la grille de frais (lecture : admin uniquement)."""

    def get_permissions(self):
        return [IsAuthenticated(), IsSchoolAdmin()]

    def get(self, request):
        from .models import FeeAuditLog

        qs = (
            FeeAuditLog.objects.for_school(request.school)
            .select_related('fee_type', 'changed_by')
        )
        fee_type_id = request.query_params.get('fee_type')
        if fee_type_id:
            qs = qs.filter(fee_type_id=fee_type_id)
        action = request.query_params.get('action')
        if action:
            qs = qs.filter(action=action)

        try:
            limit = min(int(request.query_params.get('limit', 100)), 500)
        except (TypeError, ValueError):
            limit = 100

        rows = [
            {
                'id': log.id,
                'created_at': log.created_at.isoformat(),
                'fee_type_id': log.fee_type_id,
                'fee_name': log.fee_name,
                'action': log.action,
                'target': log.target,
                'target_id': log.target_id,
                'old_value': log.old_value,
                'new_value': log.new_value,
                'changed_by': (
                    (log.changed_by.get_full_name() or log.changed_by.username)
                    if log.changed_by_id
                    else ''
                ),
            }
            for log in qs[:limit]
        ]
        return Response({'count': len(rows), 'results': rows})


class FeeTypeDetailView(APIView):
    """GET : comptable+ ; PATCH/DELETE : admin."""

    def get_permissions(self):
        if self.request.method in ('PATCH', 'PUT', 'DELETE'):
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsAccountant()]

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


class StudentFeeBalancesView(APIView):
    """Soldes dus / payés / reste par type de frais payable pour un élève."""
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request, student_id):
        try:
            student = Student.objects.for_school(request.school).get(
                pk=student_id, is_active=True,
            )
        except Student.DoesNotExist:
            return Response({"error": "Élève introuvable."}, status=404)
        return Response({
            'student_id': student.id,
            'balances': student_fee_balances(request.school, student),
        })


class RecurringFeesChecklistView(APIView):
    """
    Checklist mensuelle : élèves actifs × frais récurrents.
    Indique qui a déjà un paiement confirmé sur le mois (pas de création auto de TX).
    """
    permission_classes = [IsAuthenticated, IsAccountant]

    def get(self, request):
        today = date.today()
        try:
            year = int(request.query_params.get('year') or today.year)
            month = int(request.query_params.get('month') or today.month)
        except (TypeError, ValueError):
            return Response({"error": "year et month doivent être des entiers."}, status=400)
        if month < 1 or month > 12 or year < 2000 or year > 2100:
            return Response({"error": "Période invalide."}, status=400)

        last_day = calendar.monthrange(year, month)[1]
        period_start = date(year, month, 1)
        period_end = date(year, month, last_day)

        fees = list(
            FeeType.objects.for_school(request.school).filter(
                is_active=True, is_recurring=True,
            ).order_by('name')
        )
        students = list(
            Student.objects.for_school(request.school).filter(
                status='active', is_active=True,
            ).select_related('classe').order_by('nom', 'prenom')
        )

        paid_pairs = set(
            Transaction.objects.for_school(request.school)
            .confirmed_payments()
            .filter(
                fee_type_id__in=[f.id for f in fees] or [-1],
                created_at__date__gte=period_start,
                created_at__date__lte=period_end,
            )
            .values_list('student_id', 'fee_type_id')
        )

        unpaid = []
        paid_count = 0
        for student in students:
            for fee in fees:
                is_paid = (student.id, fee.id) in paid_pairs
                if is_paid:
                    paid_count += 1
                else:
                    from finances.services.pension import resolve_fee_amount
                    unpaid.append({
                        'student_id': student.id,
                        'student_name': student.nom_complet,
                        'matricule': student.matricule,
                        'classe': student.classe.nom if student.classe_id else None,
                        'fee_type_id': fee.id,
                        'fee_type_name': fee.name,
                        'amount': str(resolve_fee_amount(fee, student=student)),
                        'is_paid': False,
                    })

        expected = len(students) * len(fees)
        return Response({
            'year': year,
            'month': month,
            'period_start': period_start.isoformat(),
            'period_end': period_end.isoformat(),
            'recurring_fee_count': len(fees),
            'student_count': len(students),
            'expected_count': expected,
            'paid_count': paid_count,
            'unpaid_count': len(unpaid),
            'unpaid': unpaid[:500],
            'truncated': len(unpaid) > 500,
        })


# ─────────────────────────────────────────────
# Transactions
# ─────────────────────────────────────────────
class TransactionListCreateView(APIView):
    """GET : comptable+ ; POST : admin ou comptable."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsAccountant()]
        return [IsAuthenticated(), IsAccountant()]

    def get(self, request):
        qs = (
            Transaction.objects.for_school(request.school)
            .select_related('student', 'fee_type', 'recorded_by')
            # Les « transactions récentes » : les plus d'abord. Sans cet
            # ordre explicite, Meta.ordering = ['created_at'] (croissant)
            # faisait remonter la page 1 = les plus anciennes.
            .order_by('-created_at', '-id')
        )

        # Filtres
        student_id = (
            request.query_params.get('student')
            or request.query_params.get('student_id')
        )
        if student_id:
            qs = qs.filter(student_id=student_id)

        fee_type_id = request.query_params.get('fee_type')
        if fee_type_id:
            qs = qs.filter(fee_type_id=fee_type_id)

        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        # Recherche (référence reçu / élève) côté serveur : le front ne
        # filtre que la page chargée, une transaction plus ancienne serait
        # introuvable.
        search = capped_search(request.query_params.get('search'))
        if search:
            qs = qs.filter(
                Q(receipt_number__icontains=search)
                | Q(student__nom__icontains=search)
                | Q(student__prenom__icontains=search)
                | Q(student__matricule__icontains=search)
            )

        year = request.query_params.get('year') or resolve_current_year(request.school)
        qs = qs.filter(academic_year=year)

        date_from = request.query_params.get('date_from')
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)

        date_to = request.query_params.get('date_to')
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)

        # Statistiques globales
        stats = qs.confirmed_payments().aggregate(
            total_amount=Sum('amount'),
            total_count=Count('id'),
        )

        # Pagination
        page      = safe_int(request.query_params.get('page', 1), default=1, min_val=1, max_val=10000)
        page_size = safe_int(request.query_params.get('page_size', 25), default=25, min_val=1, max_val=200)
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

        # Idempotence : offline_uuid = clé de déduplication. Une transaction
        # existe déjà pour cette clé (retry réseau, double flush offline,
        # double requête concurrente) → on renvoie l'existante, JAMAIS un
        # second débit.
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
        from finances.services import TransactionService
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
        except IntegrityError:
            # Course concurrente : la contrainte unique
            # (school, offline_uuid) a bloqué le doublon → recharger et
            # renvoyer la transaction déjà créée.
            if not offline_uuid:
                raise
            existing = Transaction.objects.for_school(request.school).filter(
                offline_uuid=offline_uuid
            ).first()
            if existing is None:
                raise
            logger.warning(
                "[Finance] Transaction dupliquée bloquée par la contrainte "
                "d'idempotence : %s | offline_uuid=%s",
                request.school.name, offline_uuid,
            )
            return Response(
                TransactionDetailSerializer(existing).data,
                status=409,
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
    """Annulation d'une transaction (crée une TX REVERSAL, jamais de DELETE)."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request, pk):
        try:
            tx = Transaction.objects.for_school(request.school).get(pk=pk)
        except Transaction.DoesNotExist:
            return Response({"error": "Transaction introuvable."}, status=404)

        if tx.status == 'cancelled':
            return Response({"error": "Cette transaction est déjà annulée."}, status=400)

        # Vérification stricte du mot de passe admin avant annulation de reçu
        admin_password = (
            request.data.get('admin_password') or request.data.get('password') or ''
        ).strip()
        if not admin_password or not request.user.check_password(admin_password):
            from core.audit import log_audit
            log_audit(
                action='sensitive_action_failed_password',
                actor=request.user,
                school=request.school,
                entity_type='transaction',
                entity_id=tx.id,
                summary=f"Échec annulation reçu #{tx.receipt_number} : mot de passe admin incorrect",
                request=request,
            )
            return Response(
                {
                    "error": (
                        "Mot de passe administrateur incorrect. "
                        "L'annulation d'un reçu exige votre mot de passe pour des raisons de sécurité anti-fraude."
                    )
                },
                status=403,
            )

        serializer = CancelTransactionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        from finances.services import TransactionService
        try:
            reversal = TransactionService.cancel(
                original_tx  = tx,
                cancelled_by = request.user,
                reason       = serializer.validated_data.get('reason', ''),
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        tx.refresh_from_db()
        logger.info(f"[Finance] Transaction annulée : {tx.receipt_number} | {request.school.name}")

        from core.audit import log_audit
        log_audit(
            action='cancel_transaction_receipt',
            actor=request.user,
            school=request.school,
            entity_type='transaction',
            entity_id=tx.id,
            summary=f"Annulation reçu #{tx.receipt_number} ({tx.amount} FCFA) : {serializer.validated_data.get('reason', '')}",
            diff={'receipt_number': tx.receipt_number, 'amount': tx.amount, 'reason': serializer.validated_data.get('reason', '')},
            request=request,
        )
        return Response({
            "message":        f"Transaction #{tx.receipt_number} annulée — REVERSAL créé (aucune suppression).",
            "original_tx":    TransactionDetailSerializer(tx).data,
            "reversal_tx":    TransactionDetailSerializer(reversal).data,
            "corrective_tx":  TransactionDetailSerializer(reversal).data,  # alias rétrocompat
        })


# ─────────────────────────────────────────────
# Vérification publique (QR code / n° reçu)
# ─────────────────────────────────────────────
class PublicVerifyReceiptView(APIView):
    """GET /api/verify/<uuid>/ — vérification par UUID (QR code)."""
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'public_verify'

    def get(self, request, uuid):
        from finances.services import TransactionService
        result = TransactionService.verify_single(uuid=uuid, public=True)
        code = 200 if result.get('valid') else 404
        return Response(result, status=code)


class PublicVerifyLookupView(APIView):
    """
    GET /api/verify/lookup/?q=<uuid|n° reçu|URL>
    Module Vérification : saisie manuelle ou scan.
    """
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'public_verify'

    def get(self, request):
        from finances.services import TransactionService
        q = request.query_params.get('q') or request.query_params.get('receipt') or ''
        result = TransactionService.verify_lookup(q, public=True)
        code = 200 if result.get('valid') else 404
        return Response(result, status=code)


class PublicKeyView(APIView):
    """
    GET /api/verify/public-key/ — clé publique PEM pour audit hors-ligne.
    """
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'public_verify'

    def get(self, request):
        from django.conf import settings
        from django.http import HttpResponse
        path = getattr(settings, 'EDUCORE_PUBLIC_KEY_PATH', '/etc/educore/public_key.pem')
        try:
            with open(path, 'rb') as f:
                pem = f.read()
        except FileNotFoundError:
            return Response(
                {"error": "Clé publique indisponible sur ce serveur."},
                status=503,
            )
        return HttpResponse(
            pem,
            content_type='application/x-pem-file',
            headers={
                'Content-Disposition': 'attachment; filename="educore_public_key.pem"',
            },
        )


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
        year = request.query_params.get('year') or resolve_current_year(request.school)
        qs   = (
            Transaction.objects.for_school(request.school)
            .confirmed_payments()
            .filter(academic_year=year)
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


class ImportFeeTypesView(APIView):
    """Import Excel types de frais — admin et comptable."""
    permission_classes = [IsAuthenticated, IsAccountant]

    def post(self, request):
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        result = import_fee_types_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            maj_existants=maj,
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        excel_bytes = generate_fee_types_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_fee_types.xlsx"'
        return response
