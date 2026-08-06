"""
EduCore – Tests étape 5d : Super Admin Central
"""
import uuid
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from schools.models import School, Subscription, Referral, SubscriptionPayment
from students.models import Niveau, Classe, Student
from finances.models import FeeType, Transaction
from superadmin.services import (
    get_global_stats,
    get_schools_list,
    get_platform_payments,
    activate_subscription_manually,
    trigger_backup,
    list_backups,
)

User = get_user_model()


def make_school(name="École Test", subdomain="test"):
    s = School.objects.create(name=name, subdomain=subdomain)
    Subscription.objects.create(
        school=s, plan='classic', duration_months=1,
        end_date=timezone.now() + timedelta(days=30),
        amount_paid=20000,
    )
    return s


def make_super_admin():
    return User.objects.create_user(
        username='superadmin', password='test1234',
        role='super_admin', is_superuser=True,
    )


def make_transaction(school, student, fee_type, user, amount=20000):
    return Transaction.objects.create(
        school=school, student=student, fee_type=fee_type,
        amount=amount, payment_method='cash', recorded_by=user,
        receipt_number=f'REC-{uuid.uuid4().hex[:8]}',
        hash=uuid.uuid4().hex * 2,
        status='confirmed',
    )


# ─────────────────────────────────────────────
# Tests Statistiques Globales
# ─────────────────────────────────────────────
class GlobalStatsTests(TestCase):

    def setUp(self):
        self.s1 = make_school("École 1", "ecole1")
        self.s2 = make_school("École 2", "ecole2")
        self.s3 = make_school("École 3", "ecole3")

    def test_stats_retourne_dict(self):
        data = get_global_stats()
        self.assertIsInstance(data, dict)

    def test_sections_requises(self):
        data = get_global_stats()
        for key in ['ecoles', 'revenus', 'plans', 'eleves', 'parrainage', 'alertes']:
            self.assertIn(key, data)

    def test_total_ecoles_correct(self):
        data = get_global_stats()
        self.assertEqual(data['ecoles']['total'], 3)

    def test_ecoles_actives_correct(self):
        data = get_global_stats()
        self.assertEqual(data['ecoles']['actives'], 3)

    def test_ecole_expiree_comptee(self):
        s4 = make_school("École Expirée", "expiree")
        s4.subscription.end_date = timezone.now() - timedelta(days=10)
        s4.subscription.save()
        data = get_global_stats()
        self.assertGreater(data['ecoles']['expirees'], 0)

    def test_ecole_en_grace_comptee(self):
        s4 = make_school("École Grâce", "grace")
        s4.subscription.end_date = timezone.now() - timedelta(days=3)
        s4.subscription.save()
        data = get_global_stats()
        self.assertGreater(data['ecoles']['en_grace'], 0)

    def test_revenus_mrr(self):
        data = get_global_stats()
        # 3 écoles monthly_classic à 20000 chacune
        self.assertEqual(data['revenus']['mrr'], 60000.0)

    def test_early_adopters_comptes(self):
        data = get_global_stats()
        self.assertEqual(data['ecoles']['early_adopters'], 3)

    def test_slots_promo_restants(self):
        data = get_global_stats()
        self.assertEqual(data['parrainage']['slots_promo_restants'], 17)


# ─────────────────────────────────────────────
# Tests Liste des Écoles
# ─────────────────────────────────────────────
class SchoolsListTests(TestCase):

    def setUp(self):
        self.s1 = make_school("Lycée Bilingue", "lycee-bilingue")
        self.s2 = make_school("Collège Paul", "college-paul")
        self.s3 = make_school("École Expired", "expired")
        self.s3.subscription.end_date = timezone.now() - timedelta(days=10)
        self.s3.subscription.save()

    def test_liste_toutes_ecoles(self):
        data = get_schools_list()
        self.assertEqual(data['total'], 3)

    def test_recherche_par_nom(self):
        data = get_schools_list(search='Lycée')
        self.assertEqual(data['total'], 1)
        self.assertEqual(data['results'][0]['name'], 'Lycée Bilingue')

    def test_filtre_actives(self):
        data = get_schools_list(status='active')
        self.assertEqual(data['total'], 2)

    def test_filtre_expirees(self):
        data = get_schools_list(status='expired')
        self.assertEqual(data['total'], 1)

    def test_pagination(self):
        data = get_schools_list(page=1, page_size=2)
        self.assertEqual(len(data['results']), 2)
        self.assertEqual(data['pages'], 2)

    def test_result_contient_subscription(self):
        data = get_schools_list()
        for school in data['results']:
            self.assertIn('subscription', school)

    def test_filtre_plan(self):
        # Mettre une école en annual
        self.s2.subscription.plan = 'annual_standard'
        self.s2.subscription.save()
        data = get_schools_list(plan='annual_standard')
        self.assertEqual(data['total'], 1)


# ─────────────────────────────────────────────
# Paiements plateforme
# ─────────────────────────────────────────────
class PlatformPaymentsTests(TestCase):

    def setUp(self):
        self.school = make_school("École Pay", "ecole-pay")
        SubscriptionPayment.objects.create(
            purpose='renewal',
            school=self.school,
            plan='classic',
            duration_months=6,
            amount=96000,
            reference='ref-pay-1',
            status='complete',
        )
        SubscriptionPayment.objects.create(
            purpose='signup',
            school=self.school,
            plan='classic',
            duration_months=1,
            amount=20000,
            reference='ref-pay-pending',
            status='pending',
        )

    def test_liste_paiements_ecole(self):
        data = get_platform_payments(school_id=self.school.id)
        self.assertEqual(data['total'], 2)
        self.assertEqual(data['results'][0]['school']['name'], 'École Pay')

    def test_filtre_statut(self):
        data = get_platform_payments(school_id=self.school.id, status='complete')
        self.assertEqual(data['total'], 1)
        self.assertEqual(data['results'][0]['amount'], 96000)

    def test_recherche_reference(self):
        data = get_platform_payments(search='ref-pay-1')
        self.assertEqual(data['total'], 1)


# ─────────────────────────────────────────────
# Tests Activation Manuelle
# ─────────────────────────────────────────────
class ManualActivationTests(TestCase):

    def setUp(self):
        self.school      = make_school("École Manuelle", "manuelle")
        self.super_admin = make_super_admin()

    def test_activation_nouvelle_ecole(self):
        # Supprimer l'abonnement existant
        self.school.subscription.delete()
        result = activate_subscription_manually(
            school=self.school, plan='classic', duration_months=1,
            duration_days=30, activated_by=self.super_admin,
        )
        self.assertIn('end_date', result)
        self.assertEqual(result['plan'], 'classic')
        self.assertTrue(result['created'])

    def test_activation_prolonge_abonnement(self):
        end_avant = self.school.subscription.end_date
        result = activate_subscription_manually(
            school=self.school, plan='annual_standard',
            duration_days=365, activated_by=self.super_admin,
        )
        self.school.subscription.refresh_from_db()
        self.assertGreater(self.school.subscription.end_date, end_avant)

    def test_activation_avec_notes(self):
        activate_subscription_manually(
            school=self.school, plan='classic', duration_months=1,
            duration_days=30, activated_by=self.super_admin,
            notes='Test activation manuelle',
        )
        self.school.subscription.refresh_from_db()
        self.assertIn('Test activation manuelle', self.school.subscription.notes)

    def test_activation_reactiver_expire(self):
        sub = self.school.subscription
        sub.end_date = timezone.now() - timedelta(days=10)
        sub.is_active = False
        sub.save()

        result = activate_subscription_manually(
            school=self.school, plan='classic', duration_months=1,
            duration_days=30, activated_by=self.super_admin,
        )
        sub.refresh_from_db()
        self.assertTrue(sub.is_active)
        self.assertGreater(sub.end_date, timezone.now())

    def test_tous_les_plans_disponibles(self):
        for plan in ['monthly_classic', 'monthly_loyalty', 'annual_standard', 'annual_promo', 'loyalty']:
            school = make_school(f"École {plan}", f"ecole-{plan}")
            result = activate_subscription_manually(
                school=school, plan=plan,
                duration_days=30, activated_by=self.super_admin,
            )
            self.assertIn('end_date', result)
            sub = school.subscription
            sub.refresh_from_db()
            self.assertEqual(sub.plan, 'classic')


# ─────────────────────────────────────────────
# Tests Backups
# ─────────────────────────────────────────────
class BackupTests(TestCase):

    def test_backup_requires_postgresql(self):
        """Sous SQLite (tests), le backup doit échouer clairement — pas de succès simulé."""
        result = trigger_backup(backup_type='full')
        self.assertFalse(result['success'])
        self.assertIn('error', result)
        self.assertIn('full', result['filename'])

    def test_backup_finances_fails_without_postgres(self):
        result = trigger_backup(backup_type='finances')
        self.assertFalse(result['success'])
        self.assertIn('finances', result['filename'])

    def test_backup_schools_fails_without_postgres(self):
        result = trigger_backup(backup_type='schools')
        self.assertFalse(result['success'])
        self.assertIn('schools', result['filename'])

    def test_list_backups_returns_list(self):
        backups = list_backups()
        self.assertIsInstance(backups, list)

    def test_backup_contient_timestamp(self):
        result = trigger_backup(backup_type='full')
        self.assertIn('timestamp', result)
        self.assertEqual(len(result['timestamp']), 15)  # YYYYMMDD_HHMMSS

    def test_missing_pg_dump_fails(self):
        from unittest.mock import patch
        fake_db = {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': 'educore_db',
            'USER': 'u',
            'PASSWORD': 'p',
            'HOST': 'localhost',
            'PORT': '5432',
        }
        with override_settings(DATABASES={'default': fake_db}):
            with patch('shutil.which', return_value=None):
                result = trigger_backup(backup_type='full')
        self.assertFalse(result['success'])
        self.assertIn('pg_dump', result['error'])


# ─────────────────────────────────────────────
# Tests Permission Super Admin
# ─────────────────────────────────────────────
class SuperAdminPermissionTests(TestCase):

    def setUp(self):
        self.super_admin = make_super_admin()
        self.admin = User.objects.create_user(
            username='admin_ecole', password='test',
            role='admin',
        )

    def test_super_admin_a_permission(self):
        from superadmin.permissions import IsSuperAdmin
        from unittest.mock import MagicMock
        perm    = IsSuperAdmin()
        request = MagicMock()
        request.user = self.super_admin
        self.assertTrue(perm.has_permission(request, None))

    def test_admin_ecole_na_pas_permission(self):
        from superadmin.permissions import IsSuperAdmin
        from unittest.mock import MagicMock
        perm    = IsSuperAdmin()
        request = MagicMock()
        request.user = self.admin
        self.assertFalse(perm.has_permission(request, None))

    def test_superuser_django_a_permission(self):
        from superadmin.permissions import IsSuperAdmin
        from unittest.mock import MagicMock
        perm    = IsSuperAdmin()
        request = MagicMock()
        request.user = self.super_admin
        request.user.is_superuser = True
        self.assertTrue(perm.has_permission(request, None))
