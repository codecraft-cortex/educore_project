"""
EduCore – Modèle utilisateur personnalisé + affiliations multi-écoles

Rôles école (UserSchool) — lancement :
  admin       → Proviseur / Principal / Censeur (gestion complète)
  accountant  → Intendant / Économe (finances)
  teacher     → Enseignant / Professeur principal (notes, pointage)
  surveillant → Surveillant général / Surveillant (présences)
  readonly    → Lecture seule (accès limité, utilitaire)
"""
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'super_admin')
        return super().create_superuser(username, email, password, **extra_fields)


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
        ('surveillant', 'Surveillant'),
        ('readonly',    'Lecture seule'),
        ('student',     'Élève (portail)'),
        ('parent',      'Parent (portail)'),
    ]

    role        = models.CharField(max_length=20, choices=ROLE_CHOICES, default='readonly')
    phone       = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)
    deleted_at  = models.DateTimeField(
        null=True, blank=True,
        verbose_name="Supprimé le",
        help_text="Soft-delete : compte marqué comme supprimé (distinct de suspendu).",
    )

    objects = CustomUserManager()

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_platform_admin(self):
        """Uniquement le superadmin plateforme EduCore."""
        return self.role == 'super_admin'

    @property
    def is_school_admin(self):
        """True si superadmin plateforme ou affilié admin actif (toute école)."""
        if self.role == 'super_admin':
            return True
        return self.memberships.filter(is_active=True, role='admin').exists()

    @property
    def can_manage_finances(self):
        """True si superadmin ou affilié admin/comptable actif (toute école)."""
        if self.role == 'super_admin':
            return True
        return self.memberships.filter(
            is_active=True, role__in=('admin', 'accountant'),
        ).exists()

    def is_school_admin_for(self, school):
        if self.role == 'super_admin':
            return True
        return self.memberships.filter(
            school=school, is_active=True, role='admin',
        ).exists()

    def can_manage_finances_for(self, school):
        if self.role == 'super_admin':
            return True
        return self.memberships.filter(
            school=school, is_active=True, role__in=('admin', 'accountant'),
        ).exists()

    def active_memberships(self):
        return self.memberships.filter(is_active=True).select_related('school')


class UserSchool(models.Model):
    """Affiliation utilisateur ↔ école avec un rôle (plusieurs rôles possibles par école)."""

    SCHOOL_ROLE_CHOICES = [
        ('admin',       'Administrateur (Proviseur / Censeur)'),
        ('accountant',  'Comptable (Intendant / Économe)'),
        ('teacher',     'Enseignant'),
        ('surveillant', 'Surveillant'),
        ('readonly',    'Lecture seule'),
        ('student',     'Élève (portail)'),
        ('parent',      'Parent (portail)'),
    ]

    # Rôles qui gèrent l'établissement
    SCHOOL_MANAGER_ROLES = frozenset({'admin'})

    # Rôles de lancement (hors lecture seule)
    LAUNCH_ROLES = frozenset({'admin', 'accountant', 'teacher', 'surveillant'})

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
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'school', 'role'],
                name='accounts_userschool_user_school_role_uniq',
            ),
        ]
        ordering = ['school__name', 'role']

    def __str__(self):
        return f"{self.user.username} @ {self.school.name} ({self.role})"


class PasswordResetTicket(models.Model):
    """Demande publique de reset MDP — traitée manuellement par le superadmin."""

    STATUS_PENDING = 'pending'
    STATUS_RESOLVED = 'resolved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'En attente'),
        (STATUS_RESOLVED, 'Résolue'),
        (STATUS_REJECTED, 'Rejetée'),
    ]

    identifier = models.CharField(
        max_length=254,
        verbose_name="Identifiant saisi",
        help_text="E-mail ou nom d'utilisateur fourni par le demandeur",
    )
    email = models.EmailField(blank=True, verbose_name="E-mail de contact")
    reason = models.TextField(verbose_name="Raison")
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='password_reset_tickets',
        verbose_name="Utilisateur trouvé",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        verbose_name="Statut",
    )
    admin_note = models.TextField(blank=True, verbose_name="Note admin")
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_password_reset_tickets',
        verbose_name="Résolu par",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Demande reset mot de passe"
        verbose_name_plural = "Demandes reset mot de passe"

    def __str__(self):
        return f"Reset {self.identifier} ({self.status})"
