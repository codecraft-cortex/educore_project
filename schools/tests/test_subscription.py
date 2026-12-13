"""
EduCore – Tests politique tarifaire XAF (durée + classique)
"""
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from schools.models import School, Subscription, Referral
from schools.pricing import CLASSIC_PRICES, get_plan_amount


def make_school(name="Lycée Test", subdomain="lycee-test"):
    school = School.objects.create(name=name, subdomain=subdomain)
    # Éviter le tarif promo early adopter (100k) dans les tests de grille standard
    if school.is_early_adopter:
        school.is_early_adopter = False
        school.save(update_fields=['is_early_adopter'])
    return school


def make_sub(school, plan='classic', months=1, days=30, first=True):
    return Subscription.objects.create(
        school=school,
        plan=plan,
        duration_months=months,
        end_date=timezone.now() + timedelta(days=days),
        is_first_payment=first,
        renewal_count=0 if first else 1,
    )


class PlanPrixTests(TestCase):

    def setUp(self):
        self.school = make_school()

    def test_classic_grid_prices(self):
        sub = make_sub(self.school, first=False)
        plans = sub.get_available_plans()
        self.assertEqual(plans['classic_1']['price'], 10_000)
        self.assertEqual(plans['classic_3']['price'], 27_000)
        self.assertEqual(plans['classic_6']['price'], 48_000)
        self.assertNotIn('classic_9', plans)
        self.assertEqual(plans['classic_12']['price'], 84_000)
        self.assertEqual(plans['classic_12']['saving'], 36_000)
        self.assertNotIn('loyalty', plans)

    def test_get_plan_amount(self):
        self.assertEqual(get_plan_amount('classic', 6), 48_000)
        # Ancien alias Fidélité → classique 1 mois
        self.assertEqual(get_plan_amount('loyalty'), CLASSIC_PRICES[1])
        self.assertEqual(get_plan_amount('monthly_loyalty'), CLASSIC_PRICES[1])
        self.assertEqual(get_plan_amount('classic', 12, 'ZZZ'), 84_000)


class RenouvellementTests(TestCase):

    def setUp(self):
        self.school = make_school()

    def test_premier_abonnement_2_mois_offerts(self):
        sub = make_sub(self.school, first=True)
        result = sub.renew(plan='classic', duration_months=1, payment_amount=10_000)
        self.assertEqual(result['bonus_months'], 2)
        self.assertEqual(result['total_months'], 3)
        self.assertFalse(sub.is_first_payment)
        self.school.refresh_from_db()
        self.assertTrue(self.school.has_used_trial)

    def test_premier_abonnement_3_mois_plus_bonus(self):
        sub = make_sub(self.school, first=True)
        result = sub.renew(plan='classic', duration_months=3, payment_amount=27_000)
        self.assertEqual(result['bonus_months'], 2)
        self.assertEqual(result['total_months'], 5)

    def test_premier_annuel_plus_bonus(self):
        sub = make_sub(self.school, first=True)
        result = sub.renew(plan='classic', duration_months=12, payment_amount=84_000)
        self.assertEqual(result['bonus_months'], 2)
        self.assertEqual(result['total_months'], 14)

    def test_renouvellement_sans_bonus(self):
        self.school.has_used_trial = True
        self.school.save()
        sub = make_sub(self.school, first=False)
        result = sub.renew(plan='classic', duration_months=1, payment_amount=10_000)
        self.assertEqual(result['bonus_months'], 0)
        self.assertEqual(result['total_months'], 1)

    def test_loyalty_alias_renews_as_classic(self):
        """Alias loyalty / monthly_loyalty → classic 1 mois à 15 000."""
        self.school.has_used_trial = True
        self.school.save()
        sub = make_sub(self.school, first=False)
        result = sub.renew(plan='loyalty', payment_amount=10_000)
        self.assertEqual(result['plan'], 'classic')
        self.assertEqual(result['duration_months'], 1)
        self.assertEqual(sub.plan, 'classic')
        self.assertFalse(sub.loyalty_active)

    def test_mauvais_montant(self):
        self.school.has_used_trial = True
        self.school.save()
        sub = make_sub(self.school, first=False)
        with self.assertRaises(ValueError):
            sub.renew(plan='classic', duration_months=1, payment_amount=12_000)

    def test_legacy_plan_alias(self):
        self.school.has_used_trial = True
        self.school.save()
        sub = make_sub(self.school, first=False)
        result = sub.renew(plan='monthly_classic', payment_amount=10_000)
        self.assertEqual(result['plan'], 'classic')
        self.assertEqual(result['duration_months'], 1)


class ParrainageTests(TestCase):

    def setUp(self):
        self.parrain = make_school("École Parrain", "parrain")
        self.ecole1 = make_school("École 1", "ecole1")
        self.ecole2 = make_school("École 2", "ecole2")
        self.ecole3 = make_school("École 3", "ecole3")

    def test_code_genere(self):
        self.assertEqual(len(self.parrain.referral_code), 8)

    def test_parrainage_valide(self):
        success, _ = Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        self.assertTrue(success)
        self.parrain.refresh_from_db()
        self.assertEqual(self.parrain.referral_count, 1)

    def test_creation_manuelle_admin_synchronise_le_filleul(self):
        """Parrainage créé via le panel admin : referred_by + compteur à jour."""
        Referral.objects.create(referrer=self.parrain, referred=self.ecole1)
        self.ecole1.refresh_from_db()
        self.parrain.refresh_from_db()
        self.assertEqual(self.ecole1.referred_by, self.parrain)
        self.assertEqual(self.parrain.referral_count, 1)

    def test_une_ecole_ne_peut_etre_parrainee_une_seule_fois(self):
        """Panel admin : 2e parrainage valide d'une même école → refusé."""
        from django.db import IntegrityError, transaction

        Referral.objects.create(referrer=self.parrain, referred=self.ecole1)
        # Contrainte partielle DB : un seul is_valid=True par filleul
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                Referral.objects.create(referrer=self.ecole2, referred=self.ecole1)

    def test_clean_refuse_re_parrainage_avec_message_clair(self):
        """Referral.clean() : message lisible dans le panel Django."""
        from django.core.exceptions import ValidationError

        Referral.objects.create(referrer=self.parrain, referred=self.ecole1)
        double = Referral(referrer=self.ecole2, referred=self.ecole1)
        with self.assertRaises(ValidationError) as ctx:
            double.clean()
        self.assertIn('déjà parrainée', str(ctx.exception))

        # Le premier parrain n'est pas écrasé par une tentative ultérieure
        self.ecole1.refresh_from_db()
        self.assertEqual(self.ecole1.referred_by, self.parrain)

    def test_clean_refuse_auto_parrainage(self):
        from django.core.exceptions import ValidationError

        auto = Referral(referrer=self.parrain, referred=self.parrain)
        with self.assertRaises(ValidationError):
            auto.clean()

    def test_invalidation_libere_le_compteur_pas_le_lien(self):
        """is_valid=False → le compteur du parrain retombe, referred_by conservé."""
        Referral.objects.create(referrer=self.parrain, referred=self.ecole1)
        row = Referral.objects.get(referrer=self.parrain, referred=self.ecole1)
        row.is_valid = False
        row.save()
        self.parrain.refresh_from_db()
        self.assertEqual(self.parrain.referral_count, 0)
        self.ecole1.refresh_from_db()
        self.assertEqual(self.ecole1.referred_by, self.parrain)

    def test_auto_parrainage_interdit(self):
        success, msg = Referral.apply_referral(self.parrain.referral_code, self.parrain)
        self.assertFalse(success)
        self.assertIn("elle-même", msg)

    def test_bonus_apres_3(self):
        Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        Referral.apply_referral(self.parrain.referral_code, self.ecole2)
        Referral.apply_referral(self.parrain.referral_code, self.ecole3)
        self.parrain.refresh_from_db()
        self.assertEqual(self.parrain.referral_count, 3)
        self.assertFalse(self.parrain.has_referral_bonus)
        self.assertTrue(self.parrain.referral_progress['ready_to_claim'])
        ok, _ = self.parrain.claim_referral_bonus()
        self.assertTrue(ok)
        self.parrain.refresh_from_db()
        self.assertTrue(self.parrain.has_referral_bonus)
        sub = make_sub(self.parrain, first=False)
        plans = sub.get_available_plans()
        self.assertTrue(plans['classic_12']['is_promo'])
        self.assertEqual(plans['classic_12']['price'], 70_000)

    def test_early_adopter_sans_bonus_parrainage_pas_de_promo(self):
        """Early adopter seul → annuel standard 120k, pas le bonus parrainage."""
        school = make_school("Early Alone", "early-alone")
        school.is_early_adopter = True
        school.has_referral_bonus = False
        school.save(update_fields=['is_early_adopter', 'has_referral_bonus'])
        sub = make_sub(school, first=False)
        plans = sub.get_available_plans()
        self.assertFalse(plans['classic_12']['is_promo'])
        self.assertEqual(plans['classic_12']['price'], 84_000)

    def test_barre_progression(self):
        Referral.apply_referral(self.parrain.referral_code, self.ecole1)
        Referral.apply_referral(self.parrain.referral_code, self.ecole2)
        self.parrain.refresh_from_db()
        progress = self.parrain.referral_progress
        self.assertEqual(progress['count'], 2)
        self.assertEqual(progress['percent'], 67)

    def test_sync_apres_creation_directe_admin(self):
        """Parrainages créés hors apply_referral (ex. admin) doivent compter."""
        Referral.objects.create(referrer=self.parrain, referred=self.ecole1, is_valid=True)
        Referral.objects.create(referrer=self.parrain, referred=self.ecole2, is_valid=True)
        Referral.objects.create(referrer=self.parrain, referred=self.ecole3, is_valid=True)
        self.parrain.refresh_from_db()
        self.assertEqual(self.parrain.referral_count, 3)
        progress = self.parrain.referral_progress
        self.assertEqual(progress['count'], 3)
        self.assertTrue(progress['ready_to_claim'])

    def test_heal_compteur_desynchronise(self):
        Referral.objects.create(referrer=self.parrain, referred=self.ecole1, is_valid=True)
        # Simule un compteur obsolète
        School.objects.filter(pk=self.parrain.pk).update(referral_count=0)
        self.parrain.refresh_from_db()
        self.assertEqual(self.parrain.referral_count, 0)
        progress = self.parrain.referral_progress
        self.assertEqual(progress['count'], 1)
        self.parrain.refresh_from_db()
        self.assertEqual(self.parrain.referral_count, 1)


class EarlyAdopterTests(TestCase):

    def test_20_premieres(self):
        schools = [
            School.objects.create(name=f"École {i}", subdomain=f"ecole-{i}")
            for i in range(20)
        ]
        for s in schools:
            self.assertTrue(s.is_early_adopter)

    def test_21eme(self):
        for i in range(20):
            School.objects.create(name=f"École {i}", subdomain=f"ecole-{i}")
        late = School.objects.create(name="École Tardive", subdomain="tardive")
        self.assertFalse(late.is_early_adopter)
