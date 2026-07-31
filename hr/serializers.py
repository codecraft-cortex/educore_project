"""
EduCore – Serializers RH
"""
from rest_framework import serializers

from accounts.models import CustomUser
from core.serializers import TenantScopedFieldsMixin
from .models import Personnel, Contrat, AbsencePersonnel, FichePaie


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
            'id', 'matricule', 'nom_complet', 'sexe',
            'type_personnel', 'type_personnel_display',
            'statut', 'statut_display', 'poste', 'telephone',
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
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, data):
        """Vérifie que le mois est entre 1 et 12."""
        mois = data.get('mois')
        if mois is not None and not (1 <= mois <= 12):
            raise serializers.ValidationError(
                {"mois": "Le mois doit être entre 1 et 12."}
            )
        return data
