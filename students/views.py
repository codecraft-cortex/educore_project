"""
EduCore – Vues Students complètes
"""
import logging
from django.http import HttpResponse
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from core.permissions import IsSchoolAdmin, IsTeacherOrAbove, IsAccountant, AdminWriteTeacherReadMixin
from .models import (
    CatalogLevel, Niveau, Serie, Classe, Matiere, Student,
    PeriodeEvaluation, Note, Bulletin,
)
from .serializers import (
    NiveauSerializer, SerieSerializer, ClasseSerializer, MatiereSerializer,
    StudentListSerializer, StudentDetailSerializer,
    PeriodeEvaluationSerializer, NoteSerializer, BulkNoteSerializer,
    BulletinSerializer, ImportCSVSerializer,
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
class NiveauListCreateView(AdminWriteTeacherReadMixin, APIView):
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

    def _get(self, pk, school):
        try: return Niveau.objects.for_school(school).get(pk=pk)
        except Niveau.DoesNotExist: return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Niveau introuvable."}, status=404)
        return Response(NiveauSerializer(obj).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Niveau introuvable."}, status=404)
        s = NiveauSerializer(obj, data=request.data, partial=True)
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Niveau introuvable."}, status=404)
        if obj.classes.exists():
            return Response({"error": "Ce niveau contient des classes."}, status=400)
        obj.delete()
        return Response(status=204)


# ─────────────────────────────────────────────
# Séries
# ─────────────────────────────────────────────
class SerieListCreateView(AdminWriteTeacherReadMixin, APIView):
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
# Catalogue / offres de classes
# ─────────────────────────────────────────────
class ClassCatalogView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        if not CatalogLevel.objects.exists():
            seed_catalog()
        return Response({
            'education_system': request.school.education_system or '',
            'form4_mode': request.school.form4_mode or '',
            'current_year': request.school.current_year,
            'levels': serialize_catalog(request.school),
        })


class SchoolClassOffersView(APIView):
    """GET offres cochées · PUT synchronise la liste pour l'année."""

    def get_permissions(self):
        if self.request.method == 'PUT':
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsTeacherOrAbove()]

    def get(self, request):
        if not CatalogLevel.objects.exists():
            seed_catalog()
        year = request.query_params.get('year') or request.school.current_year
        return Response({
            'annee_scolaire': year,
            'education_system': request.school.education_system or '',
            'form4_mode': request.school.form4_mode or '',
            'offers': list_offers(request.school, year),
        })

    def put(self, request):
        if not CatalogLevel.objects.exists():
            seed_catalog()
        year = request.data.get('annee_scolaire') or request.school.current_year
        items = request.data.get('offers')
        if items is None:
            return Response({"error": "Le champ 'offers' est requis."}, status=400)
        if not isinstance(items, list):
            return Response({"error": "'offers' doit être une liste."}, status=400)
        try:
            offers, warnings = sync_offers(request.school, items, annee_scolaire=year)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({
            'annee_scolaire': year,
            'offers': offers,
            'warnings': warnings,
        })


# ─────────────────────────────────────────────
# Classes
# ─────────────────────────────────────────────
class ClasseListCreateView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Classe.objects.for_school(request.school).select_related(
            'niveau', 'serie', 'titulaire', 'catalog_level', 'catalog_variant',
        )
        if request.query_params.get('niveau'):
            qs = qs.filter(niveau_id=request.query_params['niveau'])
        if request.query_params.get('active'):
            qs = qs.filter(is_active=request.query_params['active'].lower() == 'true')
        if request.query_params.get('system'):
            qs = qs.filter(catalog_level__system=request.query_params['system'])
        if request.query_params.get('track'):
            track = request.query_params['track']
            if track == 'technical':
                qs = qs.filter(catalog_level__track__in=['technical_cap', 'technical_second'])
            elif track == 'general':
                qs = qs.filter(catalog_level__track='general')
        return Response(ClasseSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        s = ClasseSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class ClasseDetailView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try: return Classe.objects.for_school(school).get(pk=pk)
        except Classe.DoesNotExist: return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Classe introuvable."}, status=404)
        return Response(ClasseSerializer(obj, context={'request': request}).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Classe introuvable."}, status=404)
        s = ClasseSerializer(obj, data=request.data, partial=True, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Classe introuvable."}, status=404)
        if obj.students.filter(is_active=True).exists():
            return Response({"error": "Cette classe contient des élèves actifs."}, status=400)
        obj.delete()
        return Response(status=204)


# ─────────────────────────────────────────────
# Catalogue / offres de matières
# ─────────────────────────────────────────────
class SubjectCatalogView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        from .models import CatalogSubject
        if not CatalogSubject.objects.exists():
            seed_subject_catalog()
        return Response({
            'education_system': request.school.education_system or '',
            'subjects': serialize_subject_catalog(request.school),
            'offers': list_subject_offers(request.school),
        })


class SchoolSubjectOffersView(APIView):
    def get_permissions(self):
        if self.request.method == 'PUT':
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsTeacherOrAbove()]

    def get(self, request):
        from .models import CatalogSubject
        if not CatalogSubject.objects.exists():
            seed_subject_catalog()
        return Response({
            'subjects': serialize_subject_catalog(request.school),
            'offers': list_subject_offers(request.school),
        })

    def put(self, request):
        from .models import CatalogSubject
        if not CatalogSubject.objects.exists():
            seed_subject_catalog()
        ids = request.data.get('subject_ids')
        if ids is None:
            return Response({"error": "Le champ 'subject_ids' est requis."}, status=400)
        if not isinstance(ids, list):
            return Response({"error": "'subject_ids' doit être une liste."}, status=400)
        offers = sync_subject_offers(request.school, ids)
        return Response({'offers': offers})


class ClasseSubjectsView(APIView):
    """GET suggestions + matières · POST sync matières recommandées / choisies."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsTeacherOrAbove()]

    def _classe(self, pk, school):
        try:
            return Classe.objects.for_school(school).select_related(
                'catalog_level', 'catalog_variant',
            ).get(pk=pk)
        except Classe.DoesNotExist:
            return None

    def get(self, request, pk):
        from .models import CatalogSubject
        if not CatalogSubject.objects.exists():
            seed_subject_catalog()
        classe = self._classe(pk, request.school)
        if not classe:
            return Response({"error": "Classe introuvable."}, status=404)
        matieres = Matiere.objects.for_school(request.school).filter(
            classe=classe,
        ).select_related('enseignant', 'catalog_subject', 'classe').prefetch_related('enseignants')
        if request.query_params.get('active', 'true').lower() == 'true':
            matieres = matieres.filter(is_active=True)
        return Response({
            'classe_id': classe.id,
            'classe_nom': classe.nom,
            'suggestions': suggested_subjects_for_classe(request.school, classe),
            'matieres': MatiereSerializer(
                matieres, many=True, context={'request': request}
            ).data,
        })

    def post(self, request, pk):
        from .models import CatalogSubject
        if not CatalogSubject.objects.exists():
            seed_subject_catalog()
        classe = self._classe(pk, request.school)
        if not classe:
            return Response({"error": "Classe introuvable."}, status=404)
        apply_suggested = bool(request.data.get('apply_suggested'))
        subject_ids = request.data.get('subject_ids')
        try:
            created_ids = sync_classe_subjects(
                request.school, classe,
                subject_ids=subject_ids,
                apply_suggested=apply_suggested or subject_ids is None,
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        matieres = Matiere.objects.for_school(request.school).filter(
            classe=classe, is_active=True,
        ).select_related('enseignant', 'catalog_subject', 'classe').prefetch_related('enseignants')
        return Response({
            'created_ids': created_ids,
            'matieres': MatiereSerializer(
                matieres, many=True, context={'request': request}
            ).data,
            'suggestions': suggested_subjects_for_classe(request.school, classe),
        }, status=201)


class BulkAssignTeacherView(APIView):
    """
    Affecte un ou plusieurs enseignants à une matière sur une/plusieurs classes.
    Mode par défaut : ajout (plusieurs profs possibles, ex. Biology Form 5).
    mode=replace : remplace la liste.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        from accounts.models import CustomUser
        enseignant_id = request.data.get('enseignant_id')
        enseignant_ids = request.data.get('enseignant_ids') or []
        if enseignant_id is not None and enseignant_id not in enseignant_ids:
            enseignant_ids = [enseignant_id, *enseignant_ids]
        matiere_ids = request.data.get('matiere_ids') or []
        catalog_subject_id = request.data.get('catalog_subject_id')
        classe_ids = request.data.get('classe_ids') or []
        mode = (request.data.get('mode') or 'add').lower()
        action = (request.data.get('action') or 'assign').lower()  # assign | remove

        if not enseignant_ids:
            return Response({"error": "enseignant_id ou enseignant_ids requis."}, status=400)

        teachers = list(CustomUser.objects.filter(pk__in=enseignant_ids))
        if len(teachers) != len(set(int(x) for x in enseignant_ids)):
            return Response({"error": "Un ou plusieurs enseignants introuvables."}, status=404)
        for teacher in teachers:
            if not teacher.memberships.filter(school=request.school, is_active=True).exists():
                return Response({
                    "error": f"Enseignant hors de cette école : {teacher.username}.",
                }, status=400)

        qs = Matiere.objects.for_school(request.school).filter(is_active=True)
        if matiere_ids:
            qs = qs.filter(pk__in=matiere_ids)
        elif catalog_subject_id and classe_ids:
            qs = qs.filter(catalog_subject_id=catalog_subject_id, classe_id__in=classe_ids)
        else:
            return Response({
                "error": "Fournissez matiere_ids OU (catalog_subject_id + classe_ids).",
            }, status=400)

        updated = 0
        for matiere in qs.prefetch_related('enseignants'):
            if action == 'remove':
                for teacher in teachers:
                    matiere.remove_enseignant(teacher)
            elif mode == 'replace':
                matiere.set_enseignants(teachers)
            else:
                for teacher in teachers:
                    matiere.add_enseignant(teacher)
            updated += 1

        return Response({
            'updated': updated,
            'mode': mode if action == 'assign' else 'remove',
            'enseignants': [
                {'id': t.id, 'nom': t.get_full_name() or t.username}
                for t in teachers
            ],
        })


# ─────────────────────────────────────────────
# Matières
# ─────────────────────────────────────────────
class MatiereListCreateView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Matiere.objects.for_school(request.school).select_related(
            'classe', 'enseignant', 'catalog_subject',
        ).prefetch_related('enseignants')
        if request.query_params.get('classe'):
            qs = qs.filter(classe_id=request.query_params['classe'])
        if request.query_params.get('active'):
            qs = qs.filter(is_active=request.query_params['active'].lower() == 'true')
        if request.query_params.get('enseignant'):
            eid = request.query_params['enseignant']
            qs = qs.filter(Q(enseignant_id=eid) | Q(enseignants__id=eid)).distinct()
        if request.query_params.get('catalog_subject'):
            qs = qs.filter(catalog_subject_id=request.query_params['catalog_subject'])
        return Response(MatiereSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        s = MatiereSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class MatiereDetailView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try: return Matiere.objects.for_school(school).get(pk=pk)
        except Matiere.DoesNotExist: return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Matière introuvable."}, status=404)
        return Response(MatiereSerializer(obj, context={'request': request}).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Matière introuvable."}, status=404)
        s = MatiereSerializer(obj, data=request.data, partial=True, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj: return Response({"error": "Matière introuvable."}, status=404)
        if obj.notes.exists():
            obj.is_active = False; obj.save()
            return Response({"message": "Matière désactivée (des notes existent)."})
        obj.delete()
        return Response(status=204)


# ─────────────────────────────────────────────
# Élèves
# ─────────────────────────────────────────────
class StudentListCreateView(AdminWriteTeacherReadMixin, APIView):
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


class StudentDetailView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try: return Student.objects.for_school(school).select_related('classe', 'classe__niveau').get(pk=pk)
        except Student.DoesNotExist: return None

    def get(self, request, pk):
        s = self._get(pk, request.school)
        if not s: return Response({"error": "Élève introuvable."}, status=404)
        return Response(StudentDetailSerializer(s, context={'request': request}).data)

    def patch(self, request, pk):
        s = self._get(pk, request.school)
        if not s: return Response({"error": "Élève introuvable."}, status=404)
        ser = StudentDetailSerializer(s, data=request.data, partial=True, context={'request': request})
        if not ser.is_valid(): return Response(ser.errors, status=400)
        ser.save()
        return Response(ser.data)

    def delete(self, request, pk):
        s = self._get(pk, request.school)
        if not s: return Response({"error": "Élève introuvable."}, status=404)
        s.is_active = False; s.status = 'inactive'; s.save()
        return Response({"message": f"Élève {s.matricule} désactivé."})


class StudentTransactionsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request, pk):
        try:
            student = Student.objects.for_school(request.school).get(pk=pk)
        except Student.DoesNotExist:
            return Response({"error": "Élève introuvable."}, status=404)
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
# Import Excel / Export Excel · PDF · Word
# ─────────────────────────────────────────────
class ImportStudentsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        s = ImportCSVSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)

        classe = None
        if s.validated_data.get('classe_id'):
            try:
                classe = Classe.objects.for_school(request.school).get(pk=s.validated_data['classe_id'])
            except Classe.DoesNotExist:
                return Response({"error": "Classe introuvable."}, status=404)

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
        """Retourne un template Excel à télécharger."""
        excel_bytes = generate_excel_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_eleves.xlsx"'
        return response


class ExportStudentsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    EXPORT_FORMATS = {
        'excel': (
            export_students_to_excel,
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'liste_eleves.xlsx',
            False,
        ),
        'pdf': (
            export_students_to_pdf,
            'application/pdf',
            'liste_eleves.pdf',
            True,
        ),
        'word': (
            export_students_to_word,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'liste_eleves.docx',
            True,
        ),
    }

    def get(self, request):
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

        qs = Student.objects.for_school(request.school).select_related('classe')
        if request.query_params.get('classe'):
            qs = qs.filter(classe_id=request.query_params['classe'])
        qs = qs.filter(is_active=True)

        exporter, content_type, filename, needs_school = self.EXPORT_FORMATS[fmt]
        payload = exporter(qs, getattr(request.school, 'name', '')) if needs_school else exporter(qs)
        response = HttpResponse(payload, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


# ─────────────────────────────────────────────
# Périodes d'évaluation
# ─────────────────────────────────────────────
class PeriodeListCreateView(AdminWriteTeacherReadMixin, APIView):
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
        return Response(NoteSerializer(qs, many=True, context={'request': request}).data)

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

        try:
            matiere = Matiere.objects.for_school(request.school).get(pk=s.validated_data['matiere_id'])
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=s.validated_data['periode_id'])
        except (Matiere.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": "Matière ou période introuvable."}, status=404)

        if periode.is_closed:
            return Response({"error": "Cette période est clôturée."}, status=400)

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
        return Response(BulletinSerializer(qs, many=True, context={'request': request}).data)


class GenerateBulletinView(APIView):
    """Génère les bulletins pour toute une classe et une période."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        classe_id  = request.data.get('classe_id')
        periode_id = request.data.get('periode_id')

        if not classe_id or not periode_id:
            return Response({"error": "classe_id et periode_id sont requis."}, status=400)

        try:
            classe  = Classe.objects.for_school(request.school).get(pk=classe_id)
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=periode_id)
        except (Classe.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": "Classe ou période introuvable."}, status=404)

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
        try:
            bulletin = Bulletin.objects.for_school(request.school).select_related(
                'student', 'periode', 'classe', 'school', 'signe_par'
            ).get(pk=pk)
        except Bulletin.DoesNotExist:
            return Response({"error": "Bulletin introuvable."}, status=404)

        pdf_bytes = generate_bulletin_pdf(bulletin)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = (
            f'attachment; filename="bulletin_{bulletin.student.matricule}_{bulletin.periode.nom}.pdf"'
        )
        return response


class SignBulletinView(APIView):
    """Signature électronique d'un bulletin par le directeur."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request, pk):
        try:
            bulletin = Bulletin.objects.for_school(request.school).get(pk=pk)
        except Bulletin.DoesNotExist:
            return Response({"error": "Bulletin introuvable."}, status=404)

        if bulletin.signe_par:
            return Response({"error": "Ce bulletin est déjà signé."}, status=400)

        sig_hash = signer_bulletin(bulletin, request.user)
        return Response({
            "message":  "Bulletin signé avec succès.",
            "hash":     sig_hash,
            "signe_par": request.user.get_full_name(),
            "date":      bulletin.signature_date.isoformat(),
        })
