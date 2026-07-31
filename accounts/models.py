"""
EduCore – Modèle utilisateur personnalisé + affiliations multi-écoles
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """
    Compte global. Le rôle école actif vient de UserSchool + JWT.
    `role=super_admin` reste le flag plateforme (sans UserSchool requis).
    """
    ROLE_CHOICES = [
        ('super_admin', 'Super Administrateur EduCore'),
        ('admin',       'Administrateur École'),
        ('accountant',  'Comptable'),
        ('teacher',     'Enseignant'),
        ('readonly',    'Lecture seule'),
    ]

    role        = models.CharField(max_length=20, choices=ROLE_CHOICES, default='readonly')
    phone       = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_platform_admin(self):
        return self.is_superuser or self.role == 'super_admin'

    @property
    def is_school_admin(self):
        return self.role in ('admin', 'super_admin')

    @property
    def can_manage_finances(self):
        return self.role in ('admin', 'super_admin', 'accountant')

    def active_memberships(self):
        return self.memberships.filter(is_active=True).select_related('school')


class UserSchool(models.Model):
    """Affiliation utilisateur ↔ école avec un rôle par établissement."""

    SCHOOL_ROLE_CHOICES = [
        ('admin',      'Administrateur École'),
        ('accountant', 'Comptable'),
        ('teacher',    'Enseignant'),
        ('readonly',   'Lecture seule'),
    ]

    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name="Utilisateur",
    )
    school = models.ForeignKey(
        'schools.School',
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name="École",
    )
    role = models.CharField(
        max_length=20,
        choices=SCHOOL_ROLE_CHOICES,
        default='readonly',
        verbose_name="Rôle dans l'école",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Affiliation école"
        verbose_name_plural = "Affiliations écoles"
        unique_together = [('user', 'school')]
        ordering = ['school__name']

    def __str__(self):
        return f"{self.user.username} @ {self.school.name} ({self.role})"
