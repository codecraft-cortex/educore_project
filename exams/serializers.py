"""
Gescole – Serializers Examens & Emploi du temps
"""
from rest_framework import serializers
from .models import Salle, ExamSession, Epreuve, EmploiDuTemps


class SalleSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Salle
        fields = ['id', 'nom', 'capacite', 'type_salle', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class ExamSessionSerializer(serializers.ModelSerializer):
    type_display   = serializers.CharField(source='get_type_examen_display', read_only=True)
    nb_epreuves    = serializers.SerializerMethodField()

    class Meta:
        model  = ExamSession
        fields = [
            'id', 'nom', 'type_examen', 'type_display',
            'annee_scolaire', 'date_debut', 'date_fin',
            'description', 'is_active', 'is_closed',
            'nb_epreuves', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_nb_epreuves(self, obj):
        return obj.epreuves.count()

    def validate(self, data):
        if data.get('date_fin') and data.get('date_debut'):
            if data['date_fin'] < data['date_debut']:
                raise serializers.ValidationError("La date de fin doit être après la date de début.")
        return data


class EpreuveSerializer(serializers.ModelSerializer):
    matiere_nom    = serializers.CharField(source='matiere.nom', read_only=True)
    classe_nom     = serializers.CharField(source='classe.nom', read_only=True)
    salle_nom      = serializers.CharField(source='salle.nom', read_only=True)
    surveillant_nom = serializers.SerializerMethodField()
    conflicts      = serializers.SerializerMethodField()

    class Meta:
        model  = Epreuve
        fields = [
            'id', 'session', 'matiere', 'matiere_nom',
            'classe', 'classe_nom', 'salle', 'salle_nom',
            'surveillant', 'surveillant_nom',
            'date', 'heure_debut', 'heure_fin', 'duree_minutes',
            'coefficient', 'notes_saisies', 'conflicts', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_surveillant_nom(self, obj):
        if obj.surveillant:
            return obj.surveillant.get_full_name() or obj.surveillant.username
        return None

    def get_conflicts(self, obj):
        return obj.check_conflicts()

    def validate(self, data):
        if data.get('heure_fin') and data.get('heure_debut'):
            if data['heure_fin'] <= data['heure_debut']:
                raise serializers.ValidationError("L'heure de fin doit être après l'heure de début.")
        session = data.get('session')
        date    = data.get('date')
        if session and date:
            if date < session.date_debut or date > session.date_fin:
                raise serializers.ValidationError(
                    f"La date doit être dans la session ({session.date_debut} → {session.date_fin})."
                )
        return data


class EmploiDuTempsSerializer(serializers.ModelSerializer):
    classe_nom     = serializers.CharField(source='classe.nom', read_only=True)
    matiere_nom    = serializers.CharField(source='matiere.nom', read_only=True)
    salle_nom      = serializers.CharField(source='salle.nom', read_only=True)
    enseignant_nom = serializers.SerializerMethodField()
    jour_display   = serializers.CharField(source='get_jour_display', read_only=True)
    conflicts      = serializers.SerializerMethodField()

    class Meta:
        model  = EmploiDuTemps
        fields = [
            'id', 'classe', 'classe_nom', 'matiere', 'matiere_nom',
            'enseignant', 'enseignant_nom', 'salle', 'salle_nom',
            'jour', 'jour_display', 'heure_debut', 'heure_fin',
            'annee_scolaire', 'is_active', 'conflicts', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_enseignant_nom(self, obj):
        if obj.enseignant:
            return obj.enseignant.get_full_name() or obj.enseignant.username
        return None

    def get_conflicts(self, obj):
        if obj.pk:
            return obj.check_conflicts()
        return []

    def validate(self, data):
        if data.get('heure_fin') and data.get('heure_debut'):
            if data['heure_fin'] <= data['heure_debut']:
                raise serializers.ValidationError("L'heure de fin doit être après l'heure de début.")
        return data
