"""
Gescole – Serializers Attendance
"""
from rest_framework import serializers
from .models import Attendance, AttendanceSession


class AttendanceSerializer(serializers.ModelSerializer):
    student_nom       = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    status_display    = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model  = Attendance
        fields = [
            'id', 'student', 'student_nom', 'student_matricule',
            'classe', 'date', 'status', 'status_display',
            'notes', 'offline_uuid', 'is_synced', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class AttendanceSessionSerializer(serializers.ModelSerializer):
    classe_nom     = serializers.CharField(source='classe.nom', read_only=True)
    recorded_by_nom = serializers.SerializerMethodField()
    taux_presence  = serializers.FloatField(read_only=True)
    attendances    = AttendanceSerializer(many=True, read_only=True, source='classe.attendances')

    class Meta:
        model  = AttendanceSession
        fields = [
            'id', 'classe', 'classe_nom', 'date',
            'recorded_by', 'recorded_by_nom',
            'is_complete', 'taux_presence',
            'notes', 'attendances', 'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'taux_presence']

    def get_recorded_by_nom(self, obj):
        return obj.recorded_by.get_full_name() or obj.recorded_by.username


class BulkAttendanceSerializer(serializers.Serializer):
    """Saisie en masse des présences pour une classe et une date."""
    classe_id  = serializers.IntegerField()
    date       = serializers.DateField()
    attendances = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )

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
