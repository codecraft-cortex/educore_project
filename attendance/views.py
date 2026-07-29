"""
Gescole – Vues Attendance
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction as db_transaction

from core.permissions import IsTeacherOrAbove
from students.models import Classe, Student
from .models import Attendance, AttendanceSession
from .serializers import (
    AttendanceSerializer,
    AttendanceSessionSerializer,
    BulkAttendanceSerializer,
)

logger = logging.getLogger('gescole')


class AttendanceSessionListView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        qs = AttendanceSession.objects.for_school(request.school).select_related(
            'classe', 'recorded_by'
        )
        classe_id = request.query_params.get('classe')
        if classe_id:
            qs = qs.filter(classe_id=classe_id)

        date_from = request.query_params.get('date_from')
        if date_from:
            qs = qs.filter(date__gte=date_from)

        date_to = request.query_params.get('date_to')
        if date_to:
            qs = qs.filter(date__lte=date_to)

        return Response(AttendanceSessionSerializer(qs[:50], many=True).data)


class BulkAttendanceView(APIView):
    """
    Saisie groupée des présences pour toute une classe.
    Utilisé aussi bien en ligne que pour la resynchronisation hors-ligne.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    @db_transaction.atomic
    def post(self, request):
        serializer = BulkAttendanceSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        data      = serializer.validated_data
        classe_id = data['classe_id']
        date      = data['date']

        # Vérifier que la classe appartient à l'école
        try:
            classe = Classe.objects.for_school(request.school).get(pk=classe_id)
        except Classe.DoesNotExist:
            return Response({"error": "Classe introuvable."}, status=404)

        # Créer ou récupérer la session
        session, created = AttendanceSession.objects.for_school(request.school).get_or_create(
            classe=classe,
            date=date,
            defaults={
                'school':      request.school,
                'recorded_by': request.user,
            }
        )

        saved     = []
        skipped   = []
        not_found = []

        for item in data['attendances']:
            student_id   = item['student_id']
            status       = item['status']
            notes        = item.get('notes', '')
            offline_uuid = item.get('offline_uuid')

            # Déduplication hors-ligne
            if offline_uuid:
                existing = Attendance.objects.for_school(request.school).filter(
                    offline_uuid=offline_uuid
                ).first()
                if existing:
                    skipped.append(student_id)
                    continue

            try:
                student = Student.objects.for_school(request.school).get(pk=student_id)
            except Student.DoesNotExist:
                logger.warning(
                    f"[Attendance] Élève {student_id} introuvable — pointage ignoré | "
                    f"{classe.nom} | {request.school.name}"
                )
                not_found.append({"student_id": student_id, "error": "Élève introuvable."})
                continue

            attendance, _ = Attendance.objects.update_or_create(
                school=request.school,
                student=student,
                classe=classe,
                date=date,
                defaults={
                    'status':       status,
                    'notes':        notes,
                    'recorded_by':  request.user,
                    'offline_uuid': offline_uuid,
                    'is_synced':    True,
                }
            )
            saved.append(attendance.id)

        # Marquer la session comme complète si tous les élèves sont pointés
        total_students = classe.students.filter(is_active=True).count()
        if len(saved) >= total_students:
            session.is_complete = True
            session.save()

        logger.info(
            f"[Attendance] {len(saved)} présences enregistrées | "
            f"{classe.nom} | {date} | {request.school.name}"
        )

        return Response({
            "message":  f"{len(saved)} présence(s) enregistrée(s).",
            "saved":    len(saved),
            "skipped":  len(skipped),
            "errors":   not_found,
            "session":  AttendanceSessionSerializer(session).data,
        }, status=201)


class AttendanceDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrAbove]

    def get(self, request):
        """Présences d'une classe pour une date donnée."""
        classe_id = request.query_params.get('classe')
        date      = request.query_params.get('date')

        if not classe_id or not date:
            return Response({"error": "Les paramètres 'classe' et 'date' sont requis."}, status=400)

        qs = Attendance.objects.for_school(request.school).filter(
            classe_id=classe_id, date=date
        ).select_related('student')

        # Récupérer aussi les élèves non pointés
        try:
            classe = Classe.objects.for_school(request.school).get(pk=classe_id)
        except Classe.DoesNotExist:
            return Response({"error": "Classe introuvable."}, status=404)

        pointed_ids = set(qs.values_list('student_id', flat=True))
        all_students = Student.objects.for_school(request.school).filter(
            classe=classe, is_active=True
        )

        from students.serializers import StudentListSerializer
        return Response({
            'classe':       classe.nom,
            'date':         date,
            'total':        all_students.count(),
            'pointed':      len(pointed_ids),
            'is_complete':  len(pointed_ids) >= all_students.count(),
            'attendances':  AttendanceSerializer(qs, many=True).data,
            'not_pointed':  StudentListSerializer(
                all_students.exclude(id__in=pointed_ids), many=True
            ).data,
        })
