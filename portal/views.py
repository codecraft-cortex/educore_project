"""
Portail élève / parent — vues API lecture seule + liaison admin.
"""
import re
import secrets

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from django.db.models import Sum

from accounts.models import CustomUser, UserSchool
from attendance.models import Attendance
from core.permissions import IsSameSchool, IsSchoolAdmin, IsStudentOrParent, active_role
from finances.models import Transaction
from finances.serializers import TransactionListSerializer
from portal.serializers import PortalLinkSerializer, PortalNoteSerializer, PortalStudentSerializer
from portal.services import get_portal_students, resolve_portal_student
from students.models import Bulletin, HonorRollAward, Note, ParentAccess, Student
from students.serializers import BulletinSerializer
from students.services import generate_bulletin_pdf


def _student_ids_from_request(request):
    """IDs élèves ciblés (query param student_id pour parent)."""
    qs = get_portal_students(request)
    student_id = request.query_params.get('student_id')
    if student_id:
        qs = qs.filter(pk=student_id)
    return list(qs.values_list('pk', flat=True))


def _student_summary(student):
    return PortalStudentSerializer(student).data


class PortalMeView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request):
        role = active_role(request)
        payload = {
            'role': role,
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
            },
        }
        if role == 'student':
            student = resolve_portal_student(request)
            if not student:
                return Response(
                    {'error': 'Aucun profil élève lié à ce compte.'},
                    status=404,
                )
            payload['student'] = _student_summary(student)
        else:
            children = get_portal_students(request).select_related('classe')
            payload['children'] = [_student_summary(s) for s in children]
        return Response(payload)


class PortalGradesView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request):
        student_ids = _student_ids_from_request(request)
        if not student_ids:
            return Response({'results': []})

        periode_id = request.query_params.get('periode_id')
        qs = (
            Note.objects.for_school(request.school)
            .filter(student_id__in=student_ids)
            .select_related('matiere', 'periode', 'student')
            .order_by('-periode__numero', 'matiere__nom')
        )
        if periode_id:
            qs = qs.filter(periode_id=periode_id)

        return Response({'results': PortalNoteSerializer(qs, many=True).data})


class PortalAttendanceView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request):
        student_ids = _student_ids_from_request(request)
        if not student_ids:
            return Response({'results': []})

        limit = min(int(request.query_params.get('limit', 30)), 100)
        qs = (
            Attendance.objects.for_school(request.school)
            .filter(student_id__in=student_ids)
            .select_related('student', 'classe')
            .order_by('-date')[:limit]
        )
        results = [
            {
                'id': a.id,
                'student_id': a.student_id,
                'student_nom': a.student.nom_complet,
                'date': a.date.isoformat(),
                'status': a.status,
                'status_display': a.get_status_display(),
                'classe_nom': a.classe.nom if a.classe_id else '',
                'notes': a.notes,
            }
            for a in qs
        ]
        return Response({'results': results})


class PortalPaymentsView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request):
        student_ids = _student_ids_from_request(request)
        if not student_ids:
            return Response({'results': []})

        qs = (
            Transaction.objects.for_school(request.school)
            .confirmed_payments()
            .filter(student_id__in=student_ids)
            .select_related('student', 'fee_type', 'recorded_by')
            .order_by('-created_at')[:50]
        )
        return Response({'results': TransactionListSerializer(qs, many=True).data})


class PortalBulletinsView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request):
        student_ids = _student_ids_from_request(request)
        if not student_ids:
            return Response({'results': []})

        qs = (
            Bulletin.objects.for_school(request.school)
            .filter(student_id__in=student_ids)
            .select_related('student', 'periode', 'classe')
            .order_by('-periode__numero')
        )
        return Response({'results': BulletinSerializer(qs, many=True).data})


class PortalBulletinDownloadView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request, pk):
        student_ids = list(get_portal_students(request).values_list('pk', flat=True))
        try:
            bulletin = (
                Bulletin.objects.for_school(request.school)
                .select_related('student', 'periode', 'classe', 'school', 'signe_par')
                .get(pk=pk, student_id__in=student_ids)
            )
        except Bulletin.DoesNotExist:
            return Response({'error': 'Bulletin introuvable.'}, status=404)

        lang = request.query_params.get('lang')
        pdf_bytes = generate_bulletin_pdf(bulletin, lang=lang)
        lang_suffix = f"_{lang.lower()}" if lang in ('fr', 'en') else ""
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = (
            f'attachment; filename="bulletin_{bulletin.student.matricule}_{bulletin.periode.nom}{lang_suffix}.pdf"'
        )
        return response


class PortalArchiveYearsView(APIView):
    """Rubrique Archives pour élèves / parents : années archivées de l'école."""
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request):
        from students.archives import archived_years_list

        return Response({'years': archived_years_list(request.school)})


class PortalArchiveDossierView(APIView):
    """
    Dossier scolaire LÉCTURE des années passées pour un élève lié au compte
    (parent : student_id parmi ses enfants). Bulletins consultables et
    imprimables via /api/portal/bulletins/<pk>/download/ (déjà scannée).
    """
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request, year):
        from students.archives import year_summary
        from students.models import PeriodeEvaluation

        student_ids = _student_ids_from_request(request)
        if not student_ids:
            return Response({'results': []})

        summary = year_summary(request.school, year)
        if summary is None:
            return Response({"error": "Année introuvable pour cette école."}, status=404)

        periodes = list(
            PeriodeEvaluation.objects.for_school(request.school)
            .filter(annee_scolaire=year)
            .order_by('type_periode', 'numero')
        )
        periode_ids = [p.id for p in periodes]

        results = []
        for student in Student.objects.for_school(request.school).filter(
                pk__in=student_ids):
            bulletins = (
                Bulletin.objects.for_school(request.school)
                .filter(student=student, periode_id__in=periode_ids)
                .select_related('periode')
                .order_by('periode__type_periode', 'periode__numero')
            )
            awards = (
                HonorRollAward.objects.for_school(request.school)
                .filter(student=student, periode_id__in=periode_ids)
                .select_related('periode')
                .order_by('periode__numero')
            )
            paid = (
                Transaction.objects.for_school(request.school)
                .confirmed_payments()
                .filter(student=student, academic_year=year)
                .aggregate(total=Sum('amount'))
            )
            classe_nom = next(
                (c['nom'] for c in summary['classes']
                 if any(cn['id'] == student.id for cn in c['students'])),
                '',
            )
            results.append({
                'student': PortalStudentSerializer(student).data,
                'classe_nom': classe_nom,
                'bulletins': BulletinSerializer(bulletins, many=True).data,
                'honor_awards': [
                    {
                        'id': a.id,
                        'periode_nom': a.periode.nom,
                        'reason': a.reason or '',
                    }
                    for a in awards
                ],
                'payments_total': float(paid['total'] or 0),
            })
        return Response({'year': year, 'results': results})


class PortalArchiveHonorRollDownloadView(APIView):
    """PDF du tableau d'honneur pour la rubrique archives (élève / parent)."""
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request, pk):
        from students.honor_roll import generate_honor_roll_pdf
        from schools.document_i18n import honor_roll_api_messages, is_document_english

        student_ids = list(get_portal_students(request).values_list('pk', flat=True))
        try:
            award = (
                HonorRollAward.objects.for_school(request.school)
                .select_related(
                    'student', 'classe', 'periode', 'school', 'issued_by',
                )
                .get(pk=pk, student_id__in=student_ids)
            )
        except HonorRollAward.DoesNotExist:
            msgs = honor_roll_api_messages(is_document_english(request.school))
            return Response({'error': msgs['award_not_found']}, status=404)

        pdf_bytes = generate_honor_roll_pdf(award)
        filename = f"tableau_honneur_{award.student.matricule}_{award.periode.nom}.pdf".replace(' ', '_')
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class PortalArchiveStudentsView(APIView):
    """Liste des élèves liés (encapsulée d'arbre d'archive, par année)."""
    permission_classes = [IsAuthenticated, IsSameSchool, IsStudentOrParent]

    def get(self, request, year):
        from students.archives import year_summary

        summary = year_summary(request.school, year)
        if summary is None:
            return Response({"error": "Année introuvable pour cette école."}, status=404)
        student_ids = list(_student_ids_from_request(request))
        students = [
            {
                **st,
                'classe_id': c['id'],
                'classe_nom': c['nom'],
            }
            for c in summary['classes']
            for st in c['students']
            if st['id'] in student_ids
        ]
        return Response({'year': year, 'results': students})


class PortalLinkView(APIView):
    """Liaison compte ↔ élève (admin école)."""
    permission_classes = [IsAuthenticated, IsSameSchool, IsSchoolAdmin]

    def get(self, request):
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id requis.'}, status=400)
        try:
            student = Student.objects.for_school(request.school).get(pk=student_id)
        except Student.DoesNotExist:
            return Response({'error': 'Élève introuvable.'}, status=404)

        student_user = None
        if student.user_id:
            student_user = {
                'id': student.user_id,
                'username': student.user.username,
            }

        parents = [
            {
                'id': pa.user_id,
                'username': pa.user.username,
                'access_id': pa.id,
            }
            for pa in ParentAccess.objects.filter(
                school=request.school, student=student,
            ).select_related('user')
        ]
        return Response({
            'student_id': student.id,
            'student_user': student_user,
            'parents': parents,
        })

    @transaction.atomic
    def post(self, request):
        serializer = PortalLinkSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        user = serializer.validated_data['user']
        student = serializer.validated_data['student']
        role = serializer.validated_data['role']
        school = request.school

        UserSchool.objects.update_or_create(
            user=user,
            school=school,
            role=role,
            defaults={'is_active': True},
        )

        if role == 'student':
            other = Student.objects.for_school(school).filter(user=user).exclude(pk=student.pk).first()
            if other:
                return Response(
                    {'error': f'Ce compte est déjà lié à {other.nom_complet}.'},
                    status=400,
                )
            student.user = user
            student.save(update_fields=['user', 'updated_at'])
            message = 'Compte élève lié.'
        else:
            ParentAccess.objects.get_or_create(
                user=user,
                student=student,
                school=school,
            )
            message = 'Accès parent créé.'

        return Response({'message': message}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        user_id = request.data.get('user_id')
        student_id = request.data.get('student_id')
        role = request.data.get('role')
        if not all([user_id, student_id, role]):
            return Response({'error': 'user_id, student_id et role requis.'}, status=400)

        school = request.school
        try:
            student = Student.objects.for_school(school).get(pk=student_id)
        except Student.DoesNotExist:
            return Response({'error': 'Élève introuvable.'}, status=404)

        if role == 'student':
            if student.user_id == int(user_id):
                student.user = None
                student.save(update_fields=['user', 'updated_at'])
        elif role == 'parent':
            ParentAccess.objects.filter(
                user_id=user_id, student=student, school=school,
            ).delete()
        else:
            return Response({'error': 'role invalide.'}, status=400)

        if not ParentAccess.objects.filter(user_id=user_id, school=school).exists():
            if not Student.objects.for_school(school).filter(user_id=user_id).exists():
                UserSchool.objects.filter(
                    user_id=user_id, school=school, role=role,
                ).update(is_active=False)

        return Response({'message': 'Liaison supprimée.'})


class PortalInviteView(APIView):
    """
    Crée (ou réutilise) un compte parent et le lie à un élève.
    Retourne le mot de passe généré une seule fois si non fourni.
    """
    permission_classes = [IsAuthenticated, IsSameSchool, IsSchoolAdmin]

    @transaction.atomic
    def post(self, request):
        student_id = request.data.get('student_id')
        email = (request.data.get('email') or '').strip().lower()
        username = (request.data.get('username') or '').strip()
        first_name = (request.data.get('first_name') or '').strip()
        last_name = (request.data.get('last_name') or '').strip()
        password = request.data.get('password') or ''

        if not student_id:
            return Response({'error': 'student_id requis.'}, status=400)
        if not email and not username:
            return Response({'error': 'email ou username requis.'}, status=400)

        try:
            student = Student.objects.for_school(request.school).get(pk=student_id)
        except Student.DoesNotExist:
            return Response({'error': 'Élève introuvable.'}, status=404)

        if not username:
            base = re.sub(r'[^a-z0-9._-]', '', email.split('@')[0].lower()) or 'parent'
            username = base
            n = 1
            while CustomUser.objects.filter(username=username).exists():
                n += 1
                username = f'{base}{n}'

        generated = False
        if not password:
            password = secrets.token_urlsafe(10)
            generated = True
        try:
            validate_password(password)
        except DjangoValidationError as exc:
            return Response({'password': list(exc.messages)}, status=400)

        user = None
        created_user = False
        if email:
            user = CustomUser.objects.filter(email__iexact=email, is_active=True).first()
        if user is None:
            user = CustomUser.objects.filter(username__iexact=username, is_active=True).first()

        if user is None:
            if CustomUser.objects.filter(username__iexact=username).exists():
                return Response({'error': 'Ce nom d’utilisateur existe déjà.'}, status=400)
            user = CustomUser(
                username=username,
                email=email,
                first_name=first_name or (student.nom_parent.split()[0] if student.nom_parent else ''),
                last_name=last_name or (
                    ' '.join(student.nom_parent.split()[1:]) if student.nom_parent else ''
                ),
                role='readonly',
            )
            user.set_password(password)
            user.save()
            created_user = True
        elif generated:
            # Compte existant : ne pas écraser le MDP
            generated = False
            password = None

        UserSchool.objects.update_or_create(
            user=user,
            school=request.school,
            role='parent',
            defaults={'is_active': True},
        )
        ParentAccess.objects.get_or_create(
            user=user,
            student=student,
            school=request.school,
        )

        payload = {
            'message': 'Invitation parent créée.' if created_user else 'Accès parent lié.',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
            },
            'student_id': student.id,
            'created_user': created_user,
        }
        if generated and password:
            payload['temporary_password'] = password
        return Response(payload, status=status.HTTP_201_CREATED)
