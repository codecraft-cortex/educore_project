"""
EduCore – Modèles Attendance (Présences)
"""
from django.db import models
from core.models import TenantModel


class Attendance(TenantModel):
    """Enregistrement de présence d'un élève pour une séance donnée."""

    STATUS_CHOICES = [
        ('present', 'Présent'),
        ('absent',  'Absent'),
        ('late',    'En retard'),
        ('excused', 'Absent excusé'),
    ]

    student    = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE,
        related_name='attendances', verbose_name="Élève"
    )
    classe     = models.ForeignKey(
        'students.Classe', on_delete=models.CASCADE,
        related_name='attendances', verbose_name="Classe"
    )
    matiere    = models.ForeignKey(
        'students.Matiere', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='attendances', verbose_name="Matière"
    )
    recorded_by = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.PROTECT,
        related_name='recorded_attendances', verbose_name="Enseignant"
    )

    date       = models.DateField(verbose_name="Date")
    heures     = models.PositiveSmallIntegerField(
        default=1, verbose_name="Heures de cours",
        help_text="Durée de la séance en heures (ex. 1h, 2h, 3h)"
    )
    status     = models.CharField(max_length=10, choices=STATUS_CHOICES, default='present')
    notes      = models.TextField(blank=True, verbose_name="Observations")

    # Sync hors-ligne
    offline_uuid = models.UUIDField(null=True, blank=True)
    is_synced    = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Présence"
        verbose_name_plural = "Présences"
        ordering = ['-date', 'student__nom']
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'student', 'date', 'classe', 'matiere'],
                condition=models.Q(matiere__isnull=False),
                name='uniq_att_school_student_date_classe_matiere',
            ),
            models.UniqueConstraint(
                fields=['school', 'student', 'date', 'classe'],
                condition=models.Q(matiere__isnull=True),
                name='uniq_att_school_student_date_classe_general',
            ),
        ]
        indexes = [
            models.Index(fields=['school', 'date']),
            models.Index(fields=['school', 'classe', 'date']),
            models.Index(fields=['school', 'classe', 'matiere', 'date']),
            models.Index(fields=['student', 'date']),
        ]

    def __str__(self):
        mat = f" ({self.matiere.nom})" if self.matiere_id else ""
        return f"{self.student} — {self.date}{mat} — {self.get_status_display()}"


class AttendanceSession(TenantModel):
    """
    Regroupe toutes les présences d'une classe (et d'une matière) pour une date donnée.
    Permet de savoir si l'appel a été fait ou non et combien d'heures dure la séance.
    """
    classe       = models.ForeignKey(
        'students.Classe', on_delete=models.CASCADE,
        related_name='sessions', verbose_name="Classe"
    )
    matiere      = models.ForeignKey(
        'students.Matiere', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='attendance_sessions', verbose_name="Matière"
    )
    date         = models.DateField(verbose_name="Date")
    heures       = models.PositiveSmallIntegerField(
        default=1, verbose_name="Durée (heures)"
    )
    recorded_by  = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.PROTECT,
        verbose_name="Enseignant"
    )
    is_complete  = models.BooleanField(default=False, help_text="Appel terminé")
    notes        = models.TextField(blank=True)

    class Meta:
        verbose_name = "Session de présence"
        verbose_name_plural = "Sessions de présence"
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'classe', 'date', 'matiere'],
                condition=models.Q(matiere__isnull=False),
                name='uniq_attsess_school_classe_date_matiere',
            ),
            models.UniqueConstraint(
                fields=['school', 'classe', 'date'],
                condition=models.Q(matiere__isnull=True),
                name='uniq_attsess_school_classe_date_general',
            ),
        ]
        ordering = ['-date', '-created_at']

    def __str__(self):
        mat = f" — {self.matiere.nom}" if self.matiere_id else ""
        return f"{self.classe}{mat} — {self.date}"

    @property
    def taux_presence(self):
        total   = self.classe.students.filter(is_active=True).count()
        qs = Attendance.objects.for_school(self.school).filter(
            classe=self.classe, date=self.date, status='present',
        )
        if self.matiere_id:
            qs = qs.filter(matiere_id=self.matiere_id)
        else:
            qs = qs.filter(matiere__isnull=True)
        present = qs.count()
        return round((present / total * 100), 1) if total > 0 else 0
