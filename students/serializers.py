"""
Gescole – Serializers Students complets
"""
from rest_framework import serializers
from .models import Niveau, Serie, Classe, Matiere, Student, PeriodeEvaluation, Note, Bulletin


class NiveauSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Niveau
        fields = ['id', 'nom', 'ordre', 'created_at']
        read_only_fields = ['id', 'created_at']


class SerieSerializer(serializers.ModelSerializer):
    niveau_nom = serializers.CharField(source='niveau.nom', read_only=True)
    class Meta:
        model  = Serie
        fields = ['id', 'nom', 'description', 'niveau', 'niveau_nom', 'created_at']
        read_only_fields = ['id', 'created_at']


class ClasseSerializer(serializers.ModelSerializer):
    niveau_nom      = serializers.CharField(source='niveau.nom', read_only=True)
    serie_nom       = serializers.CharField(source='serie.nom', read_only=True)
    effectif_actuel = serializers.IntegerField(read_only=True)
    titulaire_nom   = serializers.SerializerMethodField()

    class Meta:
        model  = Classe
        fields = [
            'id', 'nom', 'niveau', 'niveau_nom', 'serie', 'serie_nom',
            'section', 'titulaire', 'titulaire_nom',
            'effectif_max', 'effectif_actuel', 'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_titulaire_nom(self, obj):
        if obj.titulaire:
            return obj.titulaire.get_full_name() or obj.titulaire.username
        return None


class MatiereSerializer(serializers.ModelSerializer):
    classe_nom     = serializers.CharField(source='classe.nom', read_only=True)
    enseignant_nom = serializers.SerializerMethodField()

    class Meta:
        model  = Matiere
        fields = [
            'id', 'nom', 'code', 'coefficient',
            'classe', 'classe_nom', 'enseignant', 'enseignant_nom',
            'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_enseignant_nom(self, obj):
        if obj.enseignant:
            return obj.enseignant.get_full_name() or obj.enseignant.username
        return None


class StudentListSerializer(serializers.ModelSerializer):
    classe_nom  = serializers.CharField(source='classe.nom', read_only=True)
    nom_complet = serializers.CharField(read_only=True)

    class Meta:
        model  = Student
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet',
            'sexe', 'classe', 'classe_nom', 'status', 'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class StudentDetailSerializer(serializers.ModelSerializer):
    classe_nom    = serializers.CharField(source='classe.nom', read_only=True)
    niveau_nom    = serializers.CharField(source='classe.niveau.nom', read_only=True)
    nom_complet   = serializers.CharField(read_only=True)
    solde         = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model  = Student
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet',
            'sexe', 'date_naissance', 'lieu_naissance', 'nationalite',
            'photo', 'classe', 'classe_nom', 'niveau_nom',
            'annee_scolaire', 'date_inscription', 'status', 'is_active',
            'champs_custom', 'solde',
            'nom_parent', 'phone_parent', 'email_parent', 'profession_parent',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'date_inscription', 'solde', 'created_at', 'updated_at']

    def validate_matricule(self, value):
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        qs = Student.objects.filter(school=school, matricule=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"Le matricule '{value}' existe déjà.")
        return value

    def validate(self, data):
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        if school and not self.instance:
            sub = getattr(school, 'subscription', None)
            if sub and sub.max_students is not None:
                current = Student.objects.for_school(school).filter(is_active=True).count()
                if current >= sub.max_students:
                    raise serializers.ValidationError("Limite d'élèves atteinte pour votre plan.")
        return data


class PeriodeEvaluationSerializer(serializers.ModelSerializer):
    class Meta:
        model  = PeriodeEvaluation
        fields = [
            'id', 'nom', 'type_periode', 'numero', 'annee_scolaire',
            'date_debut', 'date_fin', 'is_active', 'is_closed', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class NoteSerializer(serializers.ModelSerializer):
    matiere_nom  = serializers.CharField(source='matiere.nom', read_only=True)
    coefficient  = serializers.DecimalField(source='matiere.coefficient',
                   max_digits=4, decimal_places=2, read_only=True)
    note_sur_20  = serializers.FloatField(read_only=True)
    note_ponderee = serializers.FloatField(read_only=True)

    class Meta:
        model  = Note
        fields = [
            'id', 'student', 'matiere', 'matiere_nom', 'coefficient',
            'periode', 'note', 'note_max', 'note_sur_20', 'note_ponderee',
            'appreciation', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate_note(self, value):
        if value < 0:
            raise serializers.ValidationError("La note ne peut pas être négative.")
        return value

    def validate(self, data):
        note    = float(data.get('note', 0))
        note_max = float(data.get('note_max', 20))
        if note > note_max:
            raise serializers.ValidationError(
                f"La note ({note}) ne peut pas dépasser la note max ({note_max})."
            )
        # Vérifier que la période n'est pas clôturée
        periode = data.get('periode')
        if periode and periode.is_closed:
            raise serializers.ValidationError("Cette période d'évaluation est clôturée.")
        return data


class BulkNoteSerializer(serializers.Serializer):
    """Saisie de notes en masse pour une matière et une période."""
    matiere_id = serializers.IntegerField()
    periode_id = serializers.IntegerField()
    notes      = serializers.ListField(child=serializers.DictField(), min_length=1)

    def validate_notes(self, value):
        for item in value:
            if 'student_id' not in item or 'note' not in item:
                raise serializers.ValidationError(
                    "Chaque entrée doit contenir 'student_id' et 'note'."
                )
        return value


class BulletinSerializer(serializers.ModelSerializer):
    student_nom       = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    periode_nom       = serializers.CharField(source='periode.nom', read_only=True)
    classe_nom        = serializers.CharField(source='classe.nom', read_only=True)
    notes_detail      = serializers.SerializerMethodField()

    class Meta:
        model  = Bulletin
        fields = [
            'id', 'uuid', 'student', 'student_nom', 'student_matricule',
            'periode', 'periode_nom', 'classe', 'classe_nom',
            'moyenne_generale', 'rang', 'effectif_classe', 'mention',
            'appreciation_generale',
            'absences_justifiees', 'absences_injustifiees', 'retards',
            'signe_par', 'signature_date', 'signature_hash',
            'pdf_path', 'generated_at', 'notes_detail', 'created_at',
        ]
        read_only_fields = ['id', 'uuid', 'created_at', 'generated_at']

    def get_notes_detail(self, obj):
        notes = Note.objects.for_school(obj.school).filter(
            student=obj.student, periode=obj.periode
        ).select_related('matiere')
        return NoteSerializer(notes, many=True).data


class ImportCSVSerializer(serializers.Serializer):
    """Serializer pour l'import CSV/Excel d'élèves."""
    fichier     = serializers.FileField()
    classe_id   = serializers.IntegerField(required=False, allow_null=True)
    annee_scolaire = serializers.CharField(max_length=9, default='2025-2026')
    maj_existants  = serializers.BooleanField(default=False,
                    help_text="Mettre à jour les élèves existants (par matricule)")

    def validate_fichier(self, value):
        ext = value.name.split('.')[-1].lower()
        if ext not in ['csv', 'xlsx', 'xls']:
            raise serializers.ValidationError("Format non supporté. Utilisez CSV, XLSX ou XLS.")
        if value.size > 5 * 1024 * 1024:  # 5 Mo max
            raise serializers.ValidationError("Fichier trop volumineux (max 5 Mo).")
        return value
