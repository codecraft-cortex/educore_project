"""
EduCore – Modèles School, Subscription, Parrainage
Politique tarifaire complète et définitive
"""
import random
import string
from datetime import timedelta
from django.db import models
from django.utils import timezone


def generate_referral_code():
    """Génère un code de parrainage unique de 8 caractères alphanumériques."""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=8))


class School(models.Model):
    name         = models.CharField(max_length=255, verbose_name="Nom de l'école")
    subdomain    = models.SlugField(unique=True, verbose_name="Sous-domaine")
    is_active    = models.BooleanField(default=True, verbose_name="Active")
    address      = models.TextField(blank=True)
    city         = models.CharField(max_length=100, blank=True)
    country      = models.CharField(max_length=100, blank=True, verbose_name="Pays")
    phone        = models.CharField(max_length=20, blank=True)
    email        = models.EmailField(blank=True)
    logo         = models.ImageField(upload_to='logos/', blank=True, null=True)
    theme_color  = models.CharField(max_length=7, default='#1B4FD8', verbose_name="Couleur principale (Hex)")
    current_year = models.CharField(max_length=9, default='2025-2026')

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

        # Déterminer si c'est un early adopter (20 premières écoles)
        if not self.pk and not self.is_early_adopter:
            count = School.objects.filter(is_active=True).count()
            if count < 20:
                self.is_early_adopter = True
                self.registration_order = count + 1

        super().save(*args, **kwargs)

    @property
    def has_active_subscription(self):
        sub = getattr(self, 'subscription', None)
        return sub is not None and sub.is_currently_active

    @property
    def eligible_for_promo_annual(self):
        """Éligible au tarif annuel 100 000 FCFA."""
        return self.is_early_adopter or self.has_referral_bonus

    @property
    def referral_progress(self):
        """Progression du parrainage (pour la barre de progression)."""
        count = min(self.referral_count, 3)
        return {
            "count":     count,
            "target":    3,
            "percent":   round(count / 3 * 100),
            "unlocked":  self.has_referral_bonus,
            "remaining": max(0, 3 - count),
        }


class Subscription(models.Model):
    """
    Abonnement d'une école.

    ┌─────────────────────────────────────────────────────────┐
    │ Plans :                                                 │
    │  monthly_classic  → 20 000 FCFA / 30j                 │
    │  monthly_loyalty  → 15 000 FCFA / 30j (fidélité)      │
    │  annual_standard  → 120 000 FCFA / 365j               │
    │  annual_promo     → 100 000 FCFA / 365j               │
    │                    (early adopter OU bonus parrainage) │
    │                                                         │
    │ 2 mois offerts → uniquement au 1er abonnement (tous   │
    │                   plans confondus)                      │
    │                                                         │
    │ Fidélité mensuelle :                                    │
    │  → Dans les délais (actif ou 7j grâce) → 15 000 FCFA  │
    │  → Mois sauté → 20 000 FCFA ce mois                   │
    │                  MAIS revient à 15 000 le mois suivant │
    └─────────────────────────────────────────────────────────┘
    """

    PLAN_CHOICES = [
        ('monthly_classic', 'Mensuel Classique — 20 000 FCFA'),
        ('monthly_loyalty', 'Mensuel Fidélité — 15 000 FCFA'),
        ('annual_standard', 'Annuel Standard — 120 000 FCFA'),
        ('annual_promo',    'Annuel Promotionnel — 100 000 FCFA'),
    ]

    # ── Tarifs ────────────────────────────────────
    PRICES = {
        'monthly_classic': 20_000,
        'monthly_loyalty': 15_000,
        'annual_standard': 120_000,
        'annual_promo':    100_000,
    }

    # ── Durées en jours ───────────────────────────
    DURATIONS = {
        'monthly_classic': 30,
        'monthly_loyalty': 30,
        'annual_standard': 365,
        'annual_promo':    365,
    }

    GRACE_DAYS        = 7
    BONUS_FREE_DAYS   = 60   # 2 mois offerts au 1er abonnement
    REFERRAL_TARGET   = 3    # Nombre de parrainages pour débloquer le bonus

    school      = models.OneToOneField(School, on_delete=models.CASCADE, related_name='subscription')
    plan        = models.CharField(max_length=20, choices=PLAN_CHOICES, default='monthly_classic')
    start_date  = models.DateTimeField(default=timezone.now)
    end_date    = models.DateTimeField()
    is_active   = models.BooleanField(default=True)

    # Historique
    amount_paid       = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_first_payment  = models.BooleanField(default=True,
                        help_text="True = jamais encore souscrit. Passe à False dès le 1er paiement.")
    renewal_count     = models.PositiveIntegerField(default=0)
    last_renewed_at   = models.DateTimeField(null=True, blank=True)

    # Fidélité mensuelle
    loyalty_active    = models.BooleanField(default=False,
                        help_text="True = en cours de fidélité mensuelle (15 000 FCFA)")
    missed_month      = models.BooleanField(default=False,
                        help_text="True = a raté un mois → paye 20 000 ce mois mais fidélité restaurée le suivant")

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Abonnement"
        verbose_name_plural = "Abonnements"

    def __str__(self):
        return f"{self.school.name} — {self.get_plan_display()}"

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
        return self.plan in ('monthly_classic', 'monthly_loyalty')

    @property
    def is_annual(self):
        return self.plan in ('annual_standard', 'annual_promo')

    # Limites / modules optionnels (None = illimité).
    # Propriétés stables pour les serializers — pas encore différenciées par plan.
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

    # ─────────────────────────────────────────────
    # Calcul des prix disponibles au renouvellement
    # ─────────────────────────────────────────────

    def get_available_plans(self):
        """
        Retourne tous les plans disponibles au renouvellement
        avec leurs prix et conditions.
        """
        school    = self.school
        in_time   = not self.is_expired   # Dans les délais (actif ou grâce)
        can_promo = school.eligible_for_promo_annual

        plans = {}

        # ── Mensuel classique ──────────────────────
        plans['monthly_classic'] = {
            "plan":        "monthly_classic",
            "label":       "Mensuel Classique",
            "price":       self.PRICES['monthly_classic'],
            "duration":    30,
            "available":   True,
            "description": "Accès mensuel standard",
        }

        # ── Mensuel fidélité ───────────────────────
        # Disponible si : dans les délais ET (loyalty_active ou missed_month résolu)
        loyalty_eligible = in_time and not self.missed_month
        plans['monthly_loyalty'] = {
            "plan":        "monthly_loyalty",
            "label":       "Mensuel Fidélité",
            "price":       self.PRICES['monthly_loyalty'],
            "duration":    30,
            "available":   loyalty_eligible,
            "description": "Prix réduit pour renouvellement fidèle",
            "note":        None if loyalty_eligible else (
                "Disponible si vous renouvelez avant expiration ou dans les 7j de grâce"
                if self.missed_month else
                "Votre fidélité a été interrompue ce mois — elle sera restaurée le mois prochain"
            ),
        }

        # ── Annuel standard ────────────────────────
        plans['annual_standard'] = {
            "plan":        "annual_standard",
            "label":       "Annuel Standard",
            "price":       self.PRICES['annual_standard'],
            "duration":    365,
            "available":   True,
            "description": "12 mois au prix de 10",
        }

        # ── Annuel promotionnel ────────────────────
        plans['annual_promo'] = {
            "plan":        "annual_promo",
            "label":       "Annuel Promotionnel",
            "price":       self.PRICES['annual_promo'],
            "duration":    365,
            "available":   can_promo,
            "description": "Tarif exclusif — Early adopter ou bonus parrainage",
            "reason":      (
                "Early adopter (20 premières écoles)" if school.is_early_adopter
                else "Bonus parrainage (3 écoles parrainées)" if school.has_referral_bonus
                else None
            ),
        }

        return plans

    def get_renewal_info(self):
        """Info complète pour le frontend."""
        plans = self.get_available_plans()
        return {
            "current_plan":       self.plan,
            "is_first_payment":   self.is_first_payment,
            "is_in_grace":        self.is_in_grace_period,
            "is_expired":         self.is_expired,
            "grace_days_left":    self.grace_days_remaining,
            "days_remaining":     self.days_remaining,
            "loyalty_active":     self.loyalty_active,
            "missed_month":       self.missed_month,
            "bonus_free_days":    self.BONUS_FREE_DAYS if self.is_first_payment else 0,
            "available_plans":    plans,
            "referral_progress":  self.school.referral_progress,
        }

    # ─────────────────────────────────────────────
    # Action de renouvellement
    # ─────────────────────────────────────────────

    def renew(self, plan, payment_amount=None):
        """
        Renouvelle l'abonnement avec le plan choisi.

        Règles :
        - Valide le plan et le montant
        - Applique les 2 mois gratuits si 1er abonnement
        - Gère la fidélité mensuelle
        - Met à jour le end_date correctement
        """
        now = timezone.now()

        # ── Validation du plan ─────────────────────
        available = self.get_available_plans()
        if plan not in available:
            raise ValueError(f"Plan '{plan}' invalide.")
        if not available[plan]['available']:
            raise ValueError(
                f"Plan '{plan}' non disponible : {available[plan].get('note', '')}"
            )

        expected_price = self.PRICES[plan]
        if payment_amount is not None and int(payment_amount) != expected_price:
            raise ValueError(
                f"Montant incorrect : attendu {expected_price:,} FCFA, "
                f"reçu {payment_amount:,} FCFA.".replace(',', ' ')
            )

        # ── Calcul de la durée ─────────────────────
        base_duration = self.DURATIONS[plan]

        # 2 mois offerts uniquement au 1er abonnement
        bonus_days = self.BONUS_FREE_DAYS if self.is_first_payment else 0
        total_days = base_duration + bonus_days

        # Calcul du nouveau end_date
        if self.is_currently_active and self.is_monthly and plan in ('monthly_classic', 'monthly_loyalty'):
            # Fidèle mensuel avant expiration → +durée depuis end_date actuel
            new_end = self.end_date + timedelta(days=total_days)
        else:
            # Tous les autres cas → depuis maintenant
            new_end = now + timedelta(days=total_days)

        # ── Gestion fidélité mensuelle ─────────────
        new_loyalty = False
        new_missed   = False

        if plan == 'monthly_loyalty':
            new_loyalty = True
            new_missed  = False
        elif plan == 'monthly_classic':
            if self.loyalty_active and self.is_expired:
                # A raté un mois → perd fidélité CE mois mais la retrouve le suivant
                new_loyalty = False
                new_missed  = True
            elif self.missed_month:
                # Mois de pénalité déjà payé → fidélité restaurée
                new_loyalty = True
                new_missed  = False
            else:
                new_loyalty = False
                new_missed  = False

        # ── Mise à jour ────────────────────────────
        self.plan             = plan
        self.end_date         = new_end
        self.is_active        = True
        self.amount_paid      = expected_price
        self.is_first_payment = False
        self.renewal_count   += 1
        self.last_renewed_at  = now
        self.loyalty_active   = new_loyalty
        self.missed_month     = new_missed
        self.save()

        msg = f"Abonnement '{self.get_plan_display()}' actif jusqu'au {new_end.strftime('%d/%m/%Y')}"
        if bonus_days:
            msg += f" (+ {bonus_days} jours offerts)"

        return {
            "plan":          plan,
            "new_end_date":  new_end,
            "amount_paid":   expected_price,
            "duration_days": total_days,
            "bonus_days":    bonus_days,
            "renewal_count": self.renewal_count,
            "message":       msg,
        }


# ─────────────────────────────────────────────
# Système de parrainage
# ─────────────────────────────────────────────

class Referral(models.Model):
    """
    Enregistrement d'un parrainage entre deux écoles.

    Règles métier :
    - Une école ne peut être parrainée qu'UNE SEULE FOIS
    - Un parrain ne peut pas parrainer 2x la même école
    - Pas d'auto-parrainage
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

    def __str__(self):
        return f"{self.referrer.name} → {self.referred.name}"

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

        # Règle 2 : École déjà parrainée
        if new_school.referred_by is not None:
            return False, "Cette école a déjà été parrainée."

        # Règle 3 : Parrain ne peut pas parrainer 2x la même école
        if Referral.objects.filter(referrer=referrer, referred=new_school).exists():
            return False, "Ce parrainage existe déjà."

        # ── Valider le parrainage ──────────────────
        Referral.objects.create(referrer=referrer, referred=new_school)

        new_school.referred_by = referrer
        new_school.save(update_fields=['referred_by'])

        # Incrémenter le compteur du parrain
        referrer.referral_count = Referral.objects.filter(
            referrer=referrer, is_valid=True
        ).count()

        # Débloquer le bonus si 3 parrainages atteints
        if referrer.referral_count >= 3 and not referrer.has_referral_bonus:
            referrer.has_referral_bonus = True

        referrer.save(update_fields=['referral_count', 'has_referral_bonus'])

        return True, (
            f"Parrainage validé ! {referrer.name} a maintenant "
            f"{referrer.referral_count}/3 parrainage(s)."
            + (" 🎉 Bonus annuel 100 000 FCFA débloqué à vie !" if referrer.has_referral_bonus else "")
        )
