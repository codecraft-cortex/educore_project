"""
EduCore – Modèles Examens & Emploi du temps
"""
from django.db import models
from django.core.exceptions import ValidationError
from core.models import TenantModel


class Salle(TenantModel):
    """Salle physique de l'établissement."""
    nom       = models.CharField(max_length=100)
    capacite  = models.PositiveIntegerField(default=30)
    type_salle = models.CharField(max_length=50, blank=True,
                 help_text="Ex: Amphithéâtre, Labo, Salle normale")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Salle"
        unique_together = [('school', 'nom')]
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.capacite} places)"


class ExamSession(TenantModel):
    """
    Session d'examen : BEPC, BAC, Compositions trimestrielles, etc.
    Regroupe plusieurs épreuves.
    """
    TYPE_CHOICES = [
        ('composition', 'Composition trimestrielle'),
        ('bepc',        'BEPC'),
        ('bac',         'Baccalauréat'),
        ('rattrapage',  'Rattrapage'),
        ('autre',       'Autre'),
    ]

    nom            = models.CharField(max_length=200)
    type_examen    = models.CharField(max_length=20, choices=TYPE_CHOICES, default='composition')
    annee_scolaire = models.CharField(max_length=9, default='2025-2026')
    date_debut     = models.DateField()
    date_fin       = models.DateField()
    description    = models.TextField(blank=True)
    is_active      = models.BooleanField(default=True)
    is_closed      = models.BooleanField(default=False,
                     help_text="Session clôturée — plus de modification possible")

    class Meta:
        verbose_name = "Session d'examen"
        ordering = ['-date_debut']

    def __str__(self):
        return f"{self.nom} ({self.annee_scolaire})"

    def clean(self):
        if self.date_fin < self.date_debut:
            raise ValidationError("La date de fin doit être après la date de début.")


class Epreuve(TenantModel):
    """
    Épreuve individuelle dans une session d'examen.
    Ex: Mathématiques — Terminale C — Salle A — 08h00-10h00
    """
    session    = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name='epreuves')
    matiere    = models.ForeignKey('students.Matiere', on_delete=models.PROTECT, related_name='epreuves')
    classe     = models.ForeignKey('students.Classe', on_delete=models.CASCADE, related_name='epreuves')
    salle      = models.ForeignKey(Salle, on_delete=models.SET_NULL, null=True, blank=True, related_name='epreuves')
    surveillant = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='epreuves_surveillees'
    )
    date       = models.DateField()
    heure_debut = models.TimeField()
    heure_fin   = models.TimeField()
    duree_minutes = models.PositiveIntegerField(default=120)
    coefficient   = models.DecimalField(max_digits=4, decimal_places=2, default=1)
    notes_saisies = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Épreuve"
        ordering = ['date', 'heure_debut']

    def __str__(self):
        return f"{self.matiere.nom} — {self.classe.nom} — {self.date}"

    def clean(self):
        if self.heure_fin <= self.heure_debut:
            raise ValidationError("L'heure de fin doit être après l'heure de début.")

    def check_conflicts(self):
        """Vérifie les conflits de classe et de surveillant (pas de salle : la classe = salle)."""
        conflicts = []
        qs = Epreuve.objects.for_school(self.school).filter(
            date=self.date
        ).exclude(pk=self.pk)

        for other in qs:
            # Chevauchement horaire ?
            if not (self.heure_fin <= other.heure_debut or
                    self.heure_debut >= other.heure_fin):

                # Conflit de surveillant
                if self.surveillant and self.surveillant == other.surveillant:
                    conflicts.append({
                        "code": "PROCTOR_BUSY",
                        "type": "surveillant",
                        "message": f"Conflit de surveillant avec {other.matiere.nom} — {other.classe.nom}",
                        "epreuve_id": other.id,
                        "classe": other.classe.nom,
                        "matiere": other.matiere.nom,
                    })

                # Même classe au même moment
                if self.classe == other.classe:
                    conflicts.append({
                        "code": "CLASS_BUSY_EXAM",
                        "type": "classe",
                        "message": f"La classe {self.classe.nom} a déjà une épreuve à cet horaire",
                        "epreuve_id": other.id,
                        "classe": self.classe.nom,
                    })

        return conflicts


class EmploiDuTemps(TenantModel):
    """
    Créneau dans l'emploi du temps hebdomadaire.
    """
    JOUR_CHOICES = [
        (0, 'Lundi'),
        (1, 'Mardi'),
        (2, 'Mercredi'),
        (3, 'Jeudi'),
        (4, 'Vendredi'),
        (5, 'Samedi'),
    ]

    classe      = models.ForeignKey('students.Classe', on_delete=models.CASCADE, related_name='emploi_du_temps')
    matiere     = models.ForeignKey('students.Matiere', on_delete=models.PROTECT, related_name='emploi_du_temps')
    enseignant  = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='emploi_du_temps'
    )
    salle       = models.ForeignKey(Salle, on_delete=models.SET_NULL, null=True, blank=True)
    jour        = models.IntegerField(choices=JOUR_CHOICES)
    heure_debut = models.TimeField()
    heure_fin   = models.TimeField()
    annee_scolaire = models.CharField(max_length=9, default='2025-2026')
    is_active   = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Emploi du temps"
        verbose_name_plural = "Emplois du temps"
        ordering = ['jour', 'heure_debut']

    def __str__(self):
        return f"{self.classe.nom} — {self.matiere.nom} — {self.get_jour_display()} {self.heure_debut}"

    def clean(self):
        if self.heure_fin <= self.heure_debut:
            raise ValidationError("L'heure de fin doit être après l'heure de début.")

    def check_conflicts(self):
        """Vérifie les conflits EDT (classe / enseignant). Pas de salle : la classe représente sa salle.
        Intervalles half-open [debut, fin) : un cours 08–10 et un suivant 10–12 ne se chevauchent pas.
        """
        conflicts = []
        qs = EmploiDuTemps.objects.for_school(self.school).filter(
            jour=self.jour, annee_scolaire=self.annee_scolaire, is_active=True
        ).exclude(pk=self.pk)

        start = self.heure_debut
        end = self.heure_fin
        if start is None or end is None:
            return conflicts

        for other in qs:
            # Chevauchement strict : adjacent (fin == debut) autorisé
            overlaps = start < other.heure_fin and end > other.heure_debut
            if not overlaps:
                continue

            if self.enseignant_id and self.enseignant_id == other.enseignant_id:
                conflicts.append({
                    "code": "TEACHER_BUSY",
                    "type": "enseignant",
                    "message": f"Enseignant déjà occupé avec {other.classe.nom} — {other.matiere.nom}",
                    "classe": other.classe.nom,
                    "matiere": other.matiere.nom,
                })

            if self.classe_id == other.classe_id:
                conflicts.append({
                    "code": "CLASS_BUSY",
                    "type": "classe",
                    "message": f"La classe {self.classe.nom} a déjà un cours à cet horaire",
                    "classe": self.classe.nom,
                })

        return conflicts
