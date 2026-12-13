"""
EduCore – Serializers Students complets
"""
from decimal import Decimal

from rest_framework import serializers

from accounts.models import CustomUser
from core.serializers import TenantScopedFieldsMixin
from .catalog_service import validate_student_classe
from .models import Niveau, Serie, Classe, Matiere, Student, PeriodeEvaluation, Note, Bulletin, HonorRollAward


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
        'enseignants': lambda school: CustomUser.objects.filter(
            memberships__school=school, memberships__is_active=True,
        ).distinct(),
    }

    class Meta:
        model  = Matiere
        fields = [
            'id', 'nom', 'code', 'coefficient', 'taux_horaire', 'label_en',
            'classe', 'classe_nom', 'catalog_subject', 'catalog_subject_code',
            'enseignant', 'enseignant_nom',
            'enseignants', 'enseignants_detail',
            'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate_coefficient(self, value):
        if value is None:
            return value
        v = float(value)
        if v < 1 or v > 10:
            raise serializers.ValidationError("Le coefficient doit être entre 1 et 10.")
        return value

    def validate_taux_horaire(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Le taux horaire ne peut pas être négatif.")
        return value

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
    payment_status = serializers.SerializerMethodField()
    pending_orientation = serializers.SerializerMethodField()

    class Meta:
        model  = Student
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet',
            'sexe', 'classe', 'classe_nom', 'education_system', 'track',
            'is_redoublant', 'status', 'is_active', 'created_at',
            'payment_status', 'pending_orientation',
        ]
        read_only_fields = ['id', 'created_at', 'payment_status', 'pending_orientation']

    def get_pending_orientation(self, obj):
        if obj.classe_id:
            return None
        custom = obj.champs_custom
        if isinstance(custom, dict):
            return custom.get('pending_orientation') or None
        return None

    def get_payment_status(self, obj):
        """
        Statut scolarité pour la liste élèves :
        unpaid | late | up_to_date
        (inscription = premier dû ; créancier si reste exigible)
        """
        snapshots = self.context.get('payment_snapshots') or {}
        snap = snapshots.get(obj.id)
        if snap is not None:
            return snap['status']

        try:
            from finances.services.pension import student_payment_snapshot
            return student_payment_snapshot(obj.school, obj)['status']
        except Exception:
            return 'unpaid'


class StudentDetailSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    classe_nom    = serializers.CharField(source='classe.nom', read_only=True)
    niveau_nom    = serializers.CharField(source='classe.niveau.nom', read_only=True)
    nom_complet   = serializers.CharField(read_only=True)
    solde         = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    photo         = serializers.ImageField(required=False, allow_null=True, write_only=False)
    photo_url     = serializers.SerializerMethodField()
    pending_orientation = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'classe': lambda school: Classe.objects.for_school(school),
    }

    class Meta:
        model  = Student
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet',
            'sexe', 'date_naissance', 'lieu_naissance', 'nationalite',
            'photo', 'photo_url', 'education_system', 'track', 'is_redoublant',
            'classe', 'classe_nom', 'niveau_nom',
            'annee_scolaire', 'date_inscription', 'status', 'is_active',
            'champs_custom', 'pending_orientation', 'solde',
            'nom_parent', 'phone_parent', 'email_parent', 'profession_parent',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'date_inscription', 'solde', 'created_at', 'updated_at', 'photo_url',
            'pending_orientation',
        ]

    def get_pending_orientation(self, obj):
        if obj.classe_id:
            return None
        custom = obj.champs_custom
        if isinstance(custom, dict):
            return custom.get('pending_orientation') or None
        return None

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        if instance.classe_id and isinstance(instance.champs_custom, dict) and 'pending_orientation' in instance.champs_custom:
            custom = dict(instance.champs_custom)
            custom.pop('pending_orientation', None)
            instance.champs_custom = custom
            instance.save(update_fields=['champs_custom', 'updated_at'])
        return instance


    def validate_classe(self, value):
        if not value:
            return value
        instance = self.instance
        changing_class = instance is None or instance.classe_id != value.pk
        if changing_class and value.is_at_capacity(
            exclude_student_id=instance.pk if instance and instance.classe_id == value.pk else None
        ):
            raise serializers.ValidationError(
                f"La limite d'effectif pour la classe {value.nom} a été atteinte ({value.effectif_max})."
            )
        return value

    def _check_reactivating_capacity(self, data):
        """Block reactivation into a full class."""
        instance = self.instance
        if not instance:
            return
        new_active = data.get('is_active', instance.is_active)
        if isinstance(new_active, str):
            new_active = new_active.lower() in ('1', 'true', 'yes')
        becoming_active = (not instance.is_active) and bool(new_active)
        if not becoming_active:
            return
        classe = data.get('classe', instance.classe)
        if classe and classe.is_at_capacity(exclude_student_id=instance.pk):
            raise serializers.ValidationError({
                'classe': (
                    f"La limite d'effectif pour la classe {classe.nom} a été atteinte "
                    f"({classe.effectif_max}). Augmentez l'effectif avant de réactiver."
                ),
            })

    def get_photo_url(self, obj):
        from core.media import student_photo_api_url
        return student_photo_api_url(obj, self.context.get('request'))

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Expose l'URL API privée sous `photo` (compat frontend) + photo_url
        api_url = data.get('photo_url')
        data['photo'] = api_url
        return data

    def validate_photo(self, value):
        if value in (None, ''):
            return value
        from django.core.exceptions import ValidationError as DjangoValidationError
        from core.media import validate_student_photo_upload
        try:
            validate_student_photo_upload(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def validate_matricule(self, value):
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        qs = Student.objects.filter(school=school, matricule=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"Le matricule '{value}' existe déjà.")
        return value

    def validate_champs_custom(self, value):
        import json
        if value in (None, ''):
            return {}
        if isinstance(value, str):
            try:
                value = json.loads(value) if value.strip() else {}
            except json.JSONDecodeError as exc:
                raise serializers.ValidationError('JSON invalide pour champs_custom.') from exc
        if not isinstance(value, dict):
            raise serializers.ValidationError('champs_custom doit être un objet clé/valeur.')
        cleaned = {}
        for k, v in value.items():
            key = str(k).strip()[:80]
            if not key:
                continue
            cleaned[key] = '' if v is None else str(v)[:500]
        return cleaned

    def validate(self, data):
        request = self.context.get('request')
        school  = getattr(request, 'school', None)
        if school and not self.instance:
            sub = getattr(school, 'subscription', None)
            if sub and sub.max_students is not None:
                current = Student.objects.for_school(school).filter(is_active=True).count()
                if current >= sub.max_students:
                    raise serializers.ValidationError("Limite d'élèves atteinte pour votre plan.")

        self._check_reactivating_capacity(data)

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
    is_emise = serializers.SerializerMethodField()
    nom_display = serializers.SerializerMethodField()

    class Meta:
        model  = PeriodeEvaluation
        fields = [
            'id', 'nom', 'nom_display', 'type_periode', 'numero', 'annee_scolaire',
            'date_debut', 'date_fin', 'is_active', 'is_closed', 'is_emise', 'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'is_emise', 'nom_display']
        extra_kwargs = {
            'annee_scolaire': {'required': False, 'allow_blank': True},
        }

    def get_nom_display(self, obj):
        from schools.document_i18n import localize_periode_nom, resolve_display_english
        request = self.context.get('request')
        school = getattr(request, 'school', None) if request else getattr(obj, 'school', None)
        en = resolve_display_english(school, request=request)
        return localize_periode_nom(obj.nom or '', en=en)

    def get_is_emise(self, obj):
        request = self.context.get('request')
        school = getattr(request, 'school', None) if request else None
        if school is None:
            school = getattr(obj, 'school', None)
        if school is None:
            return False
        from students.period_structure import is_periode_emise
        return is_periode_emise(school, obj)

    def validate(self, data):
        year = (data.get('annee_scolaire') or '').strip()
        if not year:
            request = self.context.get('request')
            school = getattr(request, 'school', None) if request else None
            from schools.academic_year import resolve_current_year
            data['annee_scolaire'] = resolve_current_year(school)
        else:
            data['annee_scolaire'] = year
        return data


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
        if periode is None and self.instance is not None:
            periode = self.instance.periode
        if periode and periode.is_closed:
            raise serializers.ValidationError("Cette période d'évaluation est clôturée.")
        if periode and periode.type_periode != 'sequence':
            raise serializers.ValidationError(
                "Les notes ne peuvent être saisies que sur une séquence."
            )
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
        periode_id = data.get('periode_id')
        if school and periode_id:
            periode = PeriodeEvaluation.objects.for_school(school).filter(pk=periode_id).first()
            if periode and periode.type_periode != 'sequence':
                raise serializers.ValidationError(
                    {"periode_id": "Les notes ne peuvent être saisies que sur une séquence."}
                )
            if periode and periode.is_closed:
                raise serializers.ValidationError(
                    {"periode_id": "Cette période d'évaluation est clôturée."}
                )
        return data


class BulletinSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    student_nom       = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    periode_nom       = serializers.SerializerMethodField()
    periode_type      = serializers.CharField(source='periode.type_periode', read_only=True)
    classe_nom        = serializers.CharField(source='classe.nom', read_only=True)
    notes_detail      = serializers.SerializerMethodField()
    mention_display   = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'student': lambda school: Student.objects.for_school(school),
        'periode': lambda school: PeriodeEvaluation.objects.for_school(school),
        'classe': lambda school: Classe.objects.for_school(school),
    }

    class Meta:
        model  = Bulletin
        fields = [
            'id', 'uuid', 'student', 'student_nom', 'student_matricule',
            'periode', 'periode_nom', 'periode_type', 'classe', 'classe_nom',
            'moyenne_generale', 'rang', 'effectif_classe', 'mention', 'mention_display',
            'appreciation_generale', 'decision',
            'absences_justifiees', 'absences_injustifiees', 'retards',
            'signe_par', 'signature_date', 'signature_hash',
            'pdf_path', 'generated_at', 'notes_detail', 'created_at',
        ]
        read_only_fields = ['id', 'uuid', 'created_at', 'generated_at', 'decision']

    def _display_en(self):
        from schools.document_i18n import resolve_display_english
        request = self.context.get('request')
        school = getattr(request, 'school', None) if request else None
        return resolve_display_english(school, request=request)

    def get_periode_nom(self, obj):
        from schools.document_i18n import localize_periode_nom
        return localize_periode_nom(obj.periode.nom if obj.periode_id else '', en=self._display_en())

    def get_mention_display(self, obj):
        from schools.document_i18n import translate_mention
        return translate_mention(obj.mention or '', en=self._display_en())

    def get_notes_detail(self, obj):
        if self.context.get('summary'):
            return []
        notes = Note.objects.for_school(obj.school).filter(
            student=obj.student, periode=obj.periode
        ).select_related('matiere')
        return NoteSerializer(notes, many=True).data


class HonorRollEligibleSerializer(serializers.Serializer):
    bulletin_id = serializers.IntegerField()
    student_id = serializers.IntegerField()
    student_nom = serializers.CharField()
    student_matricule = serializers.CharField()
    moyenne_generale = serializers.DecimalField(max_digits=5, decimal_places=2)
    rang = serializers.IntegerField(allow_null=True)
    effectif_classe = serializers.IntegerField(allow_null=True)
    mention = serializers.CharField(allow_blank=True)
    suggested_reason = serializers.CharField()


class HonorRollAwardSerializer(serializers.ModelSerializer):
    student_nom = serializers.CharField(source='student.nom_complet', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    periode_nom = serializers.SerializerMethodField()
    classe_nom = serializers.CharField(source='classe.nom', read_only=True)
    issued_by_nom = serializers.SerializerMethodField()
    criterion_display = serializers.CharField(source='get_criterion_display', read_only=True)
    mention_display = serializers.SerializerMethodField()
    reason = serializers.SerializerMethodField()

    class Meta:
        model = HonorRollAward
        fields = [
            'id', 'uuid', 'student', 'student_nom', 'student_matricule',
            'classe', 'classe_nom', 'periode', 'periode_nom', 'bulletin',
            'criterion', 'criterion_display', 'criterion_top_n', 'criterion_min_average',
            'reason', 'moyenne', 'rang', 'effectif_classe', 'mention', 'mention_display',
            'issued_by', 'issued_by_nom', 'issued_at', 'created_at',
        ]
        read_only_fields = fields

    def _display_en(self, obj=None):
        from schools.document_i18n import resolve_display_english
        request = self.context.get('request')
        school = getattr(request, 'school', None) if request else None
        if school is None and obj is not None:
            school = getattr(obj, 'school', None)
        student = getattr(obj, 'student', None) if obj is not None else None
        classe = getattr(obj, 'classe', None) if obj is not None else None
        return resolve_display_english(school, request=request, student=student, classe=classe)

    def get_periode_nom(self, obj):
        from schools.document_i18n import localize_periode_nom
        return localize_periode_nom(
            obj.periode.nom if obj.periode_id else '',
            en=self._display_en(obj),
        )

    def get_mention_display(self, obj):
        from schools.document_i18n import translate_mention
        return translate_mention(obj.mention or '', en=self._display_en(obj))

    def get_reason(self, obj):
        from schools.document_i18n import resolve_honor_reason
        return resolve_honor_reason(obj)

    def get_issued_by_nom(self, obj):
        if not obj.issued_by:
            return ''
        return obj.issued_by.get_full_name() or obj.issued_by.username


class HonorRollIssueSerializer(serializers.Serializer):
    classe_id = serializers.IntegerField()
    periode_id = serializers.IntegerField()
    criterion = serializers.ChoiceField(choices=['top_n', 'min_average'])
    top_n = serializers.IntegerField(required=False, default=5, min_value=1, max_value=50)
    min_average = serializers.DecimalField(
        required=False, max_digits=5, decimal_places=2, default=Decimal('12.00'),
        min_value=Decimal('0'), max_value=Decimal('20'),
    )
    reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    shared_reason = serializers.BooleanField(required=False, default=False)
    student_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, allow_empty=True,
    )


class ImportCSVSerializer(serializers.Serializer):
    """Serializer pour l'import Excel d'élèves."""
    fichier     = serializers.FileField()
    classe_id   = serializers.IntegerField(required=False, allow_null=True)
    annee_scolaire = serializers.CharField(max_length=9, required=False, allow_blank=True)
    maj_existants  = serializers.BooleanField(default=False,
                    help_text="Mettre à jour les élèves existants (par matricule)")

    def validate_fichier(self, value):
        ext = value.name.split('.')[-1].lower()
        if ext not in ['xlsx', 'xls']:
            raise serializers.ValidationError("Format non supporté. Utilisez Excel (.xlsx ou .xls).")
        if value.size > 5 * 1024 * 1024:  # 5 Mo max
            raise serializers.ValidationError("Fichier trop volumineux (max 5 Mo).")
        return value

    def validate(self, data):
        year = (data.get('annee_scolaire') or '').strip()
        if not year:
            request = self.context.get('request')
            school = getattr(request, 'school', None) if request else None
            from schools.academic_year import resolve_current_year
            data['annee_scolaire'] = resolve_current_year(school)
        else:
            data['annee_scolaire'] = year
        return data

    def validate_classe_id(self, value):
        if value is None:
            return value
        request = self.context.get('request')
        school = getattr(request, 'school', None)
        if not Classe.objects.for_school(school).filter(pk=value).exists():
            raise serializers.ValidationError("Classe introuvable dans cette école.")
        return value
