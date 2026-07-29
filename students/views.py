"""
Gescole – Vues Students complètes
"""
import logging
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from core.api import error_response, get_tenant_object
from core.http import csv_response, excel_response, pdf_response
from core.permissions import IsSchoolAdmin, IsTeacherOrAbove, IsAccountant
from .models import Niveau, Serie, Classe, Matiere, Student, PeriodeEvaluation, Note, Bulletin
from .serializers import (
    NiveauSerializer, SerieSerializer, ClasseSerializer, MatiereSerializer,
    StudentListSerializer, StudentDetailSerializer,
    PeriodeEvaluationSerializer, NoteSerializer, BulkNoteSerializer,
    BulletinSerializer, ImportCSVSerializer,
)
from .services import (
    import_students_from_file, export_students_to_excel,
    generate_bulletin_pdf, signer_bulletin,
)

logger = logging.getLogger('gescole')


# ─────────────────────────────────────────────
# Niveaux
# ─────────────────────────────────────────────
class NiveauListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Niveau.objects.for_school(request.school).order_by('ordre')
        return Response(NiveauSerializer(qs, many=True).data)

    def post(self, request):
        s = NiveauSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class NiveauDetailView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request, pk):
        obj = get_tenant_object(Niveau, request.school, pk=pk)
        if not obj: return error_response("Niveau introuvable.", 404)
        return Response(NiveauSerializer(obj).data)

    def patch(self, request, pk):
        obj = get_tenant_object(Niveau, request.school, pk=pk)
        if not obj: return error_response("Niveau introuvable.", 404)
        s = NiveauSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = get_tenant_object(Niveau, request.school, pk=pk)
        if not obj: return error_response("Niveau introuvable.", 404)
        if obj.classes.exists():
            return error_response("Ce niveau contient des classes.", 400)
        obj.delete()
        return Response(status=204)


# ─────────────────────────────────────────────
# Séries
# ─────────────────────────────────────────────
class SerieListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Serie.objects.for_school(request.school).select_related('niveau')
        niveau_id = request.query_params.get('niveau')
        if niveau_id: qs = qs.filter(niveau_id=niveau_id)
        return Response(SerieSerializer(qs, many=True).data)

    def post(self, request):
        s = SerieSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


# ─────────────────────────────────────────────
# Classes
# ─────────────────────────────────────────────
class ClasseListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Classe.objects.for_school(request.school).select_related('niveau', 'serie', 'titulaire')
        if request.query_params.get('niveau'):
            qs = qs.filter(niveau_id=request.query_params['niveau'])
        if request.query_params.get('active'):
            qs = qs.filter(is_active=request.query_params['active'].lower() == 'true')
        return Response(ClasseSerializer(qs, many=True).data)

    def post(self, request):
        s = ClasseSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class ClasseDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        obj = get_tenant_object(Classe, request.school, pk=pk)
        if not obj: return error_response("Classe introuvable.", 404)
        return Response(ClasseSerializer(obj).data)

    def patch(self, request, pk):
        obj = get_tenant_object(Classe, request.school, pk=pk)
        if not obj: return error_response("Classe introuvable.", 404)
        s = ClasseSerializer(obj, data=request.data, partial=True, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = get_tenant_object(Classe, request.school, pk=pk)
        if not obj: return error_response("Classe introuvable.", 404)
        if obj.students.filter(is_active=True).exists():
            return error_response("Cette classe contient des élèves actifs.", 400)
        obj.delete()
        return Response(status=204)


# ─────────────────────────────────────────────
# Matières
# ─────────────────────────────────────────────
class MatiereListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Matiere.objects.for_school(request.school).select_related('classe', 'enseignant')
        if request.query_params.get('classe'):
            qs = qs.filter(classe_id=request.query_params['classe'])
        return Response(MatiereSerializer(qs, many=True).data)

    def post(self, request):
        s = MatiereSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class MatiereDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        obj = get_tenant_object(Matiere, request.school, pk=pk)
        if not obj: return error_response("Matière introuvable.", 404)
        return Response(MatiereSerializer(obj).data)

    def patch(self, request, pk):
        obj = get_tenant_object(Matiere, request.school, pk=pk)
        if not obj: return error_response("Matière introuvable.", 404)
        s = MatiereSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = get_tenant_object(Matiere, request.school, pk=pk)
        if not obj: return error_response("Matière introuvable.", 404)
        if obj.notes.exists():
            obj.is_active = False; obj.save()
            return Response({"message": "Matière désactivée (des notes existent)."})
        obj.delete()
        return Response(status=204)


# ─────────────────────────────────────────────
# Élèves
# ─────────────────────────────────────────────
class StudentListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Student.objects.for_school(request.school).select_related('classe', 'classe__niveau')
        if request.query_params.get('classe'):
            qs = qs.filter(classe_id=request.query_params['classe'])
        if request.query_params.get('niveau'):
            qs = qs.filter(classe__niveau_id=request.query_params['niveau'])
        if request.query_params.get('status'):
            qs = qs.filter(status=request.query_params['status'])
        is_active = request.query_params.get('active', 'true')
        qs = qs.filter(is_active=is_active.lower() == 'true')
        if request.query_params.get('search'):
            s = request.query_params['search']
            qs = qs.filter(Q(nom__icontains=s)|Q(prenom__icontains=s)|Q(matricule__icontains=s))

        page      = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 25))
        total     = qs.count()
        start     = (page - 1) * page_size

        return Response({
            'count': total, 'page': page,
            'pages': (total + page_size - 1) // page_size,
            'results': StudentListSerializer(qs[start:start+page_size], many=True).data,
        })

    def post(self, request):
        s = StudentDetailSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        student = s.save(school=request.school)
        return Response(StudentDetailSerializer(student, context={'request': request}).data, status=201)


class StudentDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        s = get_tenant_object(Student, request.school, pk=pk,
                              select_related=('classe', 'classe__niveau'))
        if not s: return error_response("Élève introuvable.", 404)
        return Response(StudentDetailSerializer(s, context={'request': request}).data)

    def patch(self, request, pk):
        s = get_tenant_object(Student, request.school, pk=pk,
                              select_related=('classe', 'classe__niveau'))
        if not s: return error_response("Élève introuvable.", 404)
        ser = StudentDetailSerializer(s, data=request.data, partial=True, context={'request': request})
        if not ser.is_valid(): return Response(ser.errors, status=400)
        ser.save()
        return Response(ser.data)

    def delete(self, request, pk):
        s = get_tenant_object(Student, request.school, pk=pk,
                              select_related=('classe', 'classe__niveau'))
        if not s: return error_response("Élève introuvable.", 404)
        s.is_active = False; s.status = 'inactive'; s.save()
        return Response({"message": f"Élève {s.matricule} désactivé."})


class StudentTransactionsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        student = get_tenant_object(Student, request.school, pk=pk)
        if not student:
            return error_response("Élève introuvable.", 404)
        from finances.models import Transaction
        from finances.serializers import TransactionListSerializer
        txs = Transaction.objects.for_school(request.school).filter(
            student=student).select_related('fee_type', 'recorded_by').order_by('-created_at')
        return Response({
            'student': StudentListSerializer(student).data,
            'solde': student.solde,
            'transactions': TransactionListSerializer(txs, many=True).data,
        })


# ─────────────────────────────────────────────
# Import CSV / Export Excel
# ─────────────────────────────────────────────
class ImportStudentsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        s = ImportCSVSerializer(data=request.data)
        if not s.is_valid(): return Response(s.errors, status=400)

        classe = None
        if s.validated_data.get('classe_id'):
            classe = get_tenant_object(Classe, request.school, pk=s.validated_data['classe_id'])
            if not classe:
                return error_response("Classe introuvable.", 404)

        result = import_students_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            classe=classe,
            annee_scolaire=s.validated_data['annee_scolaire'],
            maj_existants=s.validated_data['maj_existants'],
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        """Retourne un template CSV à télécharger."""
        import csv, io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['matricule', 'nom', 'prenom', 'sexe', 'date_naissance',
                         'lieu_naissance', 'nationalite', 'classe',
                         'nom_parent', 'phone_parent', 'email_parent'])
        writer.writerow(['2026-001', 'DUPONT', 'Jean', 'M', '15/03/2008',
                         'Yaoundé', 'Camerounaise', 'Tle A',
                         'DUPONT Pierre', '699000001', 'parent@email.cm'])
        return csv_response(output.getvalue(), "template_import_eleves.csv")


class ExportStudentsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Student.objects.for_school(request.school).select_related('classe')
        if request.query_params.get('classe'):
            qs = qs.filter(classe_id=request.query_params['classe'])
        qs = qs.filter(is_active=True)

        excel_bytes = export_students_to_excel(qs)
        return excel_response(excel_bytes, "liste_eleves.xlsx")


# ─────────────────────────────────────────────
# Périodes d'évaluation
# ─────────────────────────────────────────────
class PeriodeListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = PeriodeEvaluation.objects.for_school(request.school)
        if request.query_params.get('annee'):
            qs = qs.filter(annee_scolaire=request.query_params['annee'])
        return Response(PeriodeEvaluationSerializer(qs, many=True).data)

    def post(self, request):
        s = PeriodeEvaluationSerializer(data=request.data)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


# ─────────────────────────────────────────────
# Notes
# ─────────────────────────────────────────────
class NoteListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Note.objects.for_school(request.school).select_related('student', 'matiere', 'periode')
        if request.query_params.get('student'):
            qs = qs.filter(student_id=request.query_params['student'])
        if request.query_params.get('matiere'):
            qs = qs.filter(matiere_id=request.query_params['matiere'])
        if request.query_params.get('periode'):
            qs = qs.filter(periode_id=request.query_params['periode'])
        return Response(NoteSerializer(qs, many=True).data)

    def post(self, request):
        s = NoteSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school, saisie_par=request.user)
        return Response(s.data, status=201)


class BulkNoteView(APIView):
    """Saisie en masse des notes pour une matière et une période."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def post(self, request):
        s = BulkNoteSerializer(data=request.data)
        if not s.is_valid(): return Response(s.errors, status=400)

        matiere = get_tenant_object(Matiere, request.school, pk=s.validated_data['matiere_id'])
        periode = get_tenant_object(PeriodeEvaluation, request.school, pk=s.validated_data['periode_id'])
        if not matiere or not periode:
            return error_response("Matière ou période introuvable.", 404)

        if periode.is_closed:
            return error_response("Cette période est clôturée.", 400)

        saved, errors = [], []
        for item in s.validated_data['notes']:
            try:
                student = Student.objects.for_school(request.school).get(pk=item['student_id'])
                note, created = Note.objects.update_or_create(
                    school=request.school, student=student,
                    matiere=matiere, periode=periode,
                    defaults={
                        'note': item['note'],
                        'note_max': item.get('note_max', 20),
                        'appreciation': item.get('appreciation', ''),
                        'saisie_par': request.user,
                    }
                )
                saved.append(note.id)
            except Student.DoesNotExist:
                errors.append({"student_id": item['student_id'], "error": "Élève introuvable."})

        logger.info(f"[Notes] {len(saved)} notes saisies | {matiere.nom} | {periode.nom}")
        return Response({
            "message": f"{len(saved)} note(s) enregistrée(s).",
            "saved": len(saved), "errors": errors,
        }, status=201)


# ─────────────────────────────────────────────
# Bulletins
# ─────────────────────────────────────────────
class BulletinListView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Bulletin.objects.for_school(request.school).select_related('student', 'periode', 'classe')
        if request.query_params.get('classe'):
            qs = qs.filter(classe_id=request.query_params['classe'])
        if request.query_params.get('periode'):
            qs = qs.filter(periode_id=request.query_params['periode'])
        if request.query_params.get('student'):
            qs = qs.filter(student_id=request.query_params['student'])
        return Response(BulletinSerializer(qs, many=True).data)


class GenerateBulletinView(APIView):
    """Génère les bulletins pour toute une classe et une période."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        classe_id  = request.data.get('classe_id')
        periode_id = request.data.get('periode_id')

        if not classe_id or not periode_id:
            return error_response("classe_id et periode_id sont requis.", 400)

        classe  = get_tenant_object(Classe, request.school, pk=classe_id)
        periode = get_tenant_object(PeriodeEvaluation, request.school, pk=periode_id)
        if not classe or not periode:
            return error_response("Classe ou période introuvable.", 404)

        students  = Student.objects.for_school(request.school).filter(classe=classe, is_active=True)
        generated = []
        moyennes  = []

        for student in students:
            bulletin, _ = Bulletin.objects.update_or_create(
                school=request.school, student=student, periode=periode,
                defaults={'classe': classe}
            )
            moy = bulletin.calculer_moyenne()
            if moy:
                moyennes.append((student.id, float(moy), bulletin))

        # Calcul des rangs
        moyennes.sort(key=lambda x: x[1], reverse=True)
        for rang, (sid, moy, bull) in enumerate(moyennes, 1):
            bull.rang = rang
            bull.effectif_classe = len(moyennes)
            bull.save(update_fields=['rang', 'effectif_classe'])
            generated.append(bull.id)

        return Response({
            "message": f"{len(generated)} bulletin(s) généré(s) pour {classe.nom}.",
            "generated": len(generated),
            "classe": classe.nom,
            "periode": periode.nom,
        }, status=201)


class DownloadBulletinView(APIView):
    """Télécharger le PDF d'un bulletin."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        bulletin = get_tenant_object(
            Bulletin, request.school, pk=pk,
            select_related=('student', 'periode', 'classe', 'school', 'signe_par'),
        )
        if not bulletin:
            return error_response("Bulletin introuvable.", 404)

        pdf_bytes = generate_bulletin_pdf(bulletin)
        return pdf_response(
            pdf_bytes,
            f"bulletin_{bulletin.student.matricule}_{bulletin.periode.nom}.pdf",
        )


class SignBulletinView(APIView):
    """Signature électronique d'un bulletin par le directeur."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request, pk):
        bulletin = get_tenant_object(Bulletin, request.school, pk=pk)
        if not bulletin:
            return error_response("Bulletin introuvable.", 404)

        if bulletin.signe_par:
            return error_response("Ce bulletin est déjà signé.", 400)

        sig_hash = signer_bulletin(bulletin, request.user)
        return Response({
            "message":  "Bulletin signé avec succès.",
            "hash":     sig_hash,
            "signe_par": request.user.get_full_name(),
            "date":      bulletin.signature_date.isoformat(),
        })
