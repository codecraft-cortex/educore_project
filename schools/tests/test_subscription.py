"""
Gescole – Tests politique tarifaire complète + parrainage
"""
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from schools.models import School, Subscription, Referral


def make_school(name="Lycée Test", subdomain="lycee-test"):
    return School.objects.create(name=name, subdomain=subdomain)


def make_sub(school, plan='monthly_classic', days=30, first=True, loyalty=False):
    return Subscription.objects.create(
        school=school, plan=plan,
        end_date=timezone.now() + timedelta(days=days),
        is_first_payment=first,
        loyalty_active=loyalty,
        renewal_count=0 if first else 1,
    )


# ─────────────────────────────────────────────
# Tests Plans et Prix
# ─────────────────────────────────────────────
class PlanPrixTests(TestCase):

    def setUp(self):
        self.school = make_school()

    def test_mensuel_classique_prix(self):
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        plans = sub.get_available_plans()
        self.assertEqual(plans['monthly_classic']['price'], 20_000)
        self.assertTrue(plans['monthly_classic']['available'])

    def test_mensuel_fidelite_prix(self):
        sub = make_sub(self.school, plan='monthly_loyalty', first=False, loyalty=True)
        plans = sub.get_available_plans()
        self.assertEqual(plans['monthly_loyalty']['price'], 15_000)
        self.assertTrue(plans['monthly_loyalty']['available'])

    def test_mensuel_fidelite_indisponible_si_expire(self):
        sub = Subscription.objects.create(
            school=self.school, plan='monthly_classic',
            end_date=timezone.now() - timedelta(days=10),  # grâce épuisée
            is_first_payment=False, renewal_count=1,
        )
        plans = sub.get_available_plans()
        self.assertFalse(plans['monthly_loyalty']['available'])

    def test_annuel_standard_prix(self):
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        plans = sub.get_available_plans()
        self.assertEqual(plans['annual_standard']['price'], 120_000)
        self.assertTrue(plans['annual_standard']['available'])

    def test_annuel_promo_indisponible_sans_eligibilite(self):
        # Créer une école non-early-adopter (au-delà des 20 premières)
        for i in range(20):
            School.objects.create(name=f"Ecole {i}", subdomain=f"ecole-{i}")
        late_school = School.objects.create(name="École Tardive", subdomain="tardive")
        self.assertFalse(late_school.is_early_adopter)
        sub = make_sub(late_school, plan='monthly_classic', first=False)
        plans = sub.get_available_plans()
        self.assertFalse(plans['annual_promo']['available'])

    def test_annuel_promo_disponible_early_adopter(self):
        self.school.is_early_adopter = True
        self.school.save()
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        plans = sub.get_available_plans()
        self.assertTrue(plans['annual_promo']['available'])
        self.assertEqual(plans['annual_promo']['price'], 100_000)

    def test_annuel_promo_disponible_bonus_parrainage(self):
        self.school.has_referral_bonus = True
        self.school.save()
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        plans = sub.get_available_plans()
        self.assertTrue(plans['annual_promo']['available'])


# ─────────────────────────────────────────────
# Tests Renouvellement
# ─────────────────────────────────────────────
class RenouvellementTests(TestCase):

    def setUp(self):
        self.school = make_school()

    def test_premier_abonnement_2_mois_offerts_mensuel(self):
        sub = make_sub(self.school, plan='monthly_classic', first=True)
        result = sub.renew(plan='monthly_classic', payment_amount=20_000)
        self.assertEqual(result['bonus_days'], 60)
        self.assertEqual(result['duration_days'], 90)
        self.assertFalse(sub.is_first_payment)

    def test_premier_abonnement_2_mois_offerts_annuel(self):
        sub = make_sub(self.school, plan='monthly_classic', first=True)
        result = sub.renew(plan='annual_standard', payment_amount=120_000)
        self.assertEqual(result['bonus_days'], 60)
        self.assertEqual(result['duration_days'], 425)

    def test_renouvellement_suivant_sans_bonus(self):
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        result = sub.renew(plan='monthly_classic', payment_amount=20_000)
        self.assertEqual(result['bonus_days'], 0)
        self.assertEqual(result['duration_days'], 30)

    def test_fidelite_active_apres_renouvellement_loyalty(self):
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        sub.renew(plan='monthly_loyalty', payment_amount=15_000)
        self.assertTrue(sub.loyalty_active)
        self.assertFalse(sub.missed_month)

    def test_mois_saute_classique_apres_fidelite(self):
        """Échoue à renouveler dans les délais → perd fidélité ce mois."""
        sub = Subscription.objects.create(
            school=self.school, plan='monthly_loyalty',
            end_date=timezone.now() - timedelta(days=10),  # grâce épuisée
            is_first_payment=False, renewal_count=2,
            loyalty_active=True,
        )
        # Doit payer classique (fidélité indispo)
        result = sub.renew(plan='monthly_classic', payment_amount=20_000)
        self.assertFalse(sub.loyalty_active)
        self.assertTrue(sub.missed_month)

    def test_fidelite_restauree_apres_mois_penalite(self):
        """Après avoir payé le mois de pénalité, fidélité restaurée."""
        sub = Subscription.objects.create(
            school=self.school, plan='monthly_classic',
            end_date=timezone.now() + timedelta(days=15),
            is_first_payment=False, renewal_count=2,
            loyalty_active=False, missed_month=True,
        )
        sub.renew(plan='monthly_classic', payment_amount=20_000)
        self.assertTrue(sub.loyalty_active)
        self.assertFalse(sub.missed_month)

    def test_mauvais_montant_leve_erreur(self):
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        with self.assertRaises(ValueError):
            sub.renew(plan='monthly_classic', payment_amount=15_000)

    def test_plan_invalide_leve_erreur(self):
        sub = make_sub(self.school, plan='monthly_classic', first=False)
        with self.assertRaises(ValueError):
            sub.renew(plan='plan_inexistant', payment_amount=0)


# ─────────────────────────────────────────────
# Tests Parrainage
# ─────────────────────────────────────────────
class ParrainageTests(TestCase):

    def setUp(self):
        self.parrain = make_school("École Parrain", "parrain")
        self.ecole1  = make_school("École 1", "ecole1")
        self.ecole2  = make_school("École 2", "ecole2")
        self.ecole3  = make_school("École 3", "ecole3")
        self.ecole4  = make_school("École 4", "ecole4")

    def test_code_genere_automatiquement(self):
        self.assertEqual(len(self.parrain.referral_code), 8)
        self.assertTrue(self.parrain.referral_code.isalnum())

    def test_codes_uniques(self):
        codes = {s.referral_code for s in [self.parrain, self.ecole1, self.ecole2, self.ecole3]}
        self.assertEqual(len(codes), 4)

    def test_parrainage_valide(self):
        success, msg = Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        self.assertTrue(success)
        self.parrain.refresh_from_db()
        self.assertEqual(self.parrain.referral_count, 1)

    def test_auto_parrainage_interdit(self):
        success, msg = Referral.apply_referral(self.parrain.referral_code, self.parrain)
        self.assertFalse(success)
        self.assertIn("elle-même", msg)

    def test_ecole_deja_parrainee_refuse(self):
        Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        # Deuxième tentative de parrainer ecole1
        success, msg = Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        self.assertFalse(success)

    def test_ecole_ne_peut_etre_parrainee_deux_fois(self):
        Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        autre_parrain = make_school("Autre Parrain", "autre-parrain")
        success, msg = Referral.apply_referral(autre_parrain.referral_code, self.ecole1)
        self.assertFalse(success)
        self.assertIn("déjà été parrainée", msg)

    def test_code_invalide_refuse(self):
        success, msg = Referral.apply_referral("XXXXXXXX", self.ecole1)
        self.assertFalse(success)
        self.assertIn("invalide", msg)

    def test_bonus_debloque_apres_3_parrainages(self):
        Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        Referral.apply_referral(self.parrain.referral_code, self.ecole2)
        self.parrain.refresh_from_db()
        self.assertFalse(self.parrain.has_referral_bonus)

        Referral.apply_referral(self.parrain.referral_code, self.ecole3)
        self.parrain.refresh_from_db()
        self.assertTrue(self.parrain.has_referral_bonus)
        self.assertTrue(self.parrain.eligible_for_promo_annual)

    def test_bonus_donne_acces_annuel_promo(self):
        Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        Referral.apply_referral(self.parrain.referral_code, self.ecole2)
        Referral.apply_referral(self.parrain.referral_code, self.ecole3)
        self.parrain.refresh_from_db()

        sub = make_sub(self.parrain, plan='monthly_classic', first=False)
        plans = sub.get_available_plans()
        self.assertTrue(plans['annual_promo']['available'])

    def test_barre_progression_parrainage(self):
        Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        Referral.apply_referral(self.parrain.referral_code, self.ecole2)
        self.parrain.refresh_from_db()

        progress = self.parrain.referral_progress
        self.assertEqual(progress['count'], 2)
        self.assertEqual(progress['target'], 3)
        self.assertEqual(progress['percent'], 67)
        self.assertFalse(progress['unlocked'])
        self.assertEqual(progress['remaining'], 1)

    def test_early_adopter_debloque_annuel_promo(self):
        self.parrain.is_early_adopter = True
        self.parrain.save()
        self.assertTrue(self.parrain.eligible_for_promo_annual)


# ─────────────────────────────────────────────
# Tests Early Adopter
# ─────────────────────────────────────────────
class EarlyAdopterTests(TestCase):

    def test_20_premieres_ecoles_sont_early_adopters(self):
        schools = []
        for i in range(20):
            s = School.objects.create(name=f"École {i}", subdomain=f"ecole-{i}")
            schools.append(s)
        for s in schools:
            self.assertTrue(s.is_early_adopter)

    def test_21eme_ecole_nest_pas_early_adopter(self):
        for i in range(20):
            School.objects.create(name=f"École {i}", subdomain=f"ecole-{i}")
        late = School.objects.create(name="École Tardive", subdomain="tardive")
        self.assertFalse(late.is_early_adopter)
