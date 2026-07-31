"""
EduCore – Serializers Students complets
"""
from rest_framework import serializers

from accounts.models import CustomUser
from core.serializers import TenantScopedFieldsMixin
from .catalog_service import validate_student_classe
from .models import Niveau, Serie, Classe, Matiere, Student, PeriodeEvaluation, Note, Bulletin


class NiveauSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Niveau
        fields = ['id', 'nom', 'ordre', 'created_at']
        read_only_fields = ['id', 'created_at']


class SerieSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    niveau_nom = serializers.CharField(source='niveau.nom', read_only=True)
    tenant_scoped_fields = {
        'niveau': lambda school: Niveau.objects.for_school(school),
    }

    class Meta:
        model  = Serie
        fields = ['id', 'nom', 'description', 'niveau', 'niveau_nom', 'created_at']
        read_only_fields = ['id', 'created_at']


class ClasseSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    niveau_nom      = serializers.CharField(source='niveau.nom', read_only=True)
    serie_nom       = serializers.CharField(source='serie.nom', read_only=True)
    effectif_actuel = serializers.IntegerField(read_only=True)
    titulaire_nom   = serializers.SerializerMethodField()
    system          = serializers.SerializerMethodField()
    track           = serializers.SerializerMethodField()
    cycle           = serializers.SerializerMethodField()
    level_code      = serializers.SerializerMethodField()
    variant_code    = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'niveau': lambda school: Niveau.objects.for_school(school),
        'serie': lambda school: Serie.objects.for_school(school),
        'titulaire': lambda school: CustomUser.objects.filter(
            memberships__school=school, memberships__is_active=True,
        ).distinct(),
    }

    class Meta:
        model  = Classe
        fields = [
            'id', 'nom', 'niveau', 'niveau_nom', 'serie', 'serie_nom',
            'section', 'group_code', 'annee_scolaire',
            'catalog_level', 'catalog_variant', 'system', 'track', 'cycle',
            'level_code', 'variant_code',
            'titulaire', 'titulaire_nom',
            'effectif_max', 'effectif_actuel', 'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'catalog_level', 'catalog_variant']

    def get_titulaire_nom(self, obj):
        if obj.titulaire:
            return obj.titulaire.get_full_name() or obj.titulaire.username
        return None

    def get_system(self, obj):
        return obj.catalog_level.system if obj.catalog_level_id else ''

    def get_track(self, obj):
        return obj.catalog_level.track if obj.catalog_level_id else ''

    def get_cycle(self, obj):
        return obj.catalog_level.cycle if obj.catalog_level_id else ''

    def get_level_code(self, obj):
        return obj.catalog_level.code if obj.catalog_level_id else ''

    def get_variant_code(self, obj):
        return obj.catalog_variant.code if obj.catalog_variant_id else ''


class MatiereSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    classe_nom     = serializers.CharField(source='classe.nom', read_only=True)
    enseignant_nom = serializers.SerializerMethodField()
    enseignants = serializers.PrimaryKeyRelatedField(
        many=True, queryset=CustomUser.objects.all(), required=False,
    )
    enseignants_detail = serializers.SerializerMethodField()
    catalog_subject_code = serializers.SerializerMethodField()
    label_en = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'classe': lambda school: Classe.objects.for_school(school),
        'enseignant': lambda school: CustomUser.objects.filter(
            memberships__school=school, memberships__is_active=True,
        ).distinct(),
    }

    class Meta:
        model  = Matiere
        fields = [
            'id', 'nom', 'code', 'coefficient', 'label_en',
            'classe', 'classe_nom', 'catalog_subject', 'catalog_subject_code',
            'enseignant', 'enseignant_nom',
            'enseignants', 'enseignants_detail',
            'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_enseignant_nom(self, obj):
        if obj.enseignant:
            return obj.enseignant.get_full_name() or obj.enseignant.username
        first = obj.enseignants.order_by('id').first()
        if first:
            return first.get_full_name() or first.username
        return None

    def get_enseignants_detail(self, obj):
        return [
            {
                'id': u.id,
                'nom': u.get_full_name() or u.username,
                'username': u.username,
            }
            for u in obj.enseignants.all().order_by('last_name', 'first_name', 'id')
        ]

    def get_catalog_subject_code(self, obj):
        return obj.catalog_subject.code if obj.catalog_subject_id else ''

    def get_label_en(self, obj):
        if obj.catalog_subject_id and obj.catalog_subject.label_en:
            return obj.catalog_subject.label_en
        return ''

    def validate_enseignant(self, value):
        if value is None:
            return value
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if school and not value.memberships.filter(school=school, is_active=True).exists():
            raise serializers.ValidationError("Enseignant introuvable dans cette école.")
        return value

    def validate_enseignants(self, value):
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not school:
            return value
        for user in value:
            if not user.memberships.filter(school=school, is_active=True).exists():
                raise serializers.ValidationError(
                    f"Enseignant hors école : {user.username}."
                )
        return value

    def create(self, validated_data):
        teachers = validated_data.pop('enseignants', None)
        single = validated_data.pop('enseignant', None)
        instance = super().create(validated_data)
        if teachers is not None:
            instance.set_enseignants(teachers)
        elif single is not None:
            instance.set_enseignants([single])
        return instance

    def update(self, instance, validated_data):
        teachers = validated_data.pop('enseignants', None)
        has_single = 'enseignant' in validated_data
        single = validated_data.pop('enseignant', None)
        instance = super().update(instance, validated_data)
        if teachers is not None:
            instance.set_enseignants(teachers)
        elif has_single:
            if single is None:
                instance.set_enseignants([])
            else:
                # Ajoute sans écraser les co-enseignants déjà présents
                instance.add_enseignant(single)
        return instance


class StudentListSerializer(serializers.ModelSerializer):
    classe_nom  = serializers.CharField(source='classe.nom', read_only=True)
    nom_complet = serializers.CharField(read_only=True)

    class Meta:
        model  = Student
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet',
            'sexe', 'classe', 'classe_nom', 'education_system', 'track',
            'is_redoublant', 'status', 'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class StudentDetailSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    classe_nom    = serializers.CharField(source='classe.nom', read_only=True)
    niveau_nom    = serializers.CharField(source='classe.niveau.nom', read_only=True)
    nom_complet   = serializers.CharField(read_only=True)
    solde         = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    tenant_scoped_fields = {
        'classe': lambda school: Classe.objects.for_school(school),
    }

    class Meta:
        model  = Student
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet',
            'sexe', 'date_naissance', 'lieu_naissance', 'nationalite',
            'photo', 'education_system', 'track', 'is_redoublant',
            'classe', 'classe_nom', 'niveau_nom',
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

        system = data.get('education_system', getattr(self.instance, 'education_system', '') if self.instance else '')
        track = data.get('track', getattr(self.instance, 'track', '') if self.instance else '')
        classe = data.get('classe', getattr(self.instance, 'classe', None) if self.instance else None)
        if 'classe' in data or 'education_system' in data or 'track' in data:
            try:
                validate_student_classe(school, system, track, classe, instance=self.instance)
            except ValueError as exc:
                raise serializers.ValidationError(str(exc)) from exc

        if self.instance and self.instance.pk:
            if 'education_system' in data and self.instance.education_system:
                if data['education_system'] != self.instance.education_system:
                    raise serializers.ValidationError({
                        'education_system': "Le système éducatif ne peut pas être modifié.",
                    })
            if 'track' in data and self.instance.track:
                if data['track'] != self.instance.track:
                    raise serializers.ValidationError({
                        'track': "La voie ne peut pas être modifiée.",
                    })
        return data


class PeriodeEvaluationSerializer(serializers.ModelSerializer):
    class Meta:
        model  = PeriodeEvaluation
        fields = [
            'id', 'nom', 'type_periode', 'numero', 'annee_scolaire',
            'date_debut', 'date_fin', 'is_active', 'is_closed', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class NoteSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    matiere_nom  = serializers.CharField(source='matiere.nom', read_only=True)
    coefficient  = serializers.DecimalField(source='matiere.coefficient',
                   max_digits=4, decimal_places=2, read_only=True)
    note_sur_20  = serializers.FloatField(read_only=True)
    note_ponderee = serializers.FloatField(read_only=True)
    tenant_scoped_fields = {
        'student': lambda school: Student.objects.for_school(school),
        'matiere': lambda school: Matiere.objects.for_school(school),
        'periode': lambda school: PeriodeEvaluation.objects.for_school(school),
    }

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

    def validate_matiere_id(self, value):
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not Matiere.objects.for_school(school).filter(pk=value).exists():
            raise serializers.ValidationError("Matière introuvable dans cette école.")
        return value

    def validate_periode_id(self, value):
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not PeriodeEvaluation.objects.for_school(school).filter(pk=value).exists():
            raise serializers.ValidationError("Période introuvable dans cette école.")
        return value

    def validate_notes(self, value):
        for item in value:
            if 'student_id' not in item or 'note' not in item:
                raise serializers.ValidationError(
                    "Chaque entrée doit contenir 'student_id' et 'note'."
                )
        return value

    def validate(self, data):
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        student_ids = [item['student_id'] for item in data.get('notes', [])]
        if school and student_ids:
            found = set(
                Student.objects.for_school(school)
                .filter(pk__in=student_ids)
                .values_list('pk', flat=True)
            )
            missing = [sid for sid in student_ids if sid not in found]
            if missing:
                raise serializers.ValidationError(
                    {"notes": f"Élèves introuvables dans cette école : {missing}"}
                )
        return data


class BulletinSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    student_nom       = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    periode_nom       = serializers.CharField(source='periode.nom', read_only=True)
    classe_nom        = serializers.CharField(source='classe.nom', read_only=True)
    notes_detail      = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'student': lambda school: Student.objects.for_school(school),
        'periode': lambda school: PeriodeEvaluation.objects.for_school(school),
        'classe': lambda school: Classe.objects.for_school(school),
    }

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
    """Serializer pour l'import Excel d'élèves."""
    fichier     = serializers.FileField()
    classe_id   = serializers.IntegerField(required=False, allow_null=True)
    annee_scolaire = serializers.CharField(max_length=9, default='2025-2026')
    maj_existants  = serializers.BooleanField(default=False,
                    help_text="Mettre à jour les élèves existants (par matricule)")

    def validate_fichier(self, value):
        ext = value.name.split('.')[-1].lower()
        if ext not in ['xlsx', 'xls']:
            raise serializers.ValidationError("Format non supporté. Utilisez Excel (.xlsx ou .xls).")
        if value.size > 5 * 1024 * 1024:  # 5 Mo max
            raise serializers.ValidationError("Fichier trop volumineux (max 5 Mo).")
        return value

    def validate_classe_id(self, value):
        if value is None:
            return value
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not Classe.objects.for_school(school).filter(pk=value).exists():
            raise serializers.ValidationError("Classe introuvable dans cette école.")
        return value
