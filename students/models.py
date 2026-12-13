"""
EduCore – Modèles Students complets (étape 5b)
"""
import uuid
from decimal import Decimal
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from core.models import TenantModel


class CatalogLevel(models.Model):
    """Niveau du catalogue plateforme (non multi-tenant)."""
    SYSTEM_CHOICES = [('fr', 'Francophone'), ('en', 'Anglophone')]
    CYCLE_CHOICES = [('first', 'Premier cycle'), ('second', 'Second cycle')]
    TRACK_CHOICES = [
        ('general', 'Général'),
        ('technical_cap', 'Technique CAP'),
        ('technical_second', 'Technique 2nd cycle'),
    ]
    GROUP_MODE_CHOICES = [
        ('none', 'Aucun'),
        ('m1_m5', 'M1–M5'),
        ('abc', 'A/B/C'),
        ('form4', 'Form 4 (mode école)'),
    ]
    VARIANT_MODE_CHOICES = [
        ('none', 'Aucune'),
        ('required', 'Variante obligatoire'),
    ]

    code = models.SlugField(max_length=40, unique=True)
    system = models.CharField(max_length=5, choices=SYSTEM_CHOICES)
    cycle = models.CharField(max_length=10, choices=CYCLE_CHOICES)
    track = models.CharField(max_length=20, choices=TRACK_CHOICES, default='general')
    label = models.CharField(max_length=80)
    label_en = models.CharField(max_length=80, blank=True, default='')
    ordre = models.PositiveIntegerField(default=0)
    group_mode = models.CharField(max_length=10, choices=GROUP_MODE_CHOICES, default='none')
    variant_mode = models.CharField(max_length=10, choices=VARIANT_MODE_CHOICES, default='none')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Niveau catalogue"
        verbose_name_plural = "Niveaux catalogue"
        ordering = ['ordre', 'code']

    def __str__(self):
        return f"{self.system.upper()} · {self.label}"


class CatalogVariant(models.Model):
    """Variante / série / spécialité rattachée à un niveau catalogue."""
    level = models.ForeignKey(CatalogLevel, on_delete=models.CASCADE, related_name='variants')
    code = models.CharField(max_length=20)
    label = models.CharField(max_length=120)
    bloc = models.CharField(max_length=40, blank=True)
    ordre = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Variante catalogue"
        ordering = ['level__ordre', 'ordre', 'code']
        unique_together = [('level', 'code')]

    def __str__(self):
        return f"{self.level.code}:{self.code}"


class Niveau(TenantModel):
    nom   = models.CharField(max_length=50)
    ordre = models.PositiveIntegerField(default=0)
    catalog_level = models.ForeignKey(
        CatalogLevel, on_delete=models.SET_NULL, null=True, blank=True, related_name='niveaux',
    )
    class Meta:
        verbose_name = "Niveau"
        ordering = ['ordre']
        unique_together = [('school', 'nom')]
    def __str__(self): return self.nom


class Serie(TenantModel):
    nom         = models.CharField(max_length=50)
    description = models.CharField(max_length=200, blank=True)
    niveau      = models.ForeignKey(Niveau, on_delete=models.CASCADE, related_name='series')
    catalog_variant = models.ForeignKey(
        CatalogVariant, on_delete=models.SET_NULL, null=True, blank=True, related_name='series',
    )
    class Meta:
        verbose_name = "Série"
        unique_together = [('school', 'nom', 'niveau')]
    def __str__(self): return f"{self.niveau.nom} — {self.nom}"


class Classe(TenantModel):
    nom          = models.CharField(max_length=50)
    niveau       = models.ForeignKey(Niveau, on_delete=models.PROTECT, related_name='classes')
    serie        = models.ForeignKey(Serie, on_delete=models.SET_NULL, null=True, blank=True, related_name='classes')
    section      = models.CharField(max_length=10, blank=True)
    catalog_level = models.ForeignKey(
        CatalogLevel, on_delete=models.SET_NULL, null=True, blank=True, related_name='classes',
    )
    catalog_variant = models.ForeignKey(
        CatalogVariant, on_delete=models.SET_NULL, null=True, blank=True, related_name='classes',
    )
    group_code = models.CharField(max_length=10, blank=True)
    annee_scolaire = models.CharField(max_length=9, blank=True, default='')
    titulaire    = models.ForeignKey('accounts.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='classes_titulaire')
    effectif_max = models.PositiveIntegerField(default=60)
    is_active    = models.BooleanField(default=True)
    class Meta:
        verbose_name = "Classe"
        ordering = ['niveau__ordre', 'nom']
        unique_together = [('school', 'nom')]
        indexes = [
            # Rentrée / promotion : classes d'une année scolaire
            models.Index(fields=['school', 'annee_scolaire', 'is_active']),
        ]
    def __str__(self): return self.nom
    @property
    def effectif_actuel(self): return self.students.filter(is_active=True).count()

    def is_at_capacity(self, exclude_student_id=None):
        qs = self.students.filter(is_active=True)
        if exclude_student_id:
            qs = qs.exclude(pk=exclude_student_id)
        return qs.count() >= self.effectif_max


class SchoolClassOffer(TenantModel):
    """Offre de classe cochée par l'école pour une année scolaire."""
    annee_scolaire = models.CharField(max_length=9)
    catalog_level = models.ForeignKey(CatalogLevel, on_delete=models.CASCADE, related_name='offers')
    catalog_variant = models.ForeignKey(
        CatalogVariant, on_delete=models.CASCADE, null=True, blank=True, related_name='offers',
    )
    group_code = models.CharField(max_length=10, blank=True, default='')
    is_active = models.BooleanField(default=True)
    classe = models.OneToOneField(
        Classe, on_delete=models.SET_NULL, null=True, blank=True, related_name='offer',
    )

    class Meta:
        verbose_name = "Offre de classe"
        ordering = ['catalog_level__ordre', 'catalog_variant__ordre', 'group_code']
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'annee_scolaire', 'catalog_level', 'catalog_variant', 'group_code'],
                name='uniq_school_class_offer',
                nulls_distinct=False,
            ),
        ]

    def __str__(self):
        parts = [self.catalog_level.label]
        if self.catalog_variant_id:
            parts.append(self.catalog_variant.code)
        if self.group_code:
            parts.append(self.group_code)
        return f"{self.school_id}: {' '.join(parts)}"


class CatalogSubject(models.Model):
    """Matière du catalogue plateforme."""
    SYSTEM_CHOICES = [('fr', 'Francophone'), ('en', 'Anglophone'), ('both', 'Les deux')]
    code = models.SlugField(max_length=40, unique=True)
    label = models.CharField(max_length=120)
    label_en = models.CharField(max_length=120, blank=True, default='')
    system = models.CharField(max_length=10, choices=SYSTEM_CHOICES, default='fr')
    category = models.CharField(max_length=40, blank=True, default='')
    ordre = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Matière catalogue"
        ordering = ['ordre', 'code']

    def __str__(self):
        return f"{self.code} — {self.label}"

    def localized_label(self, lang='fr'):
        if lang and str(lang).startswith('en') and self.label_en:
            return self.label_en
        return self.label


class CatalogSubjectBinding(models.Model):
    """Rattache une matière catalogue à des niveaux / variantes."""
    subject = models.ForeignKey(CatalogSubject, on_delete=models.CASCADE, related_name='bindings')
    level_codes = models.JSONField(default=list, blank=True)
    variant_codes = models.JSONField(default=list, blank=True,
                                     help_text="Vide = toutes les variantes du niveau")
    default_coefficient = models.DecimalField(max_digits=4, decimal_places=2, default=1)
    is_core = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Liaison matière catalogue"
        ordering = ['subject__ordre', 'id']

    def __str__(self):
        return f"{self.subject.code} → {self.level_codes}"


class SchoolSubjectOffer(TenantModel):
    """Matières cochées par l'école."""
    catalog_subject = models.ForeignKey(
        CatalogSubject, on_delete=models.CASCADE, related_name='school_offers',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Offre de matière"
        unique_together = [('school', 'catalog_subject')]

    def __str__(self):
        return f"{self.school_id}:{self.catalog_subject.code}"


class Matiere(TenantModel):
    nom         = models.CharField(max_length=100)
    code        = models.CharField(max_length=20, blank=True)
    coefficient = models.DecimalField(
        max_digits=4, decimal_places=2, default=1,
        validators=[MinValueValidator(Decimal('1')), MaxValueValidator(Decimal('10'))],
        verbose_name="Coefficient (1–10)",
    )
    taux_horaire = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name="Coût à l'heure (FCFA)",
        help_text="Tarif horaire pour cette matière dans cette classe (paie collège/privé).",
    )
    classe      = models.ForeignKey(Classe, on_delete=models.CASCADE, related_name='matieres')
    catalog_subject = models.ForeignKey(
        CatalogSubject, on_delete=models.SET_NULL, null=True, blank=True, related_name='matieres',
    )
    # Compat / titulaire principal (1er enseignant) — préférer `enseignants` (M2M)
    enseignant  = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='matieres_enseignees',
    )
    enseignants = models.ManyToManyField(
        'accounts.CustomUser', blank=True, related_name='matieres_assignees',
    )
    is_active   = models.BooleanField(default=True)
    class Meta:
        verbose_name = "Matière"
        ordering = ['nom']
        unique_together = [('school', 'classe', 'nom')]
    def __str__(self): return f"{self.nom} ({self.classe.nom}) — coef {self.coefficient}"

    def sync_primary_enseignant(self):
        """Aligne le FK legacy `enseignant` sur le premier du M2M."""
        primary = self.enseignants.order_by('id').first()
        primary_id = primary.id if primary else None
        if self.enseignant_id != primary_id:
            self.enseignant_id = primary_id
            self.save(update_fields=['enseignant', 'updated_at'])

    def set_enseignants(self, users):
        self.enseignants.set(users)
        self.sync_primary_enseignant()

    def add_enseignant(self, user):
        self.enseignants.add(user)
        self.sync_primary_enseignant()

    def remove_enseignant(self, user):
        self.enseignants.remove(user)
        self.sync_primary_enseignant()


class Student(TenantModel):
    SEXE_CHOICES = [('M', 'Masculin'), ('F', 'Féminin')]
    STATUS_CHOICES = [('active','Actif'),('inactive','Inactif'),('transferred','Transféré'),('graduated','Diplômé')]
    SYSTEM_CHOICES = [('fr', 'Francophone'), ('en', 'Anglophone')]
    TRACK_CHOICES = [('general', 'Général'), ('technical', 'Technique')]
    matricule        = models.CharField(max_length=50)
    nom              = models.CharField(max_length=100)
    prenom           = models.CharField(max_length=100)
    sexe             = models.CharField(max_length=1, choices=SEXE_CHOICES, default='M')
    date_naissance   = models.DateField(null=True, blank=True)
    lieu_naissance   = models.CharField(max_length=100, blank=True)
    nationalite      = models.CharField(max_length=50, blank=True, default='Camerounaise')
    photo            = models.ImageField(upload_to='students/', blank=True, null=True)
    education_system = models.CharField(max_length=5, choices=SYSTEM_CHOICES, blank=True, default='')
    track            = models.CharField(max_length=20, choices=TRACK_CHOICES, blank=True, default='')
    is_redoublant    = models.BooleanField(default=False)
    classe           = models.ForeignKey(Classe, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    annee_scolaire   = models.CharField(max_length=9, default='2025-2026')
    date_inscription = models.DateField(auto_now_add=True)
    status           = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    is_active        = models.BooleanField(default=True)
    champs_custom    = models.JSONField(default=dict, blank=True)
    nom_parent       = models.CharField(max_length=200, blank=True)
    phone_parent     = models.CharField(max_length=20, blank=True)
    email_parent     = models.EmailField(blank=True)
    profession_parent = models.CharField(max_length=100, blank=True)
    user = models.OneToOneField(
        'accounts.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_profile',
        verbose_name="Compte portail élève",
    )
    class Meta:
        verbose_name = "Élève"
        verbose_name_plural = "Élèves"
        ordering = ['nom', 'prenom']
        unique_together = [('school', 'matricule')]
        indexes = [
            # Listes par classe + filtres actifs (effectifs, filtres paiement)
            models.Index(fields=['school', 'classe', 'is_active']),
            models.Index(fields=['school', 'is_active', 'status']),
        ]
    def __str__(self): return f"{self.nom} {self.prenom} ({self.matricule})"
    @property
    def nom_complet(self): return f"{self.nom} {self.prenom}"
    @property
    def solde(self):
        from django.db.models import Sum
        try:
            from finances.models import Transaction
            total = (
                Transaction.objects.for_school(self.school)
                .confirmed_payments()
                .filter(student=self)
                .aggregate(total=Sum('amount'))['total'] or 0
            )
            return total
        except: return 0


class ParentAccess(TenantModel):
    """Lien parent ↔ élève pour le portail (lecture seule)."""
    user = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='parent_accesses',
        verbose_name="Compte parent",
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='parent_accesses',
        verbose_name="Élève",
    )

    class Meta:
        verbose_name = "Accès parent portail"
        verbose_name_plural = "Accès parents portail"
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'student', 'school'],
                name='students_parentaccess_user_student_school_uniq',
            ),
        ]

    def __str__(self):
        return f"{self.user.username} → {self.student.nom_complet}"


class PeriodeEvaluation(TenantModel):
    TYPE_CHOICES = [('trimestre','Trimestre'),('sequence','Séquence'),('annuel','Annuel')]
    nom            = models.CharField(max_length=50)
    type_periode   = models.CharField(max_length=20, choices=TYPE_CHOICES, default='trimestre')
    numero         = models.PositiveIntegerField()
    annee_scolaire = models.CharField(max_length=9, default='2025-2026')
    date_debut     = models.DateField(null=True, blank=True)
    date_fin       = models.DateField(null=True, blank=True)
    is_active      = models.BooleanField(default=True)
    is_closed      = models.BooleanField(default=False)
    class Meta:
        verbose_name = "Période d'évaluation"
        ordering = ['numero']
        unique_together = [('school', 'annee_scolaire', 'type_periode', 'numero')]
    def __str__(self): return f"{self.nom} ({self.annee_scolaire})"


class Note(TenantModel):
    student      = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='notes')
    matiere      = models.ForeignKey(Matiere, on_delete=models.CASCADE, related_name='notes')
    periode      = models.ForeignKey(PeriodeEvaluation, on_delete=models.CASCADE, related_name='notes')
    note         = models.DecimalField(max_digits=5, decimal_places=2)
    note_max     = models.DecimalField(max_digits=5, decimal_places=2, default=20)
    appreciation = models.CharField(max_length=200, blank=True)
    saisie_par   = models.ForeignKey('accounts.CustomUser', on_delete=models.PROTECT, related_name='notes_saisies')
    class Meta:
        verbose_name = "Note"
        unique_together = [('school', 'student', 'matiere', 'periode')]
        ordering = ['matiere__nom']
    def __str__(self): return f"{self.student.nom_complet} — {self.matiere.nom} : {self.note}/20"
    @property
    def note_sur_20(self):
        if self.note_max != 20:
            return round(float(self.note) * 20 / float(self.note_max), 2)
        return float(self.note)
    @property
    def note_ponderee(self):
        return round(self.note_sur_20 * float(self.matiere.coefficient), 2)


def appreciation_for_moyenne(moyenne) -> str:
    """
    Échelle d'appréciation scolaire : Minable → Excellent (sur 20).
    Utilisée pour la mention du bulletin et les appréciations par matière.
    """
    if moyenne is None:
        return ''
    m = float(moyenne)
    if m >= 18:
        return 'Excellent'
    if m >= 16:
        return 'Très Bien'
    if m >= 14:
        return 'Bien'
    if m >= 12:
        return 'Assez Bien'
    if m >= 10:
        return 'Passable'
    if m >= 8:
        return 'Médiocre'
    if m >= 5:
        return 'Faible'
    if m >= 2:
        return 'Insuffisant'
    return 'Minable'


class Bulletin(TenantModel):
    uuid                  = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    student               = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='bulletins')
    periode               = models.ForeignKey(PeriodeEvaluation, on_delete=models.CASCADE, related_name='bulletins')
    classe                = models.ForeignKey(Classe, on_delete=models.PROTECT)
    moyenne_generale      = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang                  = models.PositiveIntegerField(null=True, blank=True)
    effectif_classe       = models.PositiveIntegerField(null=True, blank=True)
    mention               = models.CharField(max_length=50, blank=True)
    appreciation_generale = models.TextField(blank=True)
    absences_justifiees   = models.PositiveIntegerField(default=0)
    absences_injustifiees = models.PositiveIntegerField(default=0)
    retards               = models.PositiveIntegerField(default=0)
    DECISION_ADMIS = 'admis'
    DECISION_REDOUBLE = 'redouble'
    DECISION_CHOICES = [
        (DECISION_ADMIS, 'Admis'),
        (DECISION_REDOUBLE, 'Redouble'),
        ('', '—'),
    ]
    decision = models.CharField(
        max_length=10,
        choices=DECISION_CHOICES,
        blank=True,
        default='',
        verbose_name="Décision (annuel)",
        help_text="Renseigné uniquement pour les bulletins de type annuel.",
    )
    signe_par             = models.ForeignKey('accounts.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='bulletins_signes')
    signature_date        = models.DateTimeField(null=True, blank=True)
    signature_hash        = models.CharField(max_length=64, blank=True)
    pdf_path              = models.CharField(max_length=500, blank=True)
    generated_at          = models.DateTimeField(null=True, blank=True)
    class Meta:
        verbose_name = "Bulletin"
        unique_together = [('school', 'student', 'periode')]
        ordering = ['-periode__numero']
    def __str__(self): return f"Bulletin {self.student.nom_complet} — {self.periode.nom}"

    def get_mention(self, moyenne):
        """Appréciation générale : Minable → Excellent (sur 20)."""
        return appreciation_for_moyenne(moyenne)

    def calculer_moyenne(self):
        from students.bulletin_averages import calculer_moyenne_bulletin
        return calculer_moyenne_bulletin(self)


class HonorRollAward(TenantModel):
    """
    Certificat de tableau d'honneur — félicitation d'un élève méritant.
    Critères d'éligibilité (par classe / période) :
      - top_n : les N premiers (rang)
      - min_average : moyenne générale ≥ seuil (défaut 12)
    Le motif (reason) est saisi librement par l'école.
    """
    CRITERION_TOP_N = 'top_n'
    CRITERION_MIN_AVERAGE = 'min_average'
    CRITERION_CHOICES = [
        (CRITERION_TOP_N, 'Top N de la classe'),
        (CRITERION_MIN_AVERAGE, 'Moyenne minimale'),
    ]

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name='honor_roll_awards',
    )
    classe = models.ForeignKey(Classe, on_delete=models.PROTECT, related_name='honor_roll_awards')
    periode = models.ForeignKey(
        PeriodeEvaluation, on_delete=models.CASCADE, related_name='honor_roll_awards',
    )
    bulletin = models.ForeignKey(
        Bulletin, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='honor_roll_awards',
    )
    criterion = models.CharField(max_length=20, choices=CRITERION_CHOICES)
    criterion_top_n = models.PositiveIntegerField(default=5)
    criterion_min_average = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('12.00'),
    )
    reason = models.TextField(
        verbose_name="Motif / raison",
        help_text="Texte libre saisi par l'école pour motiver le tableau d'honneur",
    )
    moyenne = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang = models.PositiveIntegerField(null=True, blank=True)
    effectif_classe = models.PositiveIntegerField(null=True, blank=True)
    mention = models.CharField(max_length=50, blank=True)
    issued_by = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='honor_roll_issued',
    )
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tableau d'honneur"
        verbose_name_plural = "Tableaux d'honneur"
        ordering = ['-issued_at']
        unique_together = [('school', 'student', 'periode')]
        indexes = [
            models.Index(fields=['school', 'classe', 'periode']),
        ]

    def __str__(self):
        return f"Honneur {self.student} — {self.periode} ({self.criterion})"
