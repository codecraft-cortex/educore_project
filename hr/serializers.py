"""
EduCore – Serializers RH
"""
from rest_framework import serializers

from accounts.models import CustomUser
from core.serializers import TenantScopedFieldsMixin
from students.models import Matiere
from .models import (
    Personnel, Contrat, AbsencePersonnel, FichePaie,
    HeureEnseignee, LignePaieHoraire,
)


class PersonnelSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    nom_complet = serializers.ReadOnlyField()
    anciennete_jours = serializers.ReadOnlyField()
    type_personnel_display = serializers.CharField(
        source='get_type_personnel_display', read_only=True
    )
    statut_display = serializers.CharField(
        source='get_statut_display', read_only=True
    )
    tenant_scoped_fields = {
        'user': lambda school: CustomUser.objects.filter(
            memberships__school=school, memberships__is_active=True,
        ).distinct(),
    }

    class Meta:
        model = Personnel
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet', 'sexe',
            'date_naissance', 'lieu_naissance', 'nationalite', 'photo',
            'telephone', 'email', 'adresse',
            'type_personnel', 'type_personnel_display',
            'statut', 'statut_display', 'poste', 'diplome', 'specialite',
            'date_embauche', 'anciennete_jours', 'user', 'is_active',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PersonnelListSerializer(serializers.ModelSerializer):
    """Serializer allégé pour les listes."""
    nom_complet = serializers.ReadOnlyField()
    type_personnel_display = serializers.CharField(
        source='get_type_personnel_display', read_only=True
    )
    statut_display = serializers.CharField(
        source='get_statut_display', read_only=True
    )

    class Meta:
        model = Personnel
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'nom_complet', 'sexe',
            'type_personnel', 'type_personnel_display',
            'statut', 'statut_display', 'poste', 'telephone', 'email',
            'date_embauche', 'is_active',
        ]


class ContratSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    personnel_nom = serializers.CharField(
        source='personnel.nom_complet', read_only=True
    )
    type_contrat_display = serializers.CharField(
        source='get_type_contrat_display', read_only=True
    )
    statut_display = serializers.CharField(
        source='get_statut_display', read_only=True
    )
    salaire_total = serializers.ReadOnlyField()
    is_expired = serializers.ReadOnlyField()
    tenant_scoped_fields = {
        'personnel': lambda school: Personnel.objects.for_school(school),
    }

    class Meta:
        model = Contrat
        fields = [
            'id', 'personnel', 'personnel_nom',
            'type_contrat', 'type_contrat_display',
            'statut', 'statut_display',
            'date_debut', 'date_fin',
            'salaire_base', 'primes', 'indemnites', 'salaire_total',
            'description', 'document', 'is_expired',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AbsencePersonnelSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    personnel_nom = serializers.CharField(
        source='personnel.nom_complet', read_only=True
    )
    type_absence_display = serializers.CharField(
        source='get_type_absence_display', read_only=True
    )
    statut_display = serializers.CharField(
        source='get_statut_display', read_only=True
    )
    duree_jours = serializers.ReadOnlyField()
    approuve_par_nom = serializers.CharField(
        source='approuve_par.get_full_name', read_only=True, default=None
    )
    tenant_scoped_fields = {
        'personnel': lambda school: Personnel.objects.for_school(school),
    }

    class Meta:
        model = AbsencePersonnel
        fields = [
            'id', 'personnel', 'personnel_nom',
            'type_absence', 'type_absence_display',
            'statut', 'statut_display',
            'date_debut', 'date_fin', 'duree_jours',
            'motif', 'justificatif',
            'approuve_par', 'approuve_par_nom',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'approuve_par', 'created_at', 'updated_at']


class FichePaieSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    personnel_nom = serializers.CharField(
        source='personnel.nom_complet', read_only=True
    )
    brut = serializers.ReadOnlyField()
    total_deductions = serializers.ReadOnlyField()
    lignes_horaires = serializers.SerializerMethodField()
    tenant_scoped_fields = {
        'personnel': lambda school: Personnel.objects.for_school(school),
        'contrat': lambda school: Contrat.objects.for_school(school),
    }

    class Meta:
        model = FichePaie
        fields = [
            'id', 'personnel', 'personnel_nom', 'contrat',
            'mois', 'annee',
            'salaire_base', 'primes', 'indemnites', 'heures_sup',
            'retenues', 'cotisations',
            'brut', 'total_deductions', 'net_a_payer',
            'is_paid', 'paid_at', 'payment_method', 'notes',
            'lignes_horaires',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_paid', 'paid_at']
        extra_kwargs = {
            'net_a_payer': {'required': False},
        }

    def get_lignes_horaires(self, obj):
        return LignePaieHoraireSerializer(obj.lignes_horaires.all(), many=True).data

    def validate(self, data):
        """Vérifie que le mois est entre 1 et 12."""
        mois = data.get('mois')
        if mois is not None and not (1 <= mois <= 12):
            raise serializers.ValidationError(
                {"mois": "Le mois doit être entre 1 et 12."}
            )
        if data.get('net_a_payer') in (None, ''):
            base = data.get('salaire_base')
            if base is None and self.instance is not None:
                base = self.instance.salaire_base
            primes = data.get('primes', getattr(self.instance, 'primes', 0) or 0)
            indemnites = data.get('indemnites', getattr(self.instance, 'indemnites', 0) or 0)
            heures = data.get('heures_sup', getattr(self.instance, 'heures_sup', 0) or 0)
            retenues = data.get('retenues', getattr(self.instance, 'retenues', 0) or 0)
            cotisations = data.get('cotisations', getattr(self.instance, 'cotisations', 0) or 0)
            if base is not None:
                data['net_a_payer'] = (
                    base + primes + indemnites + heures - retenues - cotisations
                )
        return data


class LignePaieHoraireSerializer(serializers.ModelSerializer):
    matiere_nom = serializers.CharField(source='matiere.nom', read_only=True)
    classe_nom = serializers.CharField(source='classe.nom', read_only=True)

    class Meta:
        model = LignePaieHoraire
        fields = [
            'id', 'fiche', 'matiere', 'matiere_nom', 'classe', 'classe_nom',
            'heures', 'taux_horaire', 'montant',
        ]
        read_only_fields = ['id', 'montant']


class HeureEnseigneeSerializer(TenantScopedFieldsMixin, serializers.ModelSerializer):
    matiere_nom = serializers.CharField(source='matiere.nom', read_only=True)
    classe_nom = serializers.CharField(source='matiere.classe.nom', read_only=True)
    classe_id = serializers.IntegerField(source='matiere.classe_id', read_only=True)
    taux_horaire = serializers.DecimalField(
        source='matiere.taux_horaire', max_digits=12, decimal_places=2,
        read_only=True, allow_null=True,
    )
    enseignant_nom = serializers.SerializerMethodField()
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    tenant_scoped_fields = {
        'enseignant': lambda school: CustomUser.objects.filter(
            memberships__school=school, memberships__is_active=True,
        ).distinct(),
        'matiere': lambda school: Matiere.objects.for_school(school),
    }

    class Meta:
        model = HeureEnseignee
        fields = [
            'id', 'enseignant', 'enseignant_nom',
            'matiere', 'matiere_nom', 'classe_id', 'classe_nom', 'taux_horaire',
            'date', 'heure_debut', 'heure_fin', 'duree_heures',
            'statut', 'statut_display', 'source',
            'confirme_par', 'confirme_le', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'duree_heures', 'confirme_par', 'confirme_le',
            'created_at', 'updated_at',
        ]

    def get_enseignant_nom(self, obj):
        if not obj.enseignant_id:
            return None
        return obj.enseignant.get_full_name() or obj.enseignant.username

    def create(self, validated_data):
        from .payroll import duree_heures
        debut = validated_data['heure_debut']
        fin = validated_data['heure_fin']
        validated_data['duree_heures'] = duree_heures(debut, fin)
        validated_data.setdefault('source', HeureEnseignee.SOURCE_MANUEL)
        validated_data.setdefault('statut', HeureEnseignee.STATUT_PLANIFIEE)
        return super().create(validated_data)
