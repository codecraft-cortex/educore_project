"""
EduCore – Serializers Examens & Emploi du temps
"""
from rest_framework import serializers

from accounts.models import CustomUser
from core.serializers import TenantScopedFieldsMixin
from schools.academic_year import resolve_current_year
from students.models import Classe, Matiere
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
        extra_kwargs = {
            'annee_scolaire': {'required': False, 'allow_blank': True},
        }

    def get_nb_epreuves(self, obj):
        return obj.epreuves.count()

    def validate(self, data):
        if data.get('date_fin') and data.get('date_debut'):
            if data['date_fin'] < data['date_debut']:
                raise serializers.ValidationError("La date de fin doit être après la date de début.")
        # Année scolaire = année courante de l'école si absente / vide
        year = (data.get('annee_scolaire') or '').strip()
        if not year:
            request = self.context.get('request')
            school = getattr(request, 'school', None) if request else None
            data['annee_scolaire'] = resolve_current_year(school)
        else:
            data['annee_scolaire'] = year
        return data


class EpreuveSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    matiere_nom    = serializers.CharField(source='matiere.nom', read_only=True)
    classe_nom     = serializers.CharField(source='classe.nom', read_only=True)
    salle_nom      = serializers.SerializerMethodField()
    surveillant_nom = serializers.SerializerMethodField()
    conflicts      = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'session': lambda school: ExamSession.objects.for_school(school),
        'matiere': lambda school: Matiere.objects.for_school(school),
        'classe': lambda school: Classe.objects.for_school(school),
        'salle': lambda school: Salle.objects.for_school(school),
        'surveillant': lambda school: CustomUser.objects.filter(
            memberships__school=school, memberships__is_active=True,
        ).distinct(),
    }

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
        session = data.get('session') or getattr(self.instance, 'session', None)
        date    = data.get('date') or getattr(self.instance, 'date', None)
        if session and date:
            if date < session.date_debut or date > session.date_fin:
                raise serializers.ValidationError(
                    f"La date doit être dans la session ({session.date_debut} → {session.date_fin})."
                )

        request = self.context.get('request')
        school = getattr(request, 'school', None) if request else None
        if self.instance is not None:
            school = school or self.instance.school

        if school is not None:
            fields = (
                'session', 'matiere', 'classe', 'salle', 'surveillant',
                'date', 'heure_debut', 'heure_fin', 'duree_minutes', 'coefficient',
            )
            attrs = {}
            for field in fields:
                if field in data:
                    attrs[field] = data[field]
                elif self.instance is not None:
                    attrs[field] = getattr(self.instance, field)
            candidate = Epreuve(school=school, pk=getattr(self.instance, 'pk', None), **attrs)
            conflicts = candidate.check_conflicts()
            if conflicts:
                raise serializers.ValidationError({
                    'conflicts': conflicts,
                    'non_field_errors': [c['message'] for c in conflicts],
                })
        return data


class EmploiDuTempsSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    classe_nom     = serializers.CharField(source='classe.nom', read_only=True)
    matiere_nom    = serializers.CharField(source='matiere.nom', read_only=True)
    salle_nom      = serializers.SerializerMethodField()
    enseignant_nom = serializers.SerializerMethodField()
    jour_display   = serializers.CharField(source='get_jour_display', read_only=True)
    conflicts      = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'classe': lambda school: Classe.objects.for_school(school),
        'matiere': lambda school: Matiere.objects.for_school(school),
        'enseignant': lambda school: CustomUser.objects.filter(
            memberships__school=school, memberships__is_active=True,
        ).distinct(),
        'salle': lambda school: Salle.objects.for_school(school),
    }

    class Meta:
        model  = EmploiDuTemps
        fields = [
            'id', 'classe', 'classe_nom', 'matiere', 'matiere_nom',
            'enseignant', 'enseignant_nom', 'salle', 'salle_nom',
            'jour', 'jour_display', 'heure_debut', 'heure_fin',
            'annee_scolaire', 'is_active', 'conflicts', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


    def get_salle_nom(self, obj):
        # La salle d'un cours = le nom de la classe (pas une salle physique générique)
        if obj.classe_id:
            return obj.classe.nom
        return None

    def get_enseignant_nom(self, obj):
        if obj.enseignant:
            return obj.enseignant.get_full_name() or obj.enseignant.username
        return None

    def get_conflicts(self, obj):
        if obj.pk:
            return obj.check_conflicts()
        return []

    def validate(self, data):
        # Ne plus attacher de salle physique : la classe fait office de salle
        data['salle'] = None

        debut = data.get('heure_debut')
        fin = data.get('heure_fin')
        if self.instance is not None:
            if debut is None:
                debut = self.instance.heure_debut
            if fin is None:
                fin = self.instance.heure_fin
        if debut and fin and fin <= debut:
            raise serializers.ValidationError("L'heure de fin doit être après l'heure de début.")

        request = self.context.get('request')
        school = getattr(request, 'school', None) if request else None
        if self.instance is not None:
            school = school or self.instance.school

        if school is not None:
            fields = (
                'classe', 'matiere', 'enseignant', 'salle',
                'jour', 'heure_debut', 'heure_fin', 'annee_scolaire', 'is_active',
            )
            attrs = {}
            for field in fields:
                if field in data:
                    attrs[field] = data[field]
                elif self.instance is not None:
                    attrs[field] = getattr(self.instance, field)
                elif field == 'annee_scolaire':
                    attrs[field] = resolve_current_year(school)
                elif field == 'is_active':
                    attrs[field] = True
                elif field == 'salle':
                    attrs[field] = None
            candidate = EmploiDuTemps(
                school=school, pk=getattr(self.instance, 'pk', None), **attrs
            )
            conflicts = candidate.check_conflicts()
            if conflicts:
                raise serializers.ValidationError({
                    'conflicts': conflicts,
                    'non_field_errors': [c['message'] for c in conflicts],
                })
        return data
