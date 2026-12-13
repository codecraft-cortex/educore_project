"""Vues API DRF pour le passage d'année scolaire et les paliers d'orientation."""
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

class PromotionPreviewView(AdminWriteTeacherReadMixin, APIView):
    """Aperçu des mouvements de fin d'année : promotions + diplômés."""

    def get(self, request):
        from students.models import Student
        from students.promotion import build_promotion_plan

        from_year = request.query_params.get('from_year')
        plan = build_promotion_plan(request.school, from_year)
        rows = []
        for row in plan.rows:
            count = row['student_count']
            if count == 0:
                continue
            rows.append(row)
        return Response({
            'from_year': plan.from_year,
            'to_year': plan.to_year,
            'ready': plan.ready,
            'promote_count': plan.promote_count,
            'graduate_count': plan.graduate_count,
            'hold_count': plan.hold_count,
            'missing_targets': plan.missing_targets,
            'rows': rows,
            'unassigned_active_students': (
                Student.objects.for_school(request.school)
                .filter(is_active=True, status='active', classe__isnull=True)
                .count()
            ),
        })


class PromotionApplyView(AdminWriteAttendanceReadMixin, APIView):
    """Applique la promotion fin d'année (admin)."""

    def post(self, request):
        from students.promotion import apply_promotion

        exclude = request.data.get('exclude_student_ids') or []
        if not isinstance(exclude, list):
            return Response(
                {"error": "exclude_student_ids doit être une liste d'IDs."},
                status=400,
            )
        class_mappings = request.data.get('class_mappings') or {}
        student_mappings = request.data.get('student_mappings') or {}
        try:
            result = apply_promotion(
                request.school,
                from_year=request.data.get('from_year') or None,
                exclude_student_ids=exclude,
                class_mappings=class_mappings,
                student_mappings=student_mappings,
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response(result)
