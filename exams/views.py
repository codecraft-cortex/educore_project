"""
Gescole – Vues Examens & Emploi du temps
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from core.api import error_response, get_tenant_object
from core.http import excel_response, pdf_response
from core.permissions import IsSchoolAdmin, IsTeacherOrAbove
from .models import Salle, ExamSession, Epreuve, EmploiDuTemps
from .serializers import SalleSerializer, ExamSessionSerializer, EpreuveSerializer, EmploiDuTempsSerializer
from .services import generate_convocation_pdf, check_all_conflicts, export_emploi_du_temps_excel

logger = logging.getLogger('gescole')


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

    def get(self, request, pk):
        obj = get_tenant_object(Salle, request.school, pk=pk)
        if not obj: return error_response("Salle introuvable.", 404)
        return Response(SalleSerializer(obj).data)

    def patch(self, request, pk):
        obj = get_tenant_object(Salle, request.school, pk=pk)
        if not obj: return error_response("Salle introuvable.", 404)
        s = SalleSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = get_tenant_object(Salle, request.school, pk=pk)
        if not obj: return error_response("Salle introuvable.", 404)
        obj.is_active = False
        obj.save()
        return Response(status=204)


# ── Sessions d'examen ────────────────────────
class ExamSessionListCreateView(APIView):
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


class ExamSessionDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        obj = get_tenant_object(ExamSession, request.school, pk=pk)
        if not obj: return error_response("Session introuvable.", 404)
        data = ExamSessionSerializer(obj).data
        data['epreuves'] = EpreuveSerializer(
            obj.epreuves.select_related('matiere', 'classe', 'salle', 'surveillant'), many=True
        ).data
        return Response(data)

    def patch(self, request, pk):
        obj = get_tenant_object(ExamSession, request.school, pk=pk)
        if not obj: return error_response("Session introuvable.", 404)
        if obj.is_closed: return error_response("Session clôturée.", 400)
        s = ExamSessionSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = get_tenant_object(ExamSession, request.school, pk=pk)
        if not obj: return error_response("Session introuvable.", 404)
        if obj.is_closed: return error_response("Session clôturée, impossible de supprimer.", 400)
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
        return Response(EpreuveSerializer(qs, many=True).data)

    def post(self, request):
        s = EpreuveSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        epreuve = s.save(school=request.school)
        conflicts = epreuve.check_conflicts()
        resp = s.data
        resp['conflicts'] = conflicts
        if conflicts:
            logger.warning(f"[Exams] Conflits détectés : {epreuve}")
        return Response(resp, status=201)


class EpreuveDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        obj = get_tenant_object(Epreuve, request.school, pk=pk)
        if not obj: return error_response("Épreuve introuvable.", 404)
        return Response(EpreuveSerializer(obj).data)

    def patch(self, request, pk):
        obj = get_tenant_object(Epreuve, request.school, pk=pk)
        if not obj: return error_response("Épreuve introuvable.", 404)
        s = EpreuveSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = get_tenant_object(Epreuve, request.school, pk=pk)
        if not obj: return error_response("Épreuve introuvable.", 404)
        obj.delete()
        return Response(status=204)


# ── Convocations PDF ──────────────────────────
class ConvocationView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, epreuve_id, student_id):
        from students.models import Student
        epreuve = get_tenant_object(Epreuve, request.school, pk=epreuve_id)
        student = get_tenant_object(Student, request.school, pk=student_id)
        if not epreuve or not student:
            return error_response("Épreuve ou élève introuvable.", 404)

        pdf = generate_convocation_pdf(epreuve, student)
        return pdf_response(
            pdf, f"convocation_{student.matricule}_{epreuve.matiere.nom}.pdf"
        )


# ── Conflits ──────────────────────────────────
class ConflictsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        return Response(check_all_conflicts(request.school))


# ── Emploi du temps ───────────────────────────
class EmploiDuTempsListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = EmploiDuTemps.objects.for_school(request.school).select_related('classe', 'matiere', 'enseignant', 'salle')
        annee = request.query_params.get('annee', request.school.current_year)
        qs = qs.filter(annee_scolaire=annee, is_active=True)
        if request.query_params.get('classe'): qs = qs.filter(classe_id=request.query_params['classe'])
        if request.query_params.get('jour') is not None: qs = qs.filter(jour=request.query_params['jour'])
        return Response(EmploiDuTempsSerializer(qs, many=True).data)

    def post(self, request):
        s = EmploiDuTempsSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        edt = s.save(school=request.school)
        conflicts = edt.check_conflicts()
        resp = s.data
        resp['conflicts'] = conflicts
        return Response(resp, status=201)


class EmploiDuTempsDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        obj = get_tenant_object(EmploiDuTemps, request.school, pk=pk)
        if not obj: return error_response("Créneau introuvable.", 404)
        return Response(EmploiDuTempsSerializer(obj).data)

    def patch(self, request, pk):
        obj = get_tenant_object(EmploiDuTemps, request.school, pk=pk)
        if not obj: return error_response("Créneau introuvable.", 404)
        s = EmploiDuTempsSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = get_tenant_object(EmploiDuTemps, request.school, pk=pk)
        if not obj: return error_response("Créneau introuvable.", 404)
        obj.delete()
        return Response(status=204)


class ExportEmploiDuTempsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        annee     = request.query_params.get('annee', request.school.current_year)
        classe_id = request.query_params.get('classe')
        excel     = export_emploi_du_temps_excel(request.school, annee, classe_id)
        return excel_response(excel, f"emploi_du_temps_{annee}.xlsx")
