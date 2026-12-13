"""
EduCore – Modèles RH (Ressources Humaines)
Personnel, Contrats, Absences, Fiches de paie
"""
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from core.models import TenantModel


class Personnel(TenantModel):
    """
    Membre du personnel de l'établissement.
    Peut être un enseignant, du personnel administratif, technique, etc.
    """
    TYPE_CHOICES = [
        ('enseignant',      'Enseignant'),
        ('administratif',   'Personnel administratif'),
        ('technique',       'Personnel technique'),
        ('direction',       'Direction'),
        ('surveillance',    'Surveillant'),
        ('autre',           'Autre'),
    ]

    STATUT_CHOICES = [
        ('actif',       'En activité'),
        ('conge',       'En congé'),
        ('suspendu',    'Suspendu'),
        ('demission',   'Démissionnaire'),
        ('licencie',    'Licencié'),
        ('retraite',    'Retraité'),
    ]

    # Identité
    matricule       = models.CharField(max_length=50, verbose_name="Matricule")
    nom             = models.CharField(max_length=100, verbose_name="Nom")
    prenom          = models.CharField(max_length=100, verbose_name="Prénom")
    sexe            = models.CharField(
        max_length=1,
        choices=[('M', 'Masculin'), ('F', 'Féminin')],
        default='M'
    )
    date_naissance  = models.DateField(null=True, blank=True, verbose_name="Date de naissance")
    lieu_naissance  = models.CharField(max_length=100, blank=True, verbose_name="Lieu de naissance")
    nationalite     = models.CharField(max_length=50, blank=True, default='Camerounaise')
    photo           = models.ImageField(upload_to='personnel/', blank=True, null=True)

    # Contact
    telephone       = models.CharField(max_length=20, blank=True)
    email           = models.EmailField(blank=True)
    adresse         = models.TextField(blank=True, verbose_name="Adresse")

    # Professionnel
    type_personnel  = models.CharField(max_length=20, choices=TYPE_CHOICES, default='enseignant')
    statut          = models.CharField(max_length=20, choices=STATUT_CHOICES, default='actif')
    poste           = models.CharField(max_length=100, blank=True, verbose_name="Poste/Fonction")
    diplome         = models.CharField(max_length=200, blank=True, verbose_name="Diplôme le plus élevé")
    specialite      = models.CharField(max_length=100, blank=True, verbose_name="Spécialité")
    date_embauche   = models.DateField(null=True, blank=True, verbose_name="Date d'embauche")

    # Lien facultatif avec un compte utilisateur (un par école)
    user = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='personnel_profiles',
        verbose_name="Compte utilisateur lié",
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Personnel"
        verbose_name_plural = "Personnel"
        ordering = ['nom', 'prenom']
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'matricule'],
                name='hr_personnel_school_matricule_uniq',
            ),
            models.UniqueConstraint(
                fields=['school', 'user'],
                condition=models.Q(user__isnull=False),
                name='hr_personnel_school_user_uniq',
            ),
        ]

    def __str__(self):
        return f"{self.nom} {self.prenom} ({self.get_type_personnel_display()})"

    @property
    def nom_complet(self):
        return f"{self.nom} {self.prenom}"

    @property
    def anciennete_jours(self):
        """Calcule l'ancienneté en jours depuis la date d'embauche."""
        if not self.date_embauche:
            return 0
        from django.utils import timezone
        return (timezone.now().date() - self.date_embauche).days


class Contrat(TenantModel):
    """
    Contrat de travail lié à un membre du personnel.
    Un personnel peut avoir plusieurs contrats successifs (CDD → CDI, renouvellements).
    """
    TYPE_CHOICES = [
        ('cdd',         'CDD'),
        ('cdi',         'CDI'),
        ('vacation',    'Vacation'),
        ('stage',       'Stage'),
        ('temporaire',  'Temporaire'),
    ]

    STATUT_CHOICES = [
        ('actif',   'En cours'),
        ('expire',  'Expiré'),
        ('resilie', 'Résilié'),
    ]

    personnel       = models.ForeignKey(
        Personnel, on_delete=models.CASCADE,
        related_name='contrats', verbose_name="Personnel"
    )
    type_contrat    = models.CharField(max_length=20, choices=TYPE_CHOICES, default='cdd')
    statut          = models.CharField(max_length=20, choices=STATUT_CHOICES, default='actif')
    date_debut      = models.DateField(verbose_name="Date de début")
    date_fin        = models.DateField(null=True, blank=True, verbose_name="Date de fin")
    salaire_base    = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Salaire de base (FCFA)"
    )
    primes          = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=0, verbose_name="Primes (FCFA)"
    )
    indemnites      = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=0, verbose_name="Indemnités (FCFA)"
    )
    description     = models.TextField(blank=True, verbose_name="Observations")
    document        = models.FileField(
        upload_to='contrats/', blank=True, null=True,
        verbose_name="Document contrat (PDF)"
    )

    class Meta:
        verbose_name = "Contrat"
        verbose_name_plural = "Contrats"
        ordering = ['-date_debut']

    def __str__(self):
        return f"{self.personnel.nom_complet} — {self.get_type_contrat_display()} ({self.date_debut})"

    @property
    def salaire_total(self):
        """Salaire de base + primes + indemnités."""
        return self.salaire_base + self.primes + self.indemnites

    @property
    def is_expired(self):
        """Vérifie si le contrat est expiré (CDD avec date de fin dépassée)."""
        if self.date_fin is None:
            return False
        from django.utils import timezone
        return timezone.now().date() > self.date_fin


class AbsencePersonnel(TenantModel):
    """
    Absence d'un membre du personnel (congé, maladie, etc.).
    """
    TYPE_CHOICES = [
        ('conge_annuel',    'Congé annuel'),
        ('conge_maladie',   'Congé maladie'),
        ('conge_maternite', 'Congé maternité'),
        ('absence_justifiee',   'Absence justifiée'),
        ('absence_injustifiee', 'Absence injustifiée'),
        ('mission',         'Mission'),
        ('formation',       'Formation'),
        ('autre',           'Autre'),
    ]

    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('approuvee',  'Approuvée'),
        ('refusee',    'Refusée'),
    ]

    personnel   = models.ForeignKey(
        Personnel, on_delete=models.CASCADE,
        related_name='absences', verbose_name="Personnel"
    )
    type_absence = models.CharField(max_length=25, choices=TYPE_CHOICES, default='conge_annuel')
    statut       = models.CharField(max_length=15, choices=STATUT_CHOICES, default='en_attente')
    date_debut   = models.DateField(verbose_name="Date de début")
    date_fin     = models.DateField(verbose_name="Date de fin")
    motif        = models.TextField(blank=True, verbose_name="Motif")
    justificatif = models.FileField(
        upload_to='absences/', blank=True, null=True,
        verbose_name="Justificatif"
    )
    approuve_par = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='absences_approuvees',
        verbose_name="Approuvé par"
    )

    class Meta:
        verbose_name = "Absence"
        verbose_name_plural = "Absences du personnel"
        ordering = ['-date_debut']

    def __str__(self):
        return f"{self.personnel.nom_complet} — {self.get_type_absence_display()} ({self.date_debut} → {self.date_fin})"

    @property
    def duree_jours(self):
        """Durée de l'absence en jours."""
        return (self.date_fin - self.date_debut).days + 1


class FichePaie(TenantModel):
    """
    Fiche de paie mensuelle pour un membre du personnel.
    """
    personnel       = models.ForeignKey(
        Personnel, on_delete=models.CASCADE,
        related_name='fiches_paie', verbose_name="Personnel"
    )
    contrat         = models.ForeignKey(
        Contrat, on_delete=models.PROTECT,
        related_name='fiches_paie', verbose_name="Contrat"
    )
    mois            = models.PositiveIntegerField(
        verbose_name="Mois (1-12)",
        help_text="Numéro du mois (1=Janvier, 12=Décembre)"
    )
    annee           = models.PositiveIntegerField(verbose_name="Année")

    # Montants
    salaire_base    = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Salaire de base")
    primes          = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Primes")
    indemnites      = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Indemnités")
    heures_sup      = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Heures supplémentaires")
    retenues        = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Retenues")
    cotisations     = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Cotisations sociales (CNPS)"
    )

    # Calculs
    net_a_payer     = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Net à payer")

    # État
    is_paid         = models.BooleanField(default=False, verbose_name="Payée")
    paid_at         = models.DateTimeField(null=True, blank=True, verbose_name="Date de paiement")
    payment_method  = models.CharField(
        max_length=20, blank=True,
        choices=[
            ('cash',         'Espèces'),
            ('mobile_money', 'Mobile Money'),
            ('virement',     'Virement bancaire'),
            ('cheque',       'Chèque'),
        ],
        verbose_name="Mode de paiement"
    )
    notes           = models.TextField(blank=True, verbose_name="Observations")

    class Meta:
        verbose_name = "Fiche de paie"
        verbose_name_plural = "Fiches de paie"
        ordering = ['-annee', '-mois']
        unique_together = [('school', 'personnel', 'mois', 'annee')]

    def __str__(self):
        return f"{self.personnel.nom_complet} — {self.mois:02d}/{self.annee}"

    def save(self, *args, **kwargs):
        """Calcule automatiquement le net à payer si non fourni."""
        if not self.net_a_payer:
            self.net_a_payer = (
                self.salaire_base + self.primes + self.indemnites
                + self.heures_sup - self.retenues - self.cotisations
            )
        super().save(*args, **kwargs)

    @property
    def brut(self):
        """Salaire brut (base + primes + indemnités + heures sup)."""
        return self.salaire_base + self.primes + self.indemnites + self.heures_sup

    @property
    def total_deductions(self):
        """Total des déductions (retenues + cotisations)."""
        return self.retenues + self.cotisations


class HeureEnseignee(TenantModel):
    """
    Séance d'enseignement matérialisée pour un jour donné.
    Générée depuis l'EDT ou saisie manuellement, puis confirmée par l'enseignant.
    Le taux applicable est celui de la Matiere (classe) au moment de la paie.
    """
    STATUT_PLANIFIEE = 'planifiee'
    STATUT_CONFIRMEE = 'confirmee'
    STATUT_ANNULEE = 'annulee'
    STATUT_AJUSTEE = 'ajustee'
    STATUT_CHOICES = [
        (STATUT_PLANIFIEE, 'Planifiée'),
        (STATUT_CONFIRMEE, 'Confirmée'),
        (STATUT_ANNULEE, 'Annulée'),
        (STATUT_AJUSTEE, 'Ajustée'),
    ]
    SOURCE_EDT = 'edt'
    SOURCE_MANUEL = 'manuel'
    SOURCE_CHOICES = [
        (SOURCE_EDT, 'Emploi du temps'),
        (SOURCE_MANUEL, 'Saisie manuelle'),
    ]

    enseignant = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.CASCADE,
        related_name='heures_enseignees', verbose_name="Enseignant",
    )
    matiere = models.ForeignKey(
        'students.Matiere', on_delete=models.PROTECT,
        related_name='heures_enseignees', verbose_name="Matière",
    )
    date = models.DateField(verbose_name="Date")
    heure_debut = models.TimeField(verbose_name="Heure de début")
    heure_fin = models.TimeField(verbose_name="Heure de fin")
    duree_heures = models.DecimalField(
        max_digits=6, decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Durée (heures)",
    )
    statut = models.CharField(
        max_length=15, choices=STATUT_CHOICES, default=STATUT_PLANIFIEE,
    )
    source = models.CharField(
        max_length=10, choices=SOURCE_CHOICES, default=SOURCE_EDT,
    )
    confirme_par = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='heures_confirmees',
        verbose_name="Confirmé par",
    )
    confirme_le = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Heure enseignée"
        verbose_name_plural = "Heures enseignées"
        ordering = ['-date', 'heure_debut']
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'enseignant', 'matiere', 'date', 'heure_debut'],
                name='hr_heureenseignee_uniq_slot',
            ),
        ]
        indexes = [
            models.Index(fields=['school', 'enseignant', 'date']),
            models.Index(fields=['school', 'statut', 'date']),
        ]

    def __str__(self):
        return (
            f"{self.enseignant_id} — {self.matiere_id} — "
            f"{self.date} {self.heure_debut}-{self.heure_fin} ({self.duree_heures}h)"
        )

    def recalculer_duree(self):
        from datetime import datetime, date as date_cls
        start = datetime.combine(date_cls.min, self.heure_debut)
        end = datetime.combine(date_cls.min, self.heure_fin)
        minutes = (end - start).total_seconds() / 60.0
        from decimal import Decimal
        self.duree_heures = Decimal(str(round(minutes / 60.0, 2)))
        return self.duree_heures


class LignePaieHoraire(TenantModel):
    """Ligne de détail d'une fiche de paie en mode horaire (par matière-classe)."""
    fiche = models.ForeignKey(
        FichePaie, on_delete=models.CASCADE,
        related_name='lignes_horaires', verbose_name="Fiche de paie",
    )
    matiere = models.ForeignKey(
        'students.Matiere', on_delete=models.PROTECT,
        related_name='lignes_paie', verbose_name="Matière",
    )
    classe = models.ForeignKey(
        'students.Classe', on_delete=models.PROTECT,
        related_name='lignes_paie', verbose_name="Classe",
    )
    heures = models.DecimalField(
        max_digits=8, decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Heures",
    )
    taux_horaire = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Taux horaire (FCFA)",
    )
    montant = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Montant (FCFA)",
    )

    class Meta:
        verbose_name = "Ligne de paie horaire"
        verbose_name_plural = "Lignes de paie horaire"
        ordering = ['classe__nom', 'matiere__nom']

    def __str__(self):
        return f"{self.matiere} — {self.heures}h × {self.taux_horaire} = {self.montant}"

    def save(self, *args, **kwargs):
        self.montant = (self.heures or 0) * (self.taux_horaire or 0)
        super().save(*args, **kwargs)
