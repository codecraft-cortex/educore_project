"""
EduCore – Vues Examens & Emploi du temps
"""
import logging
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsSchoolAdmin, IsTeacherOrAbove, AdminWriteTeacherReadMixin
from schools.academic_year import resolve_current_year
from .models import Salle, ExamSession, Epreuve, EmploiDuTemps
from .serializers import SalleSerializer, ExamSessionSerializer, EpreuveSerializer, EmploiDuTempsSerializer
from .services import (
    generate_convocation_pdf,
    check_all_conflicts,
    export_emploi_du_temps_excel,
    export_emploi_du_temps_pdf,
    export_emploi_du_temps_word,
)

logger = logging.getLogger('educore')


# ── Salles ──────────────────────────────────
class SalleListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        qs = Salle.objects.for_school(request.school).filter(is_active=True)
        return Response(SalleSerializer(qs, many=True).data)

    def post(self, request):
        s = SalleSerializer(data=request.data)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class SalleDetailView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def _get(self, pk, school):
        try: return Salle.objects.for_school(school).get(pk=pk)
        except Salle.DoesNotExist: return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Salle introuvable."}, status=404)
        return Response(SalleSerializer(obj).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Salle introuvable."}, status=404)
        s = SalleSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Salle introuvable."}, status=404)
        obj.is_active = False
        obj.save()
        return Response(status=204)


# ── Sessions d'examen ────────────────────────
class ExamSessionListCreateView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = ExamSession.objects.for_school(request.school)
        annee = request.query_params.get('annee')
        if annee: qs = qs.filter(annee_scolaire=annee)
        return Response(ExamSessionSerializer(qs, many=True).data)

    def post(self, request):
        s = ExamSessionSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class ExamSessionDetailView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try: return ExamSession.objects.for_school(school).get(pk=pk)
        except ExamSession.DoesNotExist: return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Session introuvable."}, status=404)
        data = ExamSessionSerializer(obj).data
        data['epreuves'] = EpreuveSerializer(
            obj.epreuves.select_related('matiere', 'classe', 'salle', 'surveillant'),
            many=True,
            context={'request': request},
        ).data
        return Response(data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Session introuvable."}, status=404)
        if obj.is_closed: return Response({"error": "Session clôturée."}, status=400)
        s = ExamSessionSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Session introuvable."}, status=404)
        if obj.is_closed: return Response({"error": "Session clôturée, impossible de supprimer."}, status=400)
        obj.delete()
        return Response(status=204)


# ── Épreuves ─────────────────────────────────
class EpreuveListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Epreuve.objects.for_school(request.school).select_related('matiere', 'classe', 'salle', 'surveillant', 'session')
        if request.query_params.get('session'): qs = qs.filter(session_id=request.query_params['session'])
        if request.query_params.get('classe'):  qs = qs.filter(classe_id=request.query_params['classe'])
        if request.query_params.get('date'):    qs = qs.filter(date=request.query_params['date'])
        return Response(EpreuveSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        s = EpreuveSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        epreuve = s.save(school=request.school)
        return Response(EpreuveSerializer(epreuve, context={'request': request}).data, status=201)


class EpreuveDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try: return Epreuve.objects.for_school(school).get(pk=pk)
        except Epreuve.DoesNotExist: return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Épreuve introuvable."}, status=404)
        return Response(EpreuveSerializer(obj, context={'request': request}).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Épreuve introuvable."}, status=404)
        s = EpreuveSerializer(obj, data=request.data, partial=True, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Épreuve introuvable."}, status=404)
        obj.delete()
        return Response(status=204)


# ── Convocations PDF ──────────────────────────
class ConvocationView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, epreuve_id, student_id):
        from students.models import Student
        try:
            epreuve = Epreuve.objects.for_school(request.school).get(pk=epreuve_id)
            student = Student.objects.for_school(request.school).get(pk=student_id)
        except (Epreuve.DoesNotExist, Student.DoesNotExist):
            return Response({"error": "Épreuve ou élève introuvable."}, status=404)

        pdf = generate_convocation_pdf(epreuve, student)
        resp = HttpResponse(pdf, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="convocation_{student.matricule}_{epreuve.matiere.nom}.pdf"'
        return resp


# ── Conflits ──────────────────────────────────
class ConflictsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        return Response(check_all_conflicts(request.school))


# ── Emploi du temps ───────────────────────────
class EmploiDuTempsListCreateView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = EmploiDuTemps.objects.for_school(request.school).select_related('classe', 'matiere', 'enseignant', 'salle')
        annee = request.query_params.get('annee') or resolve_current_year(request.school)
        qs = qs.filter(annee_scolaire=annee, is_active=True)
        if request.query_params.get('classe'): qs = qs.filter(classe_id=request.query_params['classe'])
        if request.query_params.get('jour') is not None: qs = qs.filter(jour=request.query_params['jour'])
        return Response(EmploiDuTempsSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        s = EmploiDuTempsSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        edt = s.save(school=request.school)
        return Response(EmploiDuTempsSerializer(edt, context={'request': request}).data, status=201)


class EmploiDuTempsDetailView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try: return EmploiDuTemps.objects.for_school(school).get(pk=pk)
        except EmploiDuTemps.DoesNotExist: return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Créneau introuvable."}, status=404)
        return Response(EmploiDuTempsSerializer(obj, context={'request': request}).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Créneau introuvable."}, status=404)
        s = EmploiDuTempsSerializer(obj, data=request.data, partial=True, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Créneau introuvable."}, status=404)
        obj.delete()
        return Response(status=204)


class ExportEmploiDuTempsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    EXPORT_FORMATS = {
        'excel': (
            export_emploi_du_temps_excel,
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'xlsx',
        ),
        'pdf': (
            export_emploi_du_temps_pdf,
            'application/pdf',
            'pdf',
        ),
        'word': (
            export_emploi_du_temps_word,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'docx',
        ),
    }

    def get(self, request):
        annee = request.query_params.get('annee') or resolve_current_year(request.school)
        classe_id = request.query_params.get('classe')
        fmt = (request.query_params.get('format') or 'excel').lower()
        if fmt in ('xlsx', 'xls'):
            fmt = 'excel'
        if fmt in ('docx', 'doc'):
            fmt = 'word'
        if fmt not in self.EXPORT_FORMATS:
            return Response(
                {"error": "format invalide. Utilisez excel, pdf ou word."},
                status=400,
            )

        exporter, content_type, ext = self.EXPORT_FORMATS[fmt]
        payload = exporter(request.school, annee, classe_id)
        resp = HttpResponse(payload, content_type=content_type)
        resp['Content-Disposition'] = (
            f'attachment; filename="emploi_du_temps_{annee}.{ext}"'
        )
        return resp


def _excel_import_response(result):
    code = 201 if result.get('success') else 400
    return Response(result, status=code)


def _excel_template_response(excel_bytes, filename):
    response = HttpResponse(
        excel_bytes,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


class ImportSallesView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        from core.serializers import ImportExcelFileSerializer
        from .excel_import import import_salles_from_file
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        return _excel_import_response(import_salles_from_file(
            s.validated_data['fichier'], request.school, maj_existants=maj,
        ))

    def get(self, request):
        from .excel_import import generate_salles_template
        return _excel_template_response(
            generate_salles_template(), 'template_import_salles.xlsx',
        )


class ImportEmploiDuTempsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        from core.serializers import ImportExcelFileSerializer
        from .excel_import import import_edt_from_file
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        return _excel_import_response(import_edt_from_file(
            s.validated_data['fichier'], request.school, maj_existants=maj,
        ))

    def get(self, request):
        from .excel_import import generate_edt_template
        return _excel_template_response(
            generate_edt_template(), 'template_import_edt.xlsx',
        )


class ImportExamSessionsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        from core.serializers import ImportExcelFileSerializer
        from .excel_import import import_sessions_from_file
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        return _excel_import_response(import_sessions_from_file(
            s.validated_data['fichier'], request.school, maj_existants=maj,
        ))

    def get(self, request):
        from .excel_import import generate_sessions_template
        return _excel_template_response(
            generate_sessions_template(), 'template_import_sessions_examen.xlsx',
        )


class ImportEpreuvesView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        from core.serializers import ImportExcelFileSerializer
        from .excel_import import import_epreuves_from_file
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        return _excel_import_response(import_epreuves_from_file(
            s.validated_data['fichier'], request.school, maj_existants=maj,
        ))

    def get(self, request):
        from .excel_import import generate_epreuves_template
        return _excel_template_response(
            generate_epreuves_template(), 'template_import_epreuves.xlsx',
        )
