from django.contrib import admin
from .models import Salle, ExamSession, Epreuve, EmploiDuTemps

@admin.register(Salle)
class SalleAdmin(admin.ModelAdmin):
    list_display = ['nom', 'capacite', 'type_salle', 'school', 'is_active']
    list_filter  = ['school', 'is_active']

@admin.register(ExamSession)
class ExamSessionAdmin(admin.ModelAdmin):
    list_display = ['nom', 'type_examen', 'annee_scolaire', 'date_debut', 'date_fin', 'school', 'is_closed']
    list_filter  = ['school', 'type_examen', 'annee_scolaire']

@admin.register(Epreuve)
class EpreuveAdmin(admin.ModelAdmin):
    list_display = ['matiere', 'classe', 'session', 'date', 'heure_debut', 'heure_fin', 'salle', 'school']
    list_filter  = ['school', 'session', 'date']

@admin.register(EmploiDuTemps)
class EmploiDuTempsAdmin(admin.ModelAdmin):
    list_display = ['classe', 'matiere', 'jour', 'heure_debut', 'heure_fin', 'salle', 'school', 'is_active']
    list_filter  = ['school', 'jour', 'annee_scolaire']
