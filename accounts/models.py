"""
Gescole – Modèle utilisateur personnalisé
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('super_admin', 'Super Administrateur Gescole'),
        ('admin',       'Administrateur École'),
        ('accountant',  'Comptable'),
        ('teacher',     'Enseignant'),
        ('readonly',    'Lecture seule'),
    ]

    school = models.ForeignKey(
        'schools.School',
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='users',
        verbose_name="École",
    )
    role        = models.CharField(max_length=20, choices=ROLE_CHOICES, default='readonly')
    phone       = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_school_admin(self):
        return self.role in ('admin', 'super_admin')

    @property
    def can_manage_finances(self):
        return self.role in ('admin', 'super_admin', 'accountant')
