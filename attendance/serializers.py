"""
EduCore – Serializers Attendance
"""
from rest_framework import serializers

from core.serializers import TenantScopedFieldsMixin
from students.models import Classe, Matiere, Student
from .models import Attendance, AttendanceSession


class AttendanceSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    student_nom       = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    matiere_nom       = serializers.CharField(source='matiere.nom', read_only=True)
    status_display    = serializers.CharField(source='get_status_display', read_only=True)
    tenant_scoped_fields = {
        'student': lambda school: Student.objects.for_school(school),
        'classe': lambda school: Classe.objects.for_school(school),
        'matiere': lambda school: Matiere.objects.for_school(school),
    }

    class Meta:
        model  = Attendance
        fields = [
            'id', 'student', 'student_nom', 'student_matricule',
            'classe', 'matiere', 'matiere_nom', 'date', 'heures',
            'status', 'status_display',
            'notes', 'offline_uuid', 'is_synced', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class AttendanceSessionSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    classe_nom      = serializers.CharField(source='classe.nom', read_only=True)
    matiere_nom     = serializers.CharField(source='matiere.nom', read_only=True)
    recorded_by_nom = serializers.SerializerMethodField()
    taux_presence   = serializers.FloatField(read_only=True)
    present_count   = serializers.SerializerMethodField()
    total_count     = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'classe': lambda school: Classe.objects.for_school(school),
        'matiere': lambda school: Matiere.objects.for_school(school),
    }

    class Meta:
        model  = AttendanceSession
        fields = [
            'id', 'classe', 'classe_nom', 'matiere', 'matiere_nom',
            'date', 'heures',
            'recorded_by', 'recorded_by_nom',
            'is_complete', 'taux_presence', 'present_count', 'total_count',
            'notes', 'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'taux_presence', 'present_count', 'total_count']

    def get_recorded_by_nom(self, obj):
        return obj.recorded_by.get_full_name() or obj.recorded_by.username

    def get_present_count(self, obj):
        qs = Attendance.objects.for_school(obj.school).filter(
            classe=obj.classe, date=obj.date, status='present',
        )
        if obj.matiere_id:
            qs = qs.filter(matiere_id=obj.matiere_id)
        else:
            qs = qs.filter(matiere__isnull=True)
        return qs.count()

    def get_total_count(self, obj):
        return obj.classe.students.filter(is_active=True).count()


class BulkAttendanceSerializer(serializers.Serializer):
    """Saisie en masse des présences pour une classe, une date et (optionnellement) une matière."""
    classe_id   = serializers.IntegerField()
    matiere_id  = serializers.IntegerField(required=False, allow_null=True)
    date        = serializers.DateField()
    heures      = serializers.IntegerField(required=False, default=1, min_value=1, max_value=12)
    attendances = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )

    def validate_classe_id(self, value):
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not Classe.objects.for_school(school).filter(pk=value).exists():
            raise serializers.ValidationError("Classe introuvable dans cette école.")
        return value

    def validate_matiere_id(self, value):
        if value is None:
            return None
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not Matiere.objects.for_school(school).filter(pk=value).exists():
            raise serializers.ValidationError("Matière introuvable dans cette école.")
        return value

    def validate_attendances(self, value):
        valid_statuses = ['present', 'absent', 'late', 'excused']
        for item in value:
            if 'student_id' not in item:
                raise serializers.ValidationError("Chaque entrée doit contenir 'student_id'.")
            if 'status' not in item:
                raise serializers.ValidationError("Chaque entrée doit contenir 'status'.")
            if item['status'] not in valid_statuses:
                raise serializers.ValidationError(
                    f"Statut invalide : {item['status']}. Valeurs acceptées : {valid_statuses}"
                )
        return value

    def validate(self, data):
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        student_ids = [item['student_id'] for item in data.get('attendances', [])]
        if school and student_ids:
            found = set(
                Student.objects.for_school(school)
                .filter(pk__in=student_ids)
                .values_list('pk', flat=True)
            )
            missing = [sid for sid in student_ids if sid not in found]
            if missing:
                raise serializers.ValidationError(
                    {"attendances": f"Élèves introuvables dans cette école : {missing}"}
                )
        return data
