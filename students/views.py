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
class NiveauListCreateView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = Niveau.objects.for_school(request.school).order_by('ordre')
        return Response(NiveauSerializer(qs, many=True).data)

    def post(self, request):
        s = NiveauSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        nom = (s.validated_data.get('nom') or '').strip()
        if Niveau.objects.for_school(request.school).filter(
                nom__iexact=nom,
        ).exists():
            return Response(
                {"error": f"Un niveau « {nom} » existe déjà pour votre école."},
                status=400,
            )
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
        nom = (s.validated_data.get('nom') or '').strip()
        niveau = s.validated_data.get('niveau')
        exists = Serie.objects.for_school(request.school).filter(nom__iexact=nom)
        if niveau:
            exists = exists.filter(niveau=niveau)
        if exists.exists():
            return Response(
                {"error": f"Une série « {nom} » existe déjà pour cette catégorie."},
                status=400,
            )
        s.save(school=request.school)
        return Response(s.data, status=201)


class SerieDetailView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try:
            return Serie.objects.for_school(school).get(pk=pk)
        except Serie.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Série introuvable."}, status=404)
        return Response(SerieSerializer(obj).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Série introuvable."}, status=404)
        s = SerieSerializer(obj, data=request.data, partial=True, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Série introuvable."}, status=404)
        if obj.classes.filter(is_active=True).exists():
            return Response({"error": "Cette série est utilisée par des classes actives."}, status=400)
        obj.delete()
        return Response(status=204)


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
            'class_group_naming': request.school.class_group_naming or 'mixed',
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
        year = request.query_params.get('year') or resolve_current_year(request.school)
        return Response({
            'annee_scolaire': year,
            'education_system': request.school.education_system or '',
            'form4_mode': request.school.form4_mode or '',
            'class_group_naming': request.school.class_group_naming or 'mixed',
            'offers': list_offers(request.school, year),
        })

    def put(self, request):
        if not CatalogLevel.objects.exists():
            seed_catalog()
        year = request.data.get('annee_scolaire') or resolve_current_year(request.school)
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
class ClasseListCreateView(AdminWriteAttendanceReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsAttendanceStaff]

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
        nom = (s.validated_data.get('nom') or '').strip()
        if Classe.objects.for_school(request.school).filter(
                nom__iexact=nom,
        ).exists():
            return Response(
                {"error": (
                    f"Une classe « {nom} » existe déjà dans votre école. "
                    "Un nom de classe doit être unique (ex. « 6ème A », « 6ème B »)."
                )},
                status=400,
            )
        try:
            s.save(school=request.school)
        except IntegrityError:
            return Response(
                {"error": (
                    "Une classe portant ce nom existe déjà dans votre école. "
                    "Choisissez un autre nom."
                )},
                status=400,
            )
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

        # ── Matières « libres » : l'école crée ses propres matières ──
        # Scope strictement tenant : Matiere(school, classe, nom). Le catalogue
        # n'est nécessaire que pour les suggestions officielles, jamais pour
        # créer : une école a le plein pouvoir sur SES classes.
        custom_subjects = request.data.get('custom_subjects')
        if isinstance(custom_subjects, list) and custom_subjects:
            created_ids = []
            errors = []
            for item in custom_subjects:
                nom = (item.get('nom') or '').strip()
                if not nom:
                    errors.append("Le nom de la matière est requis.")
                    continue
                if Matiere.objects.for_school(request.school).filter(
                        classe=classe, nom__iexact=nom, is_active=True,
                ).exists():
                    errors.append(f"La matière « {nom} » existe déjà pour cette classe.")
                    continue
                try:
                    coefficient = Decimal(str(item.get('coefficient') or '1.00'))
                except (InvalidOperation, TypeError, ValueError):
                    coefficient = Decimal('1.00')
                try:
                    taux = Decimal(str(item['taux_horaire']))
                except (KeyError, InvalidOperation, TypeError, ValueError):
                    taux = None
                matiere = Matiere.objects.create(
                    school=request.school, classe=classe, nom=nom,
                    coefficient=coefficient, taux_horaire=taux, is_active=True,
                )
                created_ids.append(matiere.id)
            matieres = Matiere.objects.for_school(request.school).filter(
                classe=classe, is_active=True,
            ).select_related('enseignant', 'catalog_subject', 'classe').prefetch_related('enseignants')
            payload = {
                'created_ids': created_ids,
                'matieres': MatiereSerializer(
                    matieres, many=True, context={'request': request}
                ).data,
                'suggestions': suggested_subjects_for_classe(request.school, classe),
            }
            if errors:
                payload['warnings'] = errors
            status = 201 if created_ids else 400
            if errors and not created_ids:
                payload = {'error': ' '.join(errors), **payload}
            return Response(payload, status=status)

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
class StudentListCreateView(AdminWriteAttendanceReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsAttendanceStaff]

    def get(self, request):
        from finances.services.pension import (
            build_payments_map,
            core_payable_fees,
            filter_student_ids_by_payment,
            student_payment_snapshots,
        )

        qs = Student.objects.for_school(request.school).select_related('classe', 'classe__niveau')
        classe_param = request.query_params.get('classe')
        pending_param = (request.query_params.get('pending_orientation') or '').strip().lower()
        if pending_param in ('1', 'true', 'yes') or classe_param == '__pending__':
            qs = qs.filter(classe__isnull=True)
        elif classe_param:
            qs = qs.filter(classe_id=classe_param)
        if request.query_params.get('niveau'):
            qs = qs.filter(classe__niveau_id=request.query_params['niveau'])
        if request.query_params.get('status'):
            qs = qs.filter(status=request.query_params['status'])
        is_active = request.query_params.get('active', 'true')
        qs = qs.filter(is_active=is_active.lower() == 'true')
        s = capped_search(request.query_params.get('search'))
        if s:
            from django.db.models import CharField, Value
            from django.db.models.functions import Concat
            words = s.strip().split()
            qs = qs.annotate(
                _fn_np=Concat('nom', Value(' '), 'prenom', output_field=CharField()),
                _fn_pn=Concat('prenom', Value(' '), 'nom', output_field=CharField()),
            )
            try:
                qs.filter(nom__unaccent__icontains='test').exists()
                lookup = '__unaccent__icontains'
            except Exception:
                lookup = '__icontains'

            q_search = Q()
            for w in words:
                q_search &= (
                    Q(**{f'nom{lookup}': w})
                    | Q(**{f'prenom{lookup}': w})
                    | Q(matricule__icontains=w)
                    | Q(**{f'_fn_np{lookup}': w})
                    | Q(**{f'_fn_pn{lookup}': w})
                )
            qs = qs.filter(q_search)

        payment_filter = (
            request.query_params.get('payment_filter')
            or request.query_params.get('payment_status')
            or ''
        ).strip()
        if payment_filter:
            matched_ids = filter_student_ids_by_payment(request.school, qs, payment_filter)
            qs = qs.filter(id__in=matched_ids or [])

        page = safe_int(request.query_params.get('page', 1), default=1, min_val=1, max_val=10000)
        page_size = safe_int(request.query_params.get('page_size', 25), default=25, min_val=1, max_val=500)
        total = qs.count()
        start = (page - 1) * page_size
        page_qs = list(qs[start:start + page_size])

        fees = core_payable_fees(request.school)
        payments_map = build_payments_map(
            request.school,
            student_ids=[st.id for st in page_qs],
        )
        snapshots = student_payment_snapshots(
            request.school, page_qs, fees=fees, payments_map=payments_map,
        )

        return Response({
            'count': total, 'page': page,
            'pages': (total + page_size - 1) // page_size if page_size else 1,
            'results': StudentListSerializer(
                page_qs,
                many=True,
                context={
                    'request': request,
                    'payment_snapshots': snapshots,
                },
            ).data,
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


class StudentPhotoView(APIView):
    """
    Stream photo élève — JWT (même école) ou URL signée (img src).
    Pas de /media/students/ public.
    """
    def get_permissions(self):
        # Signature query → accès sans JWT ; sinon staff école
        if verify_student_photo_signature(
            self.kwargs.get('pk'),
            self.request.query_params.get('sid'),
            self.request.query_params.get('exp'),
            self.request.query_params.get('sig'),
        ):
            return [AllowAny()]
        return [IsAuthenticated(), IsSameSchool(), IsStaffReader()]

    def get(self, request, pk):
        signed_ok = verify_student_photo_signature(
            pk,
            request.query_params.get('sid'),
            request.query_params.get('exp'),
            request.query_params.get('sig'),
        )
        if signed_ok:
            try:
                student = Student.objects.get(
                    pk=pk, school_id=request.query_params.get('sid'),
                )
            except Student.DoesNotExist:
                return Response({"error": "Photo introuvable."}, status=404)
        else:
            try:
                student = Student.objects.for_school(request.school).get(pk=pk)
            except Student.DoesNotExist:
                return Response({"error": "Élève introuvable."}, status=404)

        if not student.photo:
            return Response({"error": "Photo introuvable."}, status=404)
        try:
            full = safe_media_path(student.photo.name)
        except Exception:
            return Response({"error": "Photo introuvable."}, status=404)
        if not full.is_file():
            return Response({"error": "Photo introuvable."}, status=404)
        response = FileResponse(open(full, 'rb'), as_attachment=False)
        response['Cache-Control'] = 'private, max-age=3600'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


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


class ImportNotesView(APIView):
    """Import Excel notes (mode flat) — admin et enseignant."""
    permission_classes = [IsAuthenticated, IsAdminOrTeacher]

    def post(self, request):
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        from .excel_import import import_notes_from_file
        from core.permissions import active_role
        result = import_notes_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            user=request.user,
            active_role=active_role(request),
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        from .excel_import import generate_notes_template
        excel_bytes = generate_notes_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_notes.xlsx"'
        return response


class ImportStructureView(APIView):
    """Import Excel structure classes — admin."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        from .excel_import import import_structure_from_file
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        result = import_structure_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            maj_existants=maj,
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        from .excel_import import generate_structure_template
        excel_bytes = generate_structure_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_structure_classes.xlsx"'
        return response


class ImportMatieresView(APIView):
    """Import Excel matières — admin."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        from .excel_import import import_matieres_from_file
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        result = import_matieres_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            maj_existants=maj,
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        from .excel_import import generate_matieres_template
        excel_bytes = generate_matieres_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_matieres.xlsx"'
        return response


class ImportPeriodesView(APIView):
    """Import Excel périodes d'évaluation — admin."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        from .excel_import import import_periodes_from_file
        maj = str(request.data.get('maj_existants', 'true')).lower() in ('true', '1', 'oui', 'yes')
        result = import_periodes_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            maj_existants=maj,
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        from .excel_import import generate_periodes_template
        excel_bytes = generate_periodes_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_periodes.xlsx"'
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
        search = capped_search(request.query_params.get('search'))
        if search:
            qs = qs.filter(
                Q(nom__icontains=search)
                | Q(prenom__icontains=search)
                | Q(matricule__icontains=search)
            )
        status = (request.query_params.get('status') or '').strip().lower()
        if status in ('active', 'actif'):
            qs = qs.filter(is_active=True)
        elif status in ('inactive', 'inactif'):
            qs = qs.filter(is_active=False)
        elif request.query_params.get('active', '').lower() == 'false':
            pass  # no default filter
        else:
            # Par défaut : actifs uniquement (sauf si status=all)
            if status not in ('all', 'tous', '*'):
                qs = qs.filter(is_active=True)

        payment_filter = (
            request.query_params.get('payment_filter')
            or request.query_params.get('payment_status')
            or ''
        ).strip()
        payment_snapshots = {}
        if payment_filter:
            from finances.services.pension import filter_student_ids_by_payment
            matched_ids = filter_student_ids_by_payment(request.school, qs, payment_filter)
            qs = qs.filter(id__in=matched_ids or [])

        # Annoter le statut paiement pour la colonne export
        from finances.services.pension import (
            build_payments_map,
            core_payable_fees,
            student_payment_snapshots,
        )
        students_list = list(qs)
        fees = core_payable_fees(request.school)
        payments_map = build_payments_map(
            request.school,
            student_ids=[st.id for st in students_list],
        )
        payment_snapshots = student_payment_snapshots(
            request.school, students_list, fees=fees, payments_map=payments_map,
        )
        for st in students_list:
            st._export_payment_status = payment_snapshots[st.id]['status']
            st._export_is_debtor = payment_snapshots[st.id]['is_debtor']

        exporter, content_type, filename, needs_school = self.EXPORT_FORMATS[fmt]
        # Langue UI (FR/EN) pour l'export opérationnel de liste
        from schools.document_i18n import is_ui_english
        en = is_ui_english(request)
        if en:
            filename = {
                'excel': 'student_list.xlsx',
                'pdf': 'student_list.pdf',
                'word': 'student_list.docx',
            }.get(fmt, filename)
        else:
            filename = {
                'excel': 'liste_eleves.xlsx',
                'pdf': 'liste_eleves.pdf',
                'word': 'liste_eleves.docx',
            }.get(fmt, filename)

        try:
            if fmt == 'pdf':
                payload = exporter(
                    students_list,
                    getattr(request.school, 'name', ''),
                    school=request.school,
                    payment_filter=payment_filter or None,
                    request=request,
                )
            elif fmt == 'word':
                payload = exporter(
                    students_list,
                    getattr(request.school, 'name', ''),
                    school=request.school,
                    request=request,
                )
            elif fmt == 'excel':
                payload = exporter(students_list, school=request.school, request=request)
            else:
                payload = exporter(students_list)
        except Exception:
            logger.exception('Export élèves échoué (%s)', fmt)
            return Response(
                {"error": "Erreur lors de la génération de l'export."},
                status=500,
            )
        response = HttpResponse(payload, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


# ─────────────────────────────────────────────
# Périodes d'évaluation
# ─────────────────────────────────────────────
class PeriodeListCreateView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        from schools.academic_year import resolve_current_year
        from students.period_structure import ensure_period_structure, periodes_emises

        annee = request.query_params.get('annee') or resolve_current_year(request.school)
        ensure_period_structure(request.school, annee)

        emises = request.query_params.get('emises') in ('1', 'true', 'True')
        if emises:
            ordered = periodes_emises(request.school, annee)
            return Response(
                PeriodeEvaluationSerializer(
                    ordered, many=True, context={'request': request},
                ).data
            )

        qs = PeriodeEvaluation.objects.for_school(request.school).filter(annee_scolaire=annee)
        type_periode = request.query_params.get('type_periode')
        if type_periode:
            qs = qs.filter(type_periode=type_periode)
        qs = qs.order_by('type_periode', 'numero')
        return Response(
            PeriodeEvaluationSerializer(qs, many=True, context={'request': request}).data
        )

    def post(self, request):
        s = PeriodeEvaluationSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)
        s.save(school=request.school)
        return Response(s.data, status=201)


class PeriodeDetailView(AdminWriteTeacherReadMixin, APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try:
            return PeriodeEvaluation.objects.for_school(school).get(pk=pk)
        except PeriodeEvaluation.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Période introuvable."}, status=404)
        return Response(PeriodeEvaluationSerializer(obj, context={'request': request}).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Période introuvable."}, status=404)
        s = PeriodeEvaluationSerializer(
            obj, data=request.data, partial=True, context={'request': request},
        )
        if not s.is_valid():
            return Response(s.errors, status=400)
        s.save()
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Période introuvable."}, status=404)
        if obj.notes.exists():
            return Response({"error": "Cette période contient des notes."}, status=400)
        if obj.bulletins.exists():
            return Response({"error": "Cette période contient des bulletins."}, status=400)
        obj.delete()
        return Response(status=204)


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


class NoteDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def _get(self, pk, school):
        try:
            return Note.objects.for_school(school).select_related('student', 'matiere', 'periode').get(pk=pk)
        except Note.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Note introuvable."}, status=404)
        return Response(NoteSerializer(obj, context={'request': request}).data)

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Note introuvable."}, status=404)
        if obj.periode.is_closed:
            return Response({"error": "Cette période est clôturée."}, status=400)
        s = NoteSerializer(obj, data=request.data, partial=True, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        s.save(saisie_par=request.user)
        return Response(s.data)

    def delete(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Note introuvable."}, status=404)
        if obj.periode.is_closed:
            return Response({"error": "Cette période est clôturée."}, status=400)
        obj.delete()
        return Response(status=204)


class BulkNoteView(APIView):
    """Saisie en masse des notes pour une matière et une période."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def post(self, request):
        s = BulkNoteSerializer(data=request.data, context={'request': request})
        if not s.is_valid(): return Response(s.errors, status=400)

        try:
            matiere = Matiere.objects.for_school(request.school).get(pk=s.validated_data['matiere_id'])
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=s.validated_data['periode_id'])
        except (Matiere.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": "Matière ou période introuvable."}, status=404)

        if periode.is_closed:
            return Response({"error": "Cette période est clôturée."}, status=400)

        from students.archives import assert_periode_writable

        try:
            assert_periode_writable(request.school, periode)
        except PermissionDenied as exc:
            return Response({"error": exc.detail if hasattr(exc, 'detail') else str(exc)}, status=403)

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
# Stats pédagogie (KPIs dashboard)
# ─────────────────────────────────────────────
class AcademicsStatsView(APIView):
    """
    KPIs légers : classes avec notes / bulletins pour une période.
    GET /students/academics/stats/?periode=<id>
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        school = request.school
        periode_id = request.query_params.get('periode')
        classes_qs = Classe.objects.for_school(school).filter(is_active=True)
        classes_total = classes_qs.count()

        notes_qs = Note.objects.for_school(school).select_related('matiere', 'student')
        bulletins_qs = Bulletin.objects.for_school(school)
        # Filtre période optionnel : sans paramètre → toutes les périodes (KPI globaux)
        if periode_id and str(periode_id).isdigit():
            notes_qs = notes_qs.filter(periode_id=periode_id)
            bulletins_qs = bulletins_qs.filter(periode_id=periode_id)

        # Compter via matiere.classe OU student.classe (robustesse)
        note_class_ids = set(
            cid for cid in notes_qs.values_list('matiere__classe_id', flat=True) if cid
        )
        note_class_ids |= set(
            cid for cid in notes_qs.values_list('student__classe_id', flat=True) if cid
        )
        bulletin_class_ids = set(
            cid for cid in bulletins_qs.values_list('classe_id', flat=True) if cid
        )

        return Response({
            'classes_total': classes_total,
            'classes_with_notes': len(note_class_ids),
            'classes_with_bulletins': len(bulletin_class_ids),
            'notes_count': notes_qs.count(),
            'bulletins_count': bulletins_qs.count(),
            'periode_id': int(periode_id) if periode_id and str(periode_id).isdigit() else None,
        })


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
        summary = request.query_params.get('summary') in ('1', 'true', 'True')
        context = {'request': request, 'summary': summary}
        return Response(BulletinSerializer(qs, many=True, context=context).data)


class GenerateBulletinView(APIView):
    """Génère les bulletins pour toute une classe et une période.

    Réservé à l'admin de l'école (proviseur / censeur) ou au professeur
    principal assigné à la classe.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from core.permissions import _role_allowed, user_belongs_to_request_school
        from students.period_structure import is_periode_emise

        if not getattr(request, 'school', None):
            return Response({"error": "École introuvable pour ce compte."}, status=400)
        if not user_belongs_to_request_school(request.user, request):
            return Response({"error": "Accès refusé : vous n'appartenez pas à cette école."}, status=403)

        classe_id  = request.data.get('classe_id')
        periode_id = request.data.get('periode_id')

        if not classe_id or not periode_id:
            return Response({"error": "classe_id et periode_id sont requis."}, status=400)

        try:
            classe  = Classe.objects.for_school(request.school).get(pk=classe_id)
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=periode_id)
        except (Classe.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": "Classe ou période introuvable."}, status=404)

        is_admin = _role_allowed(request, request.user, ('admin',))
        is_titulaire = (classe.titulaire_id == request.user.id)
        if not (is_admin or is_titulaire):
            return Response({
                "error": "Seul un administrateur ou le professeur principal assigné à cette classe peut générer les bulletins."
            }, status=403)

        if not is_periode_emise(request.school, periode):
            mode_label = request.school.get_mode_bulletin_display()
            return Response({
                "error": (
                    f"La période « {periode.nom} » n'est pas émise dans le mode bulletin "
                    f"« {mode_label} »."
                ),
            }, status=400)

        from students.archives import assert_periode_writable

        try:
            assert_periode_writable(request.school, periode)
        except PermissionDenied as exc:
            return Response({"error": exc.detail if hasattr(exc, 'detail') else str(exc)}, status=403)

        from students.services import sync_bulletin_absences

        students  = Student.objects.for_school(request.school).filter(classe=classe, is_active=True)
        effectif  = students.count()
        generated = []
        moyennes  = []

        for student in students:
            bulletin, _ = Bulletin.objects.update_or_create(
                school=request.school, student=student, periode=periode,
                defaults={'classe': classe}
            )
            moy = bulletin.calculer_moyenne()
            sync_bulletin_absences(bulletin)
            if moy is not None:
                moyennes.append((student.id, float(moy), bulletin))

        # Calcul des rangs (effectif = taille réelle de la classe)
        moyennes.sort(key=lambda x: x[1], reverse=True)
        for rang, (sid, moy, bull) in enumerate(moyennes, 1):
            bull.rang = rang
            bull.effectif_classe = effectif
            bull.generated_at = timezone.now()
            bull.save(update_fields=['rang', 'effectif_classe', 'generated_at'])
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
                'student', 'periode', 'classe', 'classe__catalog_level',
                'classe__niveau', 'classe__niveau__catalog_level',
                'school', 'signe_par',
            ).get(pk=pk)
        except Bulletin.DoesNotExist:
            return Response({"error": "Bulletin introuvable."}, status=404)

        lang = request.query_params.get('lang')
        pdf_bytes = generate_bulletin_pdf(bulletin, lang=lang)
        lang_suffix = f"_{lang.lower()}" if lang in ('fr', 'en') else ""
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = (
            f'attachment; filename="bulletin_{bulletin.student.matricule}_{bulletin.periode.nom}{lang_suffix}.pdf"'
        )
        return response


class BulkDownloadBulletinsView(APIView):
    """PDF unique : tous les bulletins d'une classe + période (ordre alphabétique)."""
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        from core.pdf_utils import merge_pdf_bytes

        classe_id = request.query_params.get('classe_id') or request.query_params.get('classe')
        periode_id = request.query_params.get('periode_id') or request.query_params.get('periode')
        if not classe_id or not periode_id:
            return Response(
                {"error": "classe_id et periode_id sont requis."},
                status=400,
            )

        if str(request.query_params.get('async') or '') in ('1', 'true', 'True'):
            try:
                from edupro.tasks import bulk_bulletins_pdf_task
                async_result = bulk_bulletins_pdf_task.delay(
                    request.school.id, int(classe_id), int(periode_id),
                )
                return Response(
                    {'task_id': async_result.id, 'status': 'queued'},
                    status=202,
                )
            except Exception:
                # Celery indisponible → génération synchrone
                pass

        try:
            classe = Classe.objects.for_school(request.school).get(pk=classe_id)
            periode = PeriodeEvaluation.objects.for_school(request.school).get(pk=periode_id)
        except (Classe.DoesNotExist, PeriodeEvaluation.DoesNotExist):
            return Response({"error": "Classe ou période introuvable."}, status=404)

        bulletins = list(
            Bulletin.objects.for_school(request.school)
            .filter(classe=classe, periode=periode)
            .select_related(
                'student', 'periode', 'classe', 'classe__catalog_level',
                'classe__niveau', 'classe__niveau__catalog_level',
                'school', 'signe_par',
            )
            .order_by('student__nom', 'student__prenom', 'student__matricule')
        )
        if not bulletins:
            return Response(
                {"error": "Aucun bulletin pour cette classe et période."},
                status=404,
            )

        lang = request.query_params.get('lang')
        chunks = [generate_bulletin_pdf(b, lang=lang) for b in bulletins]
        try:
            pdf_bytes = merge_pdf_bytes(chunks)
        except Exception as exc:
            logger.exception("Échec de la fusion PDF des bulletins: %s", exc)
            return Response(
                {"error": "Échec lors de la génération du fichier PDF groupé."},
                status=500,
            )

        safe_classe = (classe.nom or 'classe').replace(' ', '_')
        safe_periode = (periode.nom or 'periode').replace(' ', '_')
        lang_suffix = f"_{lang.lower()}" if lang in ('fr', 'en') else ""
        filename = f"bulletins_{safe_classe}_{safe_periode}{lang_suffix}.pdf"
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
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


# ─────────────────────────────────────────────
# Tableau d'honneur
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
