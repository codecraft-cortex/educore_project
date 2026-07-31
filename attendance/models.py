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
    recorded_by = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.PROTECT,
        related_name='recorded_attendances', verbose_name="Enseignant"
    )

    date       = models.DateField(verbose_name="Date")
    status     = models.CharField(max_length=10, choices=STATUS_CHOICES, default='present')
    notes      = models.TextField(blank=True, verbose_name="Observations")

    # Sync hors-ligne
    offline_uuid = models.UUIDField(null=True, blank=True)
    is_synced    = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Présence"
        verbose_name_plural = "Présences"
        ordering = ['-date', 'student__nom']
        unique_together = [('school', 'student', 'date', 'classe')]
        indexes = [
            models.Index(fields=['school', 'date']),
            models.Index(fields=['school', 'classe', 'date']),
            models.Index(fields=['student', 'date']),
        ]

    def __str__(self):
        return f"{self.student} — {self.date} — {self.get_status_display()}"


class AttendanceSession(TenantModel):
    """
    Regroupe toutes les présences d'une classe pour une date donnée.
    Permet de savoir si l'appel a été fait ou non.
    """
    classe       = models.ForeignKey(
        'students.Classe', on_delete=models.CASCADE,
        related_name='sessions', verbose_name="Classe"
    )
    date         = models.DateField(verbose_name="Date")
    recorded_by  = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.PROTECT,
        verbose_name="Enseignant"
    )
    is_complete  = models.BooleanField(default=False, help_text="Appel terminé")
    notes        = models.TextField(blank=True)

    class Meta:
        verbose_name = "Session de présence"
        verbose_name_plural = "Sessions de présence"
        unique_together = [('school', 'classe', 'date')]
        ordering = ['-date']

    def __str__(self):
        return f"{self.classe} — {self.date}"

    @property
    def taux_presence(self):
        total   = self.classe.students.filter(is_active=True).count()
        present = Attendance.objects.for_school(self.school).filter(
            classe=self.classe, date=self.date, status='present'
        ).count()
        return round((present / total * 100), 1) if total > 0 else 0
