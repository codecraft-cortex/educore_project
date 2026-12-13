"""
EduCore – Modèles School, Subscription, Parrainage
Politique tarifaire Cameroun (XAF) — janvier 2027
"""
import random
import string
from datetime import timedelta
from decimal import Decimal
from django.db import models
from django.utils import timezone

from .pricing import (
    BONUS_FREE_MONTHS as WELCOME_BONUS_MONTHS,
    CLASSIC_MONTHLY_REF,
    CLASSIC_PRICES,
    PLAN_CLASSIC,
    PLAN_LOYALTY,
    PLAN_SANDBOX,
    REFERRAL_ANNUAL_PRICE,
    SANDBOX_PRICE,
    add_months,
    classic_grid,
    get_plan_amount,
    normalize_duration,
    resolve_plan_alias,
)


def generate_referral_code():
    """Génère un code de parrainage unique de 8 caractères alphanumériques."""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=8))


class School(models.Model):
    name         = models.CharField(max_length=255, verbose_name="Nom de l'école")
    subdomain    = models.SlugField(unique=True, verbose_name="Sous-domaine")
    is_active    = models.BooleanField(default=True, verbose_name="Active")
    deleted_at   = models.DateTimeField(
        null=True, blank=True,
        verbose_name="Supprimée le",
        help_text="Soft-delete : école marquée comme supprimée (distinct de suspendue).",
    )
    address      = models.TextField(blank=True)
    city         = models.CharField(max_length=100, blank=True)
    country      = models.CharField(max_length=100, blank=True, verbose_name="Pays")
    phone        = models.CharField(max_length=20, blank=True)
    email        = models.EmailField(blank=True)
    logo         = models.ImageField(
        upload_to='logos/%Y/%m/',
        blank=True,
        null=True,
        verbose_name="Logo (documents officiels)",
        help_text="PNG transparent généré à l'upload (JPG/WebP/HEIC convertis).",
    )
    theme_color  = models.CharField(
        max_length=7,
        default='#1B4FD8',
        verbose_name="Couleur principale (Hex)",
    )
    theme_color_secondary = models.CharField(
        max_length=7,
        default='#10B981',
        verbose_name="Couleur secondaire (Hex)",
        help_text="Deuxième couleur de la charte école (accents, dégradés).",
    )
    motto = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Devise / slogan",
        help_text="Affiché sur les documents officiels (tableau d'honneur, etc.).",
    )
    HONOR_ROLL_TEMPLATE_CHOICES = [
        ('prestige_royal', 'Prestige Royal (Cadre orné & sceau officiel)'),
        ('moderne_geometrique', 'Moderne Épure (Lignes géométriques Art Déco)'),
        ('academique_classique', 'Académique Classique (Style diplôme d\'excellence)'),
        ('excellence_or', 'Excellence Or (Triple filet doré & rosaces)'),
    ]
    honor_roll_template = models.CharField(
        max_length=32,
        choices=HONOR_ROLL_TEMPLATE_CHOICES,
        default='prestige_royal',
        blank=True,
        verbose_name="Modèle du tableau d'honneur",
        help_text="Style graphique du certificat PDF imprimé.",
    )
    honor_roll_seal = models.CharField(
        max_length=32,
        default='gold_seal',
        blank=True,
        verbose_name="Sceau officiel tableau d'honneur",
    )
    current_year = models.CharField(max_length=9, default='2025-2026')
    has_used_trial = models.BooleanField(
        default=False,
        verbose_name="A déjà bénéficié des 2 mois offerts",
        help_text="True après la première souscription (bonus bienvenue consommé).",
    )

    EDUCATION_SYSTEM_CHOICES = [
        ('fr', 'Francophone'),
        ('en', 'Anglophone'),
        ('bilingual', 'Bilingue'),
    ]
    FORM4_MODE_CHOICES = [
        ('', 'Non configuré'),
        ('groups', 'Form 4 par groupes A/B/C'),
        ('stream', 'Form 4 Arts / Science'),
    ]
    education_system = models.CharField(
        max_length=20,
        choices=EDUCATION_SYSTEM_CHOICES,
        blank=True,
        default='',
        verbose_name="Système éducatif",
    )
    form4_mode = models.CharField(
        max_length=10,
        choices=FORM4_MODE_CHOICES,
        blank=True,
        default='',
        verbose_name="Mode Form 4",
    )

    # Style de nommage des groupes parallèles (6ème M1 / 6ème A / 6ème 1)
    CLASS_GROUP_NAMING_MIXED = 'mixed'
    CLASS_GROUP_NAMING_LETTERS = 'letters'
    CLASS_GROUP_NAMING_NUMBERS = 'numbers'
    CLASS_GROUP_NAMING_CHOICES = [
        (CLASS_GROUP_NAMING_MIXED, 'Lettres + chiffres (ex. 6ème M1)'),
        (CLASS_GROUP_NAMING_LETTERS, 'Lettres uniquement (ex. 6ème A)'),
        (CLASS_GROUP_NAMING_NUMBERS, 'Chiffres uniquement (ex. 6ème 1)'),
    ]
    class_group_naming = models.CharField(
        max_length=10,
        choices=CLASS_GROUP_NAMING_CHOICES,
        default=CLASS_GROUP_NAMING_MIXED,
        verbose_name="Style de nommage des groupes",
        help_text=(
            "Définit comment les classes parallèles d'un même niveau sont "
            "numérotées : 6ème M1 (mixte par défaut), 6ème A (lettres) ou "
            "6ème 1 (chiffres, sans limite)."
        ),
    )

    MODE_PAIE_FIXE = 'fixe'
    MODE_PAIE_HORAIRE = 'horaire'
    MODE_PAIE_CHOICES = [
        (MODE_PAIE_FIXE, 'Salaire fixe (lycée public)'),
        (MODE_PAIE_HORAIRE, 'Paie horaire (collège / privé)'),
    ]
    mode_paie = models.CharField(
        max_length=10,
        choices=MODE_PAIE_CHOICES,
        default=MODE_PAIE_FIXE,
        verbose_name="Mode de paie des enseignants",
        help_text="Fixe = salaire mensuel contrat. Horaire = heures confirmées × taux/heure matière-classe.",
    )

    MODE_BULLETIN_SEQUENTIEL = 'sequentiel'
    MODE_BULLETIN_TRIMESTRIEL = 'trimestriel'
    MODE_BULLETIN_CHOICES = [
        (MODE_BULLETIN_SEQUENTIEL, 'Séquentiel (S1–S6 + Annuel)'),
        (MODE_BULLETIN_TRIMESTRIEL, 'Trimestriel hybride (S1, T1, S3, T2, S5, Annuel)'),
    ]
    mode_bulletin = models.CharField(
        max_length=12,
        choices=MODE_BULLETIN_CHOICES,
        default=MODE_BULLETIN_TRIMESTRIEL,
        verbose_name="Mode bulletin",
        help_text=(
            "Séquentiel : bulletins remis pour chaque séquence + annuel. "
            "Trimestriel : S1, T1, S3, T2, S5 et annuel (pas de bulletin autonome S2/S4/S6)."
        ),
    )
    seuil_admission = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('10.00'),
        verbose_name="Seuil d'admission",
        help_text="Moyenne annuelle minimale pour la décision « admis ».",
    )

    # Parrainage
    referral_code    = models.CharField(
        max_length=8, unique=True, blank=True,
        verbose_name="Code de parrainage"
    )
    referred_by      = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='referrals',
        verbose_name="Parrainée par"
    )
    referral_count   = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre d'écoles parrainées"
    )
    has_referral_bonus = models.BooleanField(
        default=False,
        verbose_name="Bonus parrainage débloqué (annuel à 100 000 FCFA à vie)"
    )

    # Promotion (20 premières écoles)
    is_early_adopter = models.BooleanField(
        default=False,
        verbose_name="Fait partie des 20 premières écoles"
    )
    registration_order = models.PositiveIntegerField(
        null=True, blank=True,
        verbose_name="Ordre d'inscription"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "École"
        verbose_name_plural = "Écoles"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.subdomain})"

    def save(self, *args, **kwargs):
        # Générer le code de parrainage à la création
        if not self.referral_code:
            code = generate_referral_code()
            while School.objects.filter(referral_code=code).exists():
                code = generate_referral_code()
            self.referral_code = code

        # Early adopter (20 premières) — auto à la création sauf choix explicite (admin)
        explicit = getattr(self, '_early_adopter_explicit', False)
        if not self.pk and not self.is_early_adopter and not explicit:
            count = School.objects.filter(is_active=True).count()
            if count < 20:
                self.is_early_adopter = True
                self.registration_order = count + 1

        if self.is_early_adopter and self.registration_order is None:
            qs = School.objects.filter(is_early_adopter=True)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            self.registration_order = qs.count() + 1
        elif not self.is_early_adopter:
            self.registration_order = None

        super().save(*args, **kwargs)

    @property
    def has_active_subscription(self):
        sub = getattr(self, 'subscription', None)
        return sub is not None and sub.is_currently_active

    @property
    def eligible_for_promo_annual(self):
        """
        Annuel à 100 000 FCFA à vie : uniquement après activation du bonus
        parrainage (3 écoles + claim). Les early adopters n'y donnent pas droit
        au renouvellement.
        """
        return bool(self.has_referral_bonus)

    def count_valid_referrals(self):
        """Source de vérité : lignes Referral valides dont cette école est le parrain."""
        return self.referral_sent.filter(is_valid=True).count()

    def sync_referral_count(self, *, save=True):
        """
        Aligne le champ dénormalisé `referral_count` sur les parrainages réels.
        Corrige les écarts (création via admin, seed, etc.).
        """
        count = self.count_valid_referrals()
        if self.referral_count != count:
            self.referral_count = count
            if save and self.pk:
                type(self).objects.filter(pk=self.pk).update(referral_count=count)
        return count

    @property
    def referral_progress(self):
        """Progression du parrainage (pour la barre de progression)."""
        raw = self.sync_referral_count(save=True) if self.pk else (self.referral_count or 0)
        count = min(raw, 3)
        ready = raw >= 3 and not self.has_referral_bonus
        return {
            "count":          count,
            "raw_count":      raw,
            "target":         3,
            "percent":        round(count / 3 * 100),
            "unlocked":       self.has_referral_bonus,
            "ready_to_claim": ready,
            "remaining":      max(0, 3 - count),
            "annual_promo_price": 70_000,
        }

    def claim_referral_bonus(self):
        """
        Active le bonus parrainage (annuel promo à vie) si ≥ 3 parrainages.
        Retourne (ok, message).
        """
        if self.has_referral_bonus:
            return True, "Bonus parrainage déjà activé."
        count = self.sync_referral_count(save=True)
        if count < 3:
            return False, (
                f"Encore {3 - count} parrainage(s) "
                "nécessaire(s) pour activer le bonus."
            )
        self.has_referral_bonus = True
        self.save(update_fields=['has_referral_bonus'])
        return True, (
            "Bonus activé ! Vous pouvez souscrire l'annuel à 100 000 FCFA à vie."
        )


class Subscription(models.Model):
    """
    Abonnement d'une école — grille Cameroun (XAF).

    ┌──────────────────────────────────────────────────────────┐
    │ Offre Classique (duration_months ∈ 1,3,6,9,12)         │
    │   1 → 15 000 · 3 → 42 000 · 6 → 78 000                 │
    │   9 → 105 000 · 12 → 120 000 FCFA                      │
    │                                                          │
    │ 2 mois offerts → 1ʳᵉ souscription (has_used_trial)     │
    │ Pas de remboursement anticipé                          │
    └──────────────────────────────────────────────────────────┘
    """

    PLAN_CHOICES = [
        (PLAN_CLASSIC, 'Offre Classique'),
        (PLAN_SANDBOX, 'Test paiement (100 FCFA)'),
    ]

    DURATION_CHOICES = [(m, f'{m} mois') for m in (1, 3, 6, 9, 12)]

    # Alias historiques pour code / admin encore non migrés
    PRICES = {
        PLAN_CLASSIC: CLASSIC_PRICES[1],
        PLAN_SANDBOX: SANDBOX_PRICE,
        'monthly_classic': CLASSIC_PRICES[1],
        'annual_standard': CLASSIC_PRICES[12],
    }

    GRACE_DAYS = 7
    BONUS_FREE_MONTHS = WELCOME_BONUS_MONTHS
    BONUS_FREE_DAYS = 60  # approx. affichage legacy
    REFERRAL_TARGET = 3

    school = models.OneToOneField(School, on_delete=models.CASCADE, related_name='subscription')
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default=PLAN_CLASSIC)
    duration_months = models.PositiveSmallIntegerField(
        default=1,
        choices=DURATION_CHOICES,
        verbose_name="Durée payée (mois)",
        help_text="Durée facturée (sans les mois offerts).",
    )
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    # Historique
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_first_payment = models.BooleanField(
        default=True,
        help_text="True = jamais encore souscrit. Passe à False dès le 1er paiement.",
    )
    renewal_count = models.PositiveIntegerField(default=0)
    last_renewed_at = models.DateTimeField(null=True, blank=True)
    last_renewal_reminder_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Dernier rappel de renouvellement",
    )

    # Historique (champs legacy — plus utilisés par le produit)
    loyalty_active = models.BooleanField(
        default=False,
        help_text="Legacy — non utilisé (ancienne offre Fidélité).",
    )
    missed_month = models.BooleanField(
        default=False,
        help_text="Legacy — non utilisé (ancienne offre Fidélité).",
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Abonnement"
        verbose_name_plural = "Abonnements"

    def __str__(self):
        return (
            f"{self.school.name} — {self.get_plan_display()} "
            f"({self.duration_months} mois)"
        )

    # ─────────────────────────────────────────────
    # Propriétés d'état
    # ─────────────────────────────────────────────

    @property
    def grace_limit(self):
        if not self.end_date:
            return None
        return self.end_date + timedelta(days=self.GRACE_DAYS)

    @property
    def is_currently_active(self):
        if not self.end_date:
            return False
        return bool(self.is_active) and timezone.now() <= self.end_date

    @property
    def is_in_grace_period(self):
        if not self.end_date:
            return False
        now = timezone.now()
        limit = self.grace_limit
        return self.end_date < now <= limit

    @property
    def is_expired(self):
        limit = self.grace_limit
        if not limit:
            return True
        return timezone.now() > limit

    @property
    def is_monthly(self):
        return self.duration_months == 1

    @property
    def is_annual(self):
        return self.plan == PLAN_CLASSIC and self.duration_months == 12

    @property
    def max_users(self):
        return None

    @property
    def max_students(self):
        return None

    @property
    def has_finance_module(self):
        return True

    @property
    def days_remaining(self):
        if not self.end_date:
            return 0
        return max(0, (self.end_date - timezone.now()).days)

    @property
    def grace_days_remaining(self):
        limit = self.grace_limit
        if not limit:
            return 0
        return max(0, (limit - timezone.now()).days)

    @property
    def welcome_bonus_eligible(self):
        """2 mois offerts si l'école n'a pas encore consommé le trial."""
        if self.school.has_used_trial:
            return False
        return bool(self.is_first_payment)

    # ─────────────────────────────────────────────
    # Calcul des prix disponibles au renouvellement
    # ─────────────────────────────────────────────

    def get_available_plans(self):
        """
        Plans / durées disponibles au renouvellement (ou première souscription).
        Clés : classic_<n> uniquement (offre Classique).
        """
        plans = {}

        promo = self.school.eligible_for_promo_annual
        for row in classic_grid():
            key = f"classic_{row['months']}"
            price = row['price']
            saving = row['saving']
            saving_pct = row['saving_pct']
            monthly_equiv = row['monthly_equiv']
            description = (
                "Accès mensuel standard"
                if row['months'] == 1
                else f"Paiement groupé — économie {saving:,} FCFA".replace(',', ' ')
            )
            if promo and row['months'] == 12:
                price = REFERRAL_ANNUAL_PRICE
                saving = CLASSIC_MONTHLY_REF * 12 - price
                saving_pct = round(100 * saving / (CLASSIC_MONTHLY_REF * 12))
                monthly_equiv = price // 12
                description = (
                    f"Tarif promo parrainage — {price:,} FCFA à vie"
                    .replace(',', ' ')
                )
            plans[key] = {
                "plan": PLAN_CLASSIC,
                "duration_months": row['months'],
                "label": f"Classique — {row['label']}",
                "price": price,
                "saving": saving,
                "saving_pct": saving_pct,
                "monthly_equiv": monthly_equiv,
                "duration": row['months'],
                "available": True,
                "description": description,
                "is_promo": promo and row['months'] == 12,
            }

        return plans

    def get_renewal_info(self):
        """Info complète pour le frontend."""
        plans = self.get_available_plans()
        bonus_months = self.BONUS_FREE_MONTHS if self.welcome_bonus_eligible else 0
        return {
            "current_plan": self.plan if self.plan != PLAN_LOYALTY else PLAN_CLASSIC,
            "current_duration_months": self.duration_months,
            "is_first_payment": self.is_first_payment,
            "has_used_trial": self.school.has_used_trial,
            "is_in_grace": self.is_in_grace_period,
            "is_expired": self.is_expired,
            "grace_days_left": self.grace_days_remaining,
            "days_remaining": self.days_remaining,
            "bonus_free_months": bonus_months,
            "bonus_free_days": bonus_months * 30,
            "available_plans": plans,
            "classic_durations": classic_grid(),
            "referral_progress": self.school.referral_progress,
            "no_early_refund": (
                "L'abonnement est dû pour toute la période choisie, "
                "même en cas d'arrêt anticipé."
            ),
        }

    # ─────────────────────────────────────────────
    # Action de renouvellement
    # ─────────────────────────────────────────────

    def renew(self, plan, duration_months=1, payment_amount=None):
        """
        Renouvelle l'abonnement.

        Règles :
        - Valide plan + durée + montant
        - Applique 2 mois gratuits si 1ʳᵉ souscription
        - end_date = start + (durée payée + bonus) mois
        """
        now = timezone.now()
        plan, duration_months = resolve_plan_alias(plan, duration_months)

        try:
            duration_months = normalize_duration(duration_months, plan)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc

        available = self.get_available_plans()
        key = f'classic_{duration_months}' if plan == PLAN_CLASSIC else plan
        if plan == PLAN_SANDBOX:
            # sandbox non exposé au renouvellement école standard
            raise ValueError("Plan sandbox indisponible pour le renouvellement.")
        if key not in available:
            raise ValueError(f"Plan '{plan}' / durée {duration_months} invalide.")
        if not available[key]['available']:
            raise ValueError(
                f"Plan non disponible : {available[key].get('note', '')}"
            )

        expected_price = available[key]['price']
        if payment_amount is not None and int(payment_amount) != int(expected_price):
            raise ValueError(
                f"Montant incorrect : attendu {expected_price:,} FCFA, "
                f"reçu {payment_amount:,} FCFA.".replace(',', ' ')
            )

        apply_bonus = self.welcome_bonus_eligible
        bonus_months = self.BONUS_FREE_MONTHS if apply_bonus else 0
        total_months = duration_months + bonus_months

        # Extension depuis end_date si encore actif (mensuel → mensuel)
        extend_from_end = (
            self.is_currently_active
            and self.is_monthly
            and duration_months == 1
            and plan == PLAN_CLASSIC
        )
        base = self.end_date if extend_from_end else now
        new_end = add_months(base, total_months)

        self.plan = plan
        self.duration_months = duration_months
        self.end_date = new_end
        self.is_active = True
        self.amount_paid = expected_price
        self.is_first_payment = False
        self.renewal_count += 1
        self.last_renewed_at = now
        self.loyalty_active = False
        self.missed_month = False
        self.save()

        if apply_bonus and not self.school.has_used_trial:
            self.school.has_used_trial = True
            self.school.save(update_fields=['has_used_trial', 'updated_at'])

        msg = (
            f"Abonnement '{self.get_plan_display()}' "
            f"({duration_months} mois) actif jusqu'au {new_end.strftime('%d/%m/%Y')}"
        )
        if bonus_months:
            msg += f" (+ {bonus_months} mois offerts)"

        return {
            "plan": plan,
            "duration_months": duration_months,
            "new_end_date": new_end,
            "amount_paid": expected_price,
            "total_months": total_months,
            "bonus_months": bonus_months,
            "bonus_days": bonus_months * 30,
            "duration_days": total_months * 30,
            "renewal_count": self.renewal_count,
            "message": msg,
        }


# ─────────────────────────────────────────────
# Système de parrainage
# ─────────────────────────────────────────────

class Referral(models.Model):
    """
    Enregistrement d'un parrainage entre deux écoles.

    Règles métier (appliquées partout : API, panel Django, DB) :
    - Une école ne peut être parrainée qu'UNE SEULE FOIS
      (contrainte partielle unique : un seul Referral is_valid=True par filleul)
    - Un parrain ne peut pas parrainer 2x la même école
      (unique_together (referrer, referred))
    - Pas d'auto-parrainage (Referral.clean + save)
    - Bonus débloqué quand referral_count atteint exactement 3
    """
    referrer   = models.ForeignKey(
        School, on_delete=models.CASCADE,
        related_name='referral_sent',
        verbose_name="École parrain"
    )
    referred   = models.ForeignKey(
        School, on_delete=models.CASCADE,
        related_name='referral_received',
        verbose_name="École parrainée"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_valid   = models.BooleanField(
        default=True,
        help_text="False si le parrainage a été invalidé"
    )

    class Meta:
        verbose_name = "Parrainage"
        verbose_name_plural = "Parrainages"
        unique_together = [('referrer', 'referred')]
        constraints = [
            models.UniqueConstraint(
                fields=['referred'],
                condition=models.Q(is_valid=True),
                name='schools_referral_one_valid_per_referred',
            ),
        ]

    def __str__(self):
        return f"{self.referrer.name} → {self.referred.name}"

    def clean(self):
        """Validation des règles métier — message lisible dans le panel Django."""
        from django.core.exceptions import ValidationError

        if not self.referrer_id or not self.referred_id:
            return
        if self.referrer_id == self.referred_id:
            raise ValidationError({
                'referrer': "Une école ne peut pas se parrainer elle-même.",
            })
        dup = Referral.objects.filter(
            referred_id=self.referred_id, is_valid=True,
        ).exclude(pk=self.pk)
        if dup.exists():
            other = dup.select_related('referrer').first().referrer
            raise ValidationError({
                'referred': (
                    f"« {self.referred.name} » est déjà parrainée par "
                    f"« {other.name} ». Une école ne peut être parrainée "
                    "qu'une seule fois (invalidée le parrainage précédent "
                    "d'abord si nécessaire)."
                ),
            })

    def save(self, *args, **kwargs):
        """
        Synchronise le lien inverse (filleul.referred_by) + compteur du parrain.

        Garantit que même un parrainage créé manuellement via le panel Django
        remplit `referred_by` sur l'école parrainée et met à jour
        `referral_count` du parrain (harmonisé entre les deux sources de vérité).
        - referred_by n'est JAMAIS écrasé : le premier parrainage gagne ;
        - le compteur est resynchronisé à chaque save (création ou invalidation).
        """
        is_new = self.pk is None
        if is_new and self.referrer_id and self.referred_id:
            if self.referred.referred_by_id is None:
                self.referred.referred_by = self.referrer
                self.referred.save(update_fields=['referred_by'])
        super().save(*args, **kwargs)
        if is_new or self.referrer_id:
            self.referrer.sync_referral_count(save=True)

    @staticmethod
    def apply_referral(referral_code, new_school):
        """
        Applique un code de parrainage lors de l'inscription d'une nouvelle école.
        Retourne (success, message).
        """
        if not referral_code:
            return False, "Aucun code fourni."

        # Trouver le parrain
        try:
            referrer = School.objects.get(referral_code=referral_code.upper().strip())
        except School.DoesNotExist:
            return False, "Code de parrainage invalide."

        # Règle 1 : Pas d'auto-parrainage
        if referrer.id == new_school.id:
            return False, "Une école ne peut pas se parrainer elle-même."

        # Règle 2 : École déjà parrainée (lien inverse OU parrainage valide)
        if new_school.referred_by is not None or (
            Referral.objects.filter(referred=new_school, is_valid=True).exists()
        ):
            return False, "Cette école a déjà été parrainée."

        # Règle 3 : Parrain ne peut pas parrainer 2x la même école
        if Referral.objects.filter(referrer=referrer, referred=new_school).exists():
            return False, "Ce parrainage existe déjà."

        # ── Valider le parrainage ──────────────────
        Referral.objects.create(referrer=referrer, referred=new_school)

        new_school.referred_by = referrer
        new_school.save(update_fields=['referred_by'])

        # Incrémenter le compteur du parrain (le bonus s'active via claim)
        referrer.sync_referral_count(save=True)

        ready = referrer.referral_count >= 3 and not referrer.has_referral_bonus
        return True, (
            f"Parrainage validé ! {referrer.name} a maintenant "
            f"{referrer.referral_count}/3 parrainage(s)."
            + (
                " Objectif atteint — activez le bonus depuis le tableau de bord !"
                if ready else ""
            )
        )


# ─────────────────────────────────────────────
# Paiements NotchPay (abonnement SaaS)
# ─────────────────────────────────────────────

class PendingRegistration(models.Model):
    """Inscription en attente de confirmation de paiement NotchPay."""

    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('completed', 'Complétée'),
        ('expired', 'Expirée'),
        ('failed', 'Échouée'),
    ]

    school_name = models.CharField(max_length=255)
    contact_name = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    username = models.CharField(max_length=150, blank=True)
    password_hash = models.CharField(max_length=255)
    plan = models.CharField(max_length=20, choices=Subscription.PLAN_CHOICES)
    duration_months = models.PositiveSmallIntegerField(default=1)
    currency = models.CharField(max_length=3, default='XAF')
    referral_code = models.CharField(max_length=12, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    expires_at = models.DateTimeField()
    created_school = models.ForeignKey(
        School, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='from_pending_registrations',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Inscription en attente"
        verbose_name_plural = "Inscriptions en attente"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.school_name} ({self.status})"

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at


class SubscriptionPayment(models.Model):
    """Intent de paiement NotchPay (inscription ou renouvellement)."""

    PURPOSE_CHOICES = [
        ('signup', 'Inscription'),
        ('renewal', 'Renouvellement'),
    ]
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('complete', 'Complété'),
        ('failed', 'Échoué'),
        ('canceled', 'Annulé'),
        ('expired', 'Expiré'),
    ]

    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES)
    pending_registration = models.ForeignKey(
        PendingRegistration, null=True, blank=True,
        on_delete=models.CASCADE, related_name='payments',
    )
    school = models.ForeignKey(
        School, null=True, blank=True,
        on_delete=models.CASCADE, related_name='subscription_payments',
    )
    plan = models.CharField(max_length=20, choices=Subscription.PLAN_CHOICES)
    duration_months = models.PositiveSmallIntegerField(default=1)
    currency = models.CharField(max_length=3, default='XAF')
    amount = models.PositiveIntegerField(help_text="Montant checkout en devise locale")
    reference = models.CharField(max_length=64, unique=True, db_index=True)
    notch_transaction = models.CharField(max_length=255, blank=True, db_index=True)
    # Idempotence : clé fournie par le client (uuid) qui identifie UNE
    # intention de paiement. Un retry réseau avec la même clé renvoie la
    # même intention au lieu d'en créer une nouvelle (anti double débit).
    idempotency_key = models.CharField(max_length=100, blank=True, db_index=True)
    authorization_url = models.URLField(blank=True, max_length=500)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    raw_payload = models.JSONField(default=dict, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Paiement abonnement"
        verbose_name_plural = "Paiements abonnement"
        ordering = ['-created_at']
        constraints = [
            # Une clé d'idempotence ne peut correspondre qu'à UNE intention
            models.UniqueConstraint(
                fields=['idempotency_key'],
                condition=~models.Q(idempotency_key=''),
                name='subpay_idem_key_uniq',
            ),
        ]

    def __str__(self):
        return f"{self.reference} ({self.purpose}/{self.status})"


class AcademicYearCatalog(models.Model):
    """Catalogue global d'années scolaires (plateforme)."""

    label = models.CharField(max_length=9, unique=True, verbose_name="Libellé")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(
        default=True,
        verbose_name="Proposé aux écoles",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Année scolaire (catalogue)"
        verbose_name_plural = "Années scolaires (catalogue)"
        ordering = ['-label']

    def __str__(self):
        return self.label


class SchoolAcademicYear(models.Model):
    """Année scolaire rattachée à une école (catalogue ou custom)."""

    SOURCE_CHOICES = [
        ('platform', 'Catalogue plateforme'),
        ('school', "Créée par l'école"),
    ]

    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name='academic_years',
    )
    label = models.CharField(max_length=9, verbose_name="Libellé")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    source = models.CharField(
        max_length=20, choices=SOURCE_CHOICES, default='school',
    )
    catalog = models.ForeignKey(
        AcademicYearCatalog,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='school_years',
    )
    is_current = models.BooleanField(default=False)
    is_active = models.BooleanField(
        default=True,
        verbose_name="Active",
        help_text="Désactiver masque l'année sans la supprimer.",
    )
    is_archived = models.BooleanField(
        default=False,
        verbose_name="Archivée",
        help_text=(
            "Année terminée : données figées en lecture seule, consultables "
            "dans la rubrique Archives."
        ),
    )
    archived_at = models.DateTimeField(null=True, blank=True)
    archive_snapshot = models.JSONField(
        null=True,
        blank=True,
        help_text=(
            "Dendrogramme figé au moment de l'archivage : classes + élèves, "
            "totaux (bulletins, tableaux d'honneur, transactions)."
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Année scolaire école"
        verbose_name_plural = "Années scolaires école"
        constraints = [
            models.UniqueConstraint(
                fields=['school', 'label'],
                name='schools_schoolacademicyear_school_label_uniq',
            ),
        ]
        ordering = ['-label']

    def __str__(self):
        flag = ' *' if self.is_current else ''
        return f"{self.school.name} — {self.label}{flag}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_current:
            SchoolAcademicYear.objects.filter(
                school=self.school, is_current=True,
            ).exclude(pk=self.pk).update(is_current=False)
            if self.school.current_year != self.label:
                School.objects.filter(pk=self.school_id).update(
                    current_year=self.label,
                )
                self.school.current_year = self.label


class SchoolNotification(models.Model):
    """
    Alerte in-app destinée au tableau de bord de l'école
    (ex. rappel de renouvellement envoyé par le superadmin).
    """
    TYPE_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Avertissement'),
        ('danger', 'Urgent'),
    ]

    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    code = models.CharField(max_length=64, default='INFO')
    type = models.CharField(max_length=16, choices=TYPE_CHOICES, default='info')
    title = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.PositiveSmallIntegerField(default=5)
    is_read = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        'accounts.CustomUser',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='school_notifications_sent',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Notification école"
        verbose_name_plural = "Notifications école"
        ordering = ['priority', '-created_at']
        indexes = [
            models.Index(fields=['school', 'is_read', '-created_at']),
        ]

    def __str__(self):
        return f"{self.school.name} — {self.title}"

    @property
    def is_active(self):
        if self.is_read:
            return False
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True


class BackupSyncLog(models.Model):
    """Journal des syncs de sauvegarde vers le stockage externe (S3 / HTTP)."""

    STATUS_CHOICES = [('success', 'Succès'), ('error', 'Échec')]
    DEST_CHOICES = [('s3', 'S3'), ('http', 'HTTP'), ('unknown', 'Inconnu')]

    school = models.ForeignKey(
        School, on_delete=models.CASCADE, related_name='backup_sync_logs',
    )
    filename = models.CharField(max_length=120)
    dest = models.CharField(max_length=10, choices=DEST_CHOICES, default='unknown')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='error')
    detail = models.CharField(max_length=500, blank=True, default='')
    size = models.PositiveIntegerField(default=0)
    ran_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sync de sauvegarde"
        ordering = ['-ran_at']

    def __str__(self):
        return f"{self.school_id} · {self.filename} · {self.status}"
