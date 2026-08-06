"""
EduCore – Admin RH
"""
from django.contrib import admin
from .models import (
    Personnel, Contrat, AbsencePersonnel, FichePaie,
    HeureEnseignee, LignePaieHoraire,
)


@admin.register(Personnel)
class PersonnelAdmin(admin.ModelAdmin):
    list_display = ('nom', 'prenom', 'matricule', 'type_personnel', 'statut', 'school')
    list_filter = ('type_personnel', 'statut', 'school', 'is_active')
    search_fields = ('nom', 'prenom', 'matricule', 'school__name')


@admin.register(Contrat)
class ContratAdmin(admin.ModelAdmin):
    list_display = ('personnel', 'type_contrat', 'statut', 'date_debut', 'date_fin', 'salaire_base', 'school')
    list_filter = ('type_contrat', 'statut', 'school')
    search_fields = ('personnel__nom', 'personnel__prenom', 'school__name')


@admin.register(AbsencePersonnel)
class AbsencePersonnelAdmin(admin.ModelAdmin):
    list_display = ('personnel', 'type_absence', 'statut', 'date_debut', 'date_fin', 'school')
    list_filter = ('type_absence', 'statut', 'school')
    search_fields = ('personnel__nom', 'personnel__prenom', 'school__name')


@admin.register(FichePaie)
class FichePaieAdmin(admin.ModelAdmin):
    list_display = ('personnel', 'mois', 'annee', 'net_a_payer', 'is_paid', 'school')
    list_filter = ('is_paid', 'mois', 'annee', 'school')
    search_fields = ('personnel__nom', 'personnel__prenom', 'school__name')


@admin.register(HeureEnseignee)
class HeureEnseigneeAdmin(admin.ModelAdmin):
    list_display = (
        'enseignant', 'matiere', 'date', 'heure_debut', 'heure_fin',
        'duree_heures', 'statut', 'source', 'school',
    )
    list_filter = ('statut', 'source', 'school')
    search_fields = ('enseignant__username', 'matiere__nom')


@admin.register(LignePaieHoraire)
class LignePaieHoraireAdmin(admin.ModelAdmin):
    list_display = ('fiche', 'matiere', 'classe', 'heures', 'taux_horaire', 'montant', 'school')
    list_filter = ('school',)
