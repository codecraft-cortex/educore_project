"""Vues API DRF pour les tableaux d'honneur (éligibilité, émission, PDF)."""
"""
EduCore – Vues Students complètes
"""
import logging
from decimal import Decimal, InvalidOperation
from django.db import IntegrityError
from django.http import FileResponse, HttpResponse
from django.db.models import Q
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status

from core.media import safe_media_path, verify_student_photo_signature
from core.permissions import (
    IsSchoolAdmin, IsTeacherOrAbove, IsAccountant, IsAttendanceStaff,
    AdminWriteTeacherReadMixin, AdminWriteAttendanceReadMixin, IsAdminOrTeacher,
    IsSameSchool, IsStaffReader,
)
from core.security import capped_search, safe_int
from core.serializers import ImportExcelFileSerializer
from schools.academic_year import resolve_current_year
from .models import (
    CatalogLevel, Niveau, Serie, Classe, Matiere, Student,
    PeriodeEvaluation, Note, Bulletin, HonorRollAward,
)
from .serializers import (
    NiveauSerializer, SerieSerializer, ClasseSerializer, MatiereSerializer,
    StudentListSerializer, StudentDetailSerializer,
    PeriodeEvaluationSerializer, NoteSerializer, BulkNoteSerializer,
    BulletinSerializer, ImportCSVSerializer,
    HonorRollAwardSerializer, HonorRollIssueSerializer,
)
from .services import (
    import_students_from_file,
    export_students_to_excel,
    export_students_to_pdf,
    export_students_to_word,
    generate_excel_template,
    generate_bulletin_pdf,
    signer_bulletin,
)
from .catalog_service import list_offers, seed_catalog, serialize_catalog, sync_offers
from .subject_catalog_service import (
    list_subject_offers, seed_subject_catalog, serialize_subject_catalog,
    suggested_subjects_for_classe, sync_classe_subjects, sync_subject_offers,
)

logger = logging.getLogger('educore')


# ─────────────────────────────────────────────
# Niveaux
# ─────────────────────────────────────────────

class HonorRollEligibleView(APIView):
    """Liste les élèves éligibles (top N ou moyenne ≥ seuil) pour une classe/période."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        from decimal import Decimal
        from students.honor_roll import list_eligible_bulletins, default_reason
        from schools.document_i18n import (
            honor_roll_api_messages,
            is_document_english,
            resolve_display_english,
            translate_mention,
        )

        msgs = honor_roll_api_messages(is_document_english(request.school))
        classe_id = request.query_params.get('classe_id') or request.query_params.get('classe')
        periode_id = request.query_params.get('periode_id') or request.query_params.get('periode')
        criterion = request.query_params.get('criterion', HonorRollAward.CRITERION_TOP_N)
        top_n = safe_int(request.query_params.get('top_n', 5), default=5, min_val=1, max_val=50)
        try:
            min_average = Decimal(str(request.query_params.get('min_average', '12')))
        except (InvalidOperation, TypeError, ValueError):
            return Response({"error": "min_average invalide."}, status=400)

        if not classe_id or not periode_id:
            return Response({"error": msgs['need_ids']}, status=400)

        try:
            classe = Classe.objects.for_school(request.school).get(pk=classe_id)
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=periode_id)
        except (Classe.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": msgs['not_found']}, status=404)

        if criterion not in dict(HonorRollAward.CRITERION_CHOICES):
            return Response({"error": msgs['bad_criterion']}, status=400)

        try:
            eligible = list_eligible_bulletins(
                request.school, classe, periode,
                criterion=criterion, top_n=top_n, min_average=min_average,
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        en = resolve_display_english(request.school, request=request)
        rows = []
        for b in eligible:
            rows.append({
                'bulletin_id': b.id,
                'student_id': b.student_id,
                'student_nom': b.student.nom_complet,
                'student_matricule': b.student.matricule,
                'moyenne_generale': b.moyenne_generale,
                'rang': b.rang,
                'effectif_classe': b.effectif_classe,
                'mention': b.mention or '',
                'mention_display': translate_mention(b.mention or '', en=en),
                'suggested_reason': default_reason(
                    school=request.school,
                    student=b.student,
                    periode_nom=periode.nom,
                    moyenne=b.moyenne_generale,
                    rang=b.rang,
                    effectif=b.effectif_classe,
                ),
            })

        return Response({
            'classe': classe.nom,
            'periode': periode.nom,
            'criterion': criterion,
            'top_n': top_n,
            'min_average': str(min_average),
            'count': len(rows),
            'eligible': rows,
            'hint': (msgs['hint_empty'] if not rows else None),
        })


class HonorRollIssueView(APIView):
    """Émet les certificats de tableau d'honneur pour les élèves éligibles."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from core.permissions import _role_allowed, user_belongs_to_request_school
        from students.honor_roll import issue_honor_roll_awards
        from schools.document_i18n import honor_roll_api_messages, is_document_english

        if not getattr(request, 'school', None):
            return Response({"error": "École introuvable pour ce compte."}, status=400)
        if not user_belongs_to_request_school(request.user, request):
            return Response({"error": "Accès refusé : vous n'appartenez pas à cette école."}, status=403)

        msgs = honor_roll_api_messages(is_document_english(request.school))
        serializer = HonorRollIssueSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        data = serializer.validated_data
        try:
            classe = Classe.objects.for_school(request.school).get(pk=data['classe_id'])
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=data['periode_id'])
        except (Classe.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": msgs['not_found']}, status=404)

        is_admin = _role_allowed(request, request.user, ('admin',))
        is_titulaire = (classe.titulaire_id == request.user.id)
        if not (is_admin or is_titulaire):
            return Response({
                "error": "Seul un administrateur ou le professeur principal assigné à cette classe peut émettre les tableaux d'honneur."
            }, status=403)

        from students.archives import assert_periode_writable

        try:
            assert_periode_writable(request.school, periode)
        except PermissionDenied as exc:
            return Response({"error": exc.detail if hasattr(exc, 'detail') else str(exc)}, status=403)

        try:
            awards = issue_honor_roll_awards(
                school=request.school,
                classe=classe,
                periode=periode,
                criterion=data['criterion'],
                reason=data.get('reason', ''),
                issued_by=request.user,
                top_n=data.get('top_n', 5),
                min_average=data.get('min_average', 12),
                student_ids=data.get('student_ids'),
                shared_reason=bool(data.get('shared_reason')),
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        return Response({
            'message': msgs['issued'].format(count=len(awards)),
            'issued': len(awards),
            'awards': HonorRollAwardSerializer(awards, many=True, context={'request': request}).data,
        }, status=201)


class HonorRollListView(APIView):
    """Liste les certificats déjà émis."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = (
            HonorRollAward.objects.for_school(request.school)
            .select_related('student', 'classe', 'periode', 'issued_by')
            .order_by('-issued_at')
        )
        if request.query_params.get('classe'):
            qs = qs.filter(classe_id=request.query_params['classe'])
        if request.query_params.get('periode'):
            qs = qs.filter(periode_id=request.query_params['periode'])
        return Response(HonorRollAwardSerializer(qs, many=True, context={'request': request}).data)


class HonorRollDetailView(APIView):
    """DELETE : révoquer un certificat émis."""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        from core.permissions import _role_allowed, user_belongs_to_request_school
        if not getattr(request, 'school', None):
            return Response({"error": "École introuvable pour ce compte."}, status=400)
        if not user_belongs_to_request_school(request.user, request):
            return Response({"error": "Accès refusé : vous n'appartenez pas à cette école."}, status=403)

        try:
            award = HonorRollAward.objects.for_school(request.school).select_related('classe').get(pk=pk)
        except HonorRollAward.DoesNotExist:
            return Response({"error": "Certificat introuvable."}, status=404)

        is_admin = _role_allowed(request, request.user, ('admin',))
        is_titulaire = (award.classe.titulaire_id == request.user.id)
        if not (is_admin or is_titulaire):
            return Response({
                "error": "Seul un administrateur ou le professeur principal assigné à cette classe peut révoquer ce tableau d'honneur."
            }, status=403)

        award.delete()
        return Response(status=204)


class HonorRollDownloadView(APIView):
    """Télécharge le PDF du certificat."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        from students.honor_roll import generate_honor_roll_pdf

        try:
            award = (
                HonorRollAward.objects.for_school(request.school)
                .select_related(
                    'student', 'classe', 'classe__catalog_level',
                    'classe__niveau', 'classe__niveau__catalog_level',
                    'periode', 'school', 'issued_by',
                )
                .get(pk=pk)
            )
        except HonorRollAward.DoesNotExist:
            from schools.document_i18n import honor_roll_api_messages, is_document_english
            msgs = honor_roll_api_messages(is_document_english(request.school))
            return Response({"error": msgs['award_not_found']}, status=404)

        pdf_bytes = generate_honor_roll_pdf(award)
        filename = (
            f"tableau_honneur_{award.student.matricule}_{award.periode.nom}.pdf"
            .replace(' ', '_')
        )
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class BulkDownloadHonorRollView(APIView):
    """PDF unique : tous les certificats d'une classe + période (A→Z)."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        from students.honor_roll import generate_honor_rolls_pdf

        classe_id = request.query_params.get('classe_id') or request.query_params.get('classe')
        periode_id = request.query_params.get('periode_id') or request.query_params.get('periode')
        if not classe_id or not periode_id:
            return Response(
                {"error": "classe_id et periode_id sont requis."},
                status=400,
            )

        try:
            classe = Classe.objects.for_school(request.school).get(pk=classe_id)
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=periode_id)
        except (Classe.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": "Classe ou période introuvable."}, status=404)

        awards = list(
            HonorRollAward.objects.for_school(request.school)
            .filter(classe=classe, periode=periode)
            .select_related(
                'student', 'classe', 'classe__catalog_level',
                'classe__niveau', 'classe__niveau__catalog_level',
                'periode', 'school', 'issued_by',
            )
            .order_by('student__nom', 'student__prenom', 'student__matricule')
        )
        if not awards:
            return Response(
                {"error": "Aucun tableau d'honneur émis pour cette classe et période."},
                status=404,
            )

        pdf_bytes = generate_honor_rolls_pdf(awards)
        safe_classe = (classe.nom or 'classe').replace(' ', '_')
        safe_periode = (periode.nom or 'periode').replace(' ', '_')
        filename = f"tableaux_honneur_{safe_classe}_{safe_periode}.pdf"
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


# ─────────────────────────────────────────────
# Passage d'année scolaire (promotion)
# ─────────────────────────────────────────────
