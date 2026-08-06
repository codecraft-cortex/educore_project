"""
EduCore – Vues Examens & Emploi du temps
"""
import logging
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsSchoolAdmin, IsTeacherOrAbove, AdminWriteTeacherReadMixin
from .models import Salle, ExamSession, Epreuve, EmploiDuTemps
from .serializers import SalleSerializer, ExamSessionSerializer, EpreuveSerializer, EmploiDuTempsSerializer
from .services import generate_convocation_pdf, check_all_conflicts, export_emploi_du_temps_excel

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
        s = ExamSessionSerializer(data=request.data)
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
        annee = request.query_params.get('annee', request.school.current_year)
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

    def get(self, request):
        annee     = request.query_params.get('annee', request.school.current_year)
        classe_id = request.query_params.get('classe')
        excel     = export_emploi_du_temps_excel(request.school, annee, classe_id)
        resp = HttpResponse(
            excel,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        resp['Content-Disposition'] = f'attachment; filename="emploi_du_temps_{annee}.xlsx"'
        return resp
