"""
Gescole – Modèles Students complets (étape 5b)
"""
import uuid
from django.db import models
from core.models import TenantModel


class Niveau(TenantModel):
    nom   = models.CharField(max_length=50)
    ordre = models.PositiveIntegerField(default=0)
    class Meta:
        verbose_name = "Niveau"
        ordering = ['ordre']
        unique_together = [('school', 'nom')]
    def __str__(self): return self.nom


class Serie(TenantModel):
    nom         = models.CharField(max_length=50)
    description = models.CharField(max_length=200, blank=True)
    niveau      = models.ForeignKey(Niveau, on_delete=models.CASCADE, related_name='series')
    class Meta:
        verbose_name = "Série"
        unique_together = [('school', 'nom', 'niveau')]
    def __str__(self): return f"{self.niveau.nom} — {self.nom}"


class Classe(TenantModel):
    nom          = models.CharField(max_length=50)
    niveau       = models.ForeignKey(Niveau, on_delete=models.PROTECT, related_name='classes')
    serie        = models.ForeignKey(Serie, on_delete=models.SET_NULL, null=True, blank=True, related_name='classes')
    section      = models.CharField(max_length=10, blank=True)
    titulaire    = models.ForeignKey('accounts.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='classes_titulaire')
    effectif_max = models.PositiveIntegerField(default=60)
    is_active    = models.BooleanField(default=True)
    class Meta:
        verbose_name = "Classe"
        ordering = ['niveau__ordre', 'nom']
        unique_together = [('school', 'nom')]
    def __str__(self): return self.nom
    @property
    def effectif_actuel(self): return self.students.filter(is_active=True).count()


class Matiere(TenantModel):
    nom         = models.CharField(max_length=100)
    code        = models.CharField(max_length=20, blank=True)
    coefficient = models.DecimalField(max_digits=4, decimal_places=2, default=1)
    classe      = models.ForeignKey(Classe, on_delete=models.CASCADE, related_name='matieres')
    enseignant  = models.ForeignKey('accounts.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='matieres_enseignees')
    is_active   = models.BooleanField(default=True)
    class Meta:
        verbose_name = "Matière"
        ordering = ['nom']
        unique_together = [('school', 'classe', 'nom')]
    def __str__(self): return f"{self.nom} ({self.classe.nom}) — coef {self.coefficient}"


class Student(TenantModel):
    SEXE_CHOICES = [('M', 'Masculin'), ('F', 'Féminin')]
    STATUS_CHOICES = [('active','Actif'),('inactive','Inactif'),('transferred','Transféré'),('graduated','Diplômé')]
    matricule        = models.CharField(max_length=50)
    nom              = models.CharField(max_length=100)
    prenom           = models.CharField(max_length=100)
    sexe             = models.CharField(max_length=1, choices=SEXE_CHOICES, default='M')
    date_naissance   = models.DateField(null=True, blank=True)
    lieu_naissance   = models.CharField(max_length=100, blank=True)
    nationalite      = models.CharField(max_length=50, blank=True, default='Camerounaise')
    photo            = models.ImageField(upload_to='students/', blank=True, null=True)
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
    class Meta:
        verbose_name = "Élève"
        verbose_name_plural = "Élèves"
        ordering = ['nom', 'prenom']
        unique_together = [('school', 'matricule')]
    def __str__(self): return f"{self.nom} {self.prenom} ({self.matricule})"
    @property
    def nom_complet(self): return f"{self.nom} {self.prenom}"
    @property
    def solde(self):
        from django.db.models import Sum
        try:
            from finances.models import Transaction
            total = Transaction.objects.for_school(self.school).filter(student=self, status='confirmed').aggregate(total=Sum('amount'))['total'] or 0
            return total
        except: return 0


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
        if moyenne >= 16: return "Très Bien"
        if moyenne >= 14: return "Bien"
        if moyenne >= 12: return "Assez Bien"
        if moyenne >= 10: return "Passable"
        return "Insuffisant"

    def calculer_moyenne(self):
        notes = Note.objects.for_school(self.school).filter(student=self.student, periode=self.periode).select_related('matiere')
        if not notes.exists(): return None
        total_pond = sum(n.note_ponderee for n in notes)
        total_coef = sum(float(n.matiere.coefficient) for n in notes)
        if total_coef == 0: return None
        moyenne = round(total_pond / total_coef, 2)
        self.moyenne_generale = moyenne
        self.mention = self.get_mention(moyenne)
        self.save(update_fields=['moyenne_generale', 'mention'])
        return moyenne
