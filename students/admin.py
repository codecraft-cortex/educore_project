from django.contrib import admin
from .models import Niveau, Serie, Classe, Matiere, Student, PeriodeEvaluation, Note, Bulletin


@admin.register(Niveau)
class NiveauAdmin(admin.ModelAdmin):
    list_display = ['nom', 'school', 'ordre']
    list_filter  = ['school']

@admin.register(Serie)
class SerieAdmin(admin.ModelAdmin):
    list_display = ['nom', 'niveau', 'school']
    list_filter  = ['school', 'niveau']

@admin.register(Classe)
class ClasseAdmin(admin.ModelAdmin):
    list_display = ['nom', 'niveau', 'serie', 'section', 'school', 'effectif_actuel', 'is_active']
    list_filter  = ['school', 'niveau', 'is_active']
    search_fields = ['nom']

@admin.register(Matiere)
class MatiereAdmin(admin.ModelAdmin):
    list_display = ['nom', 'code', 'coefficient', 'classe', 'school', 'is_active']
    list_filter  = ['school', 'classe']

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display  = ['matricule', 'nom', 'prenom', 'classe', 'school', 'status', 'is_active']
    list_filter   = ['school', 'classe', 'status', 'sexe']
    search_fields = ['matricule', 'nom', 'prenom']
    list_per_page = 50

@admin.register(PeriodeEvaluation)
class PeriodeAdmin(admin.ModelAdmin):
    list_display = ['nom', 'type_periode', 'numero', 'annee_scolaire', 'school', 'is_active', 'is_closed']
    list_filter  = ['school', 'type_periode', 'annee_scolaire']

@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display  = ['student', 'matiere', 'periode', 'note', 'school']
    list_filter   = ['school', 'periode', 'matiere']
    search_fields = ['student__nom', 'student__matricule']

@admin.register(Bulletin)
class BulletinAdmin(admin.ModelAdmin):
    list_display  = ['student', 'periode', 'classe', 'moyenne_generale', 'rang', 'mention', 'school']
    list_filter   = ['school', 'periode', 'classe']
    search_fields = ['student__nom', 'student__matricule']
    readonly_fields = ['uuid', 'signature_hash', 'generated_at']
