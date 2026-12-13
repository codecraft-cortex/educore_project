"""
EduCore – Vues Attendance
"""
import logging
from io import BytesIO

from django.db import transaction as db_transaction
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from core.permissions import IsAttendanceStaff
from students.models import Classe, Matiere, Student
from .models import Attendance, AttendanceSession
from .serializers import (
    AttendanceSerializer,
    AttendanceSessionSerializer,
    BulkAttendanceSerializer,
)

logger = logging.getLogger('educore')


class AttendanceSessionListView(APIView):
    permission_classes = [IsAuthenticated, IsAttendanceStaff]

    def get(self, request):
        qs = AttendanceSession.objects.for_school(request.school).select_related(
            'classe', 'matiere', 'recorded_by'
        )
        classe_id = request.query_params.get('classe')
        if classe_id:
            qs = qs.filter(classe_id=classe_id)

        matiere_id = request.query_params.get('matiere')
        if matiere_id:
            qs = qs.filter(matiere_id=matiere_id)

        date_from = request.query_params.get('date_from')
        if date_from:
            qs = qs.filter(date__gte=date_from)

        date_to = request.query_params.get('date_to')
        if date_to:
            qs = qs.filter(date__lte=date_to)

        return Response(
            AttendanceSessionSerializer(qs[:50], many=True, context={'request': request}).data
        )


class BulkAttendanceView(APIView):
    """
    Saisie groupée des présences pour toute une classe (et optionnellement une matière + durée en heures).
    Utilisé aussi bien en ligne que pour la resynchronisation hors-ligne.
    """
    permission_classes = [IsAuthenticated, IsAttendanceStaff]

    @db_transaction.atomic
    def post(self, request):
        serializer = BulkAttendanceSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        data       = serializer.validated_data
        classe_id  = data['classe_id']
        matiere_id = data.get('matiere_id')
        date       = data['date']
        heures     = data.get('heures') or 1

        # Vérifier que la classe appartient à l'école
        try:
            classe = Classe.objects.for_school(request.school).get(pk=classe_id)
        except Classe.DoesNotExist:
            return Response({"error": "Classe introuvable."}, status=404)

        matiere = None
        if matiere_id is not None:
            try:
                matiere = Matiere.objects.for_school(request.school).get(pk=matiere_id)
            except Matiere.DoesNotExist:
                return Response({"error": "Matière introuvable."}, status=404)

        # Créer ou récupérer la session (par classe + date + matière)
        session, created = AttendanceSession.objects.for_school(request.school).get_or_create(
            classe=classe,
            matiere=matiere,
            date=date,
            defaults={
                'school':      request.school,
                'heures':      heures,
                'recorded_by': request.user,
            }
        )
        if not created and session.heures != heures:
            session.heures = heures
            session.recorded_by = request.user
            session.save(update_fields=['heures', 'recorded_by', 'updated_at'])

        saved   = []
        skipped = []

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
                continue

            attendance, _ = Attendance.objects.update_or_create(
                school=request.school,
                student=student,
                classe=classe,
                matiere=matiere,
                date=date,
                defaults={
                    'status':       status,
                    'heures':       heures,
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
            session.save(update_fields=['is_complete', 'updated_at'])

        logger.info(
            f"[Attendance] {len(saved)} présences enregistrées | "
            f"{classe.nom} | {matiere.nom if matiere else 'Général'} ({heures}h) | {date} | {request.school.name}"
        )

        return Response({
            "message":  f"{len(saved)} présence(s) enregistrée(s).",
            "saved":    len(saved),
            "skipped":  len(skipped),
            "session":  AttendanceSessionSerializer(session, context={'request': request}).data,
        }, status=201)


class AttendanceDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAttendanceStaff]

    def get(self, request):
        """Présences d'une classe pour une date (et optionnellement une matière) donnée."""
        classe_id  = request.query_params.get('classe')
        matiere_id = request.query_params.get('matiere')
        date       = request.query_params.get('date')

        if not classe_id or not date:
            return Response({"error": "Les paramètres 'classe' et 'date' sont requis."}, status=400)

        qs = Attendance.objects.for_school(request.school).filter(
            classe_id=classe_id, date=date
        ).select_related('student', 'matiere')

        session_qs = AttendanceSession.objects.for_school(request.school).filter(
            classe_id=classe_id, date=date
        )

        if matiere_id:
            qs = qs.filter(matiere_id=matiere_id)
            session_qs = session_qs.filter(matiere_id=matiere_id)
        else:
            qs = qs.filter(matiere__isnull=True)
            session_qs = session_qs.filter(matiere__isnull=True)

        session = session_qs.first()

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
            'matiere_id':   int(matiere_id) if matiere_id else None,
            'date':         date,
            'heures':       session.heures if session else 1,
            'total':        all_students.count(),
            'pointed':      len(pointed_ids),
            'is_complete':  len(pointed_ids) >= all_students.count(),
            'attendances':  AttendanceSerializer(
                qs, many=True, context={'request': request}
            ).data,
            'not_pointed':  StudentListSerializer(
                all_students.exclude(id__in=pointed_ids), many=True
            ).data,
        })


class AttendanceExportView(APIView):
    """Export Excel des présences (filtre classe + matière + plage de dates)."""
    permission_classes = [IsAuthenticated, IsAttendanceStaff]

    def get(self, request):
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        classe_id  = request.query_params.get('classe')
        matiere_id = request.query_params.get('matiere')
        date_from  = request.query_params.get('date_from') or request.query_params.get('date')
        date_to    = request.query_params.get('date_to') or date_from

        if not date_from:
            return Response({"error": "date_from (ou date) requis."}, status=400)

        qs = (
            Attendance.objects.for_school(request.school)
            .select_related('student', 'classe', 'matiere', 'recorded_by')
            .order_by('date', 'classe__nom', 'matiere__nom', 'student__nom')
        )
        if classe_id:
            qs = qs.filter(classe_id=classe_id)
        if matiere_id:
            qs = qs.filter(matiere_id=matiere_id)
        qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Présences'
        headers = ['Date', 'Classe', 'Matière', 'Heures', 'Matricule', 'Nom', 'Prénom', 'Statut', 'Notes', 'Saisi par']
        header_fill = PatternFill('solid', fgColor='1F4E79')
        header_font = Font(color='FFFFFF', bold=True)
        for col, h in enumerate(headers, 1):
            cell = ws.cell(1, col, h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')

        from core.security import sanitize_excel_value

        status_labels = dict(Attendance.STATUS_CHOICES)
        rows = list(qs[:5000])
        if not rows:
            ws.cell(2, 1, 'Aucune présence enregistrée pour cette plage / classe.')
        for row_i, att in enumerate(rows, 2):
            row_vals = [
                att.date.isoformat() if att.date else '',
                att.classe.nom if att.classe_id else '',
                att.matiere.nom if att.matiere_id else 'Appel général',
                f"{att.heures} h",
                att.student.matricule if att.student_id else '',
                att.student.nom if att.student_id else '',
                att.student.prenom if att.student_id else '',
                status_labels.get(att.status, att.status),
                att.notes or '',
                att.recorded_by.get_full_name() if att.recorded_by_id else '',
            ]
            for col_i, value in enumerate(row_vals, 1):
                ws.cell(row_i, col_i, sanitize_excel_value(value))

        for col in ws.columns:
            max_len = 0
            col_letter = col[0].column_letter
            for cell in col:
                max_len = max(max_len, len(str(cell.value or '')))
            ws.column_dimensions[col_letter].width = min(max_len + 2, 40)

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        filename = f"presences_{date_from}_{date_to or date_from}.xlsx"
        response = HttpResponse(
            buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class ImportAttendanceView(APIView):
    """Import Excel présences (mode flat) — admin, teacher, surveillant."""
    permission_classes = [IsAuthenticated, IsAttendanceStaff]

    def post(self, request):
        from core.serializers import ImportExcelFileSerializer
        from .excel_import import import_attendance_from_file

        s = ImportExcelFileSerializer(data=request.data, context={'request': request})
        if not s.is_valid():
            return Response(s.errors, status=400)
        result = import_attendance_from_file(
            fichier=s.validated_data['fichier'],
            school=request.school,
            user=request.user,
        )
        code = 201 if result.get('success') else 400
        return Response(result, status=code)

    def get(self, request):
        from .excel_import import generate_attendance_template

        excel_bytes = generate_attendance_template()
        response = HttpResponse(
            excel_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="template_import_presences.xlsx"'
        return response
