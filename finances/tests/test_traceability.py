"""
EduCore – Tests du service de traçabilité (étape 5)
"""
import os
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from schools.models import School, Subscription
from students.models import Student, Classe, Niveau
from finances.models import FeeType, Transaction
from finances.services.transaction_service import TransactionService
from finances.tests.keys import ensure_test_rsa_keys
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

TEST_KEYS_DIR = '/tmp/educore_keys'


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS_DIR}/public_key.pem',
)
class TraceabilityServiceTests(TestCase):

    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS_DIR)
        self.school = School.objects.create(name="Lycée Test", subdomain="lycee-test")
        Subscription.objects.create(
            school=self.school, plan='monthly_classic',
            end_date=timezone.now() + timedelta(days=30),
        )
        from accounts.models import UserSchool
        self.user = User.objects.create_user(
            username='caissier', password='test1234', role='readonly',
        )
        UserSchool.objects.create(user=self.user, school=self.school, role='accountant')
        self.niveau = Niveau.objects.create(school=self.school, nom='Terminale', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='Tle A', niveau=self.niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='2026-001',
            nom='DUPONT', prenom='Jean', classe=self.classe,
        )
        self.fee_type = FeeType.objects.create(
            school=self.school, name='Scolarité T1', amount=50000,
        )

    def test_create_transaction_signs_with_rsa(self):
        """Une transaction créée doit avoir un hash et une signature RSA valides."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        self.assertEqual(tx.previous_hash, 'GENESIS')
        self.assertEqual(len(tx.hash), 64)  # SHA-256 hex = 64 caractères
        self.assertFalse(tx.signature.startswith('NO_KEY'))
        self.assertFalse(tx.signature.startswith('ERROR'))
        self.assertEqual(tx.status, 'confirmed')
        self.assertTrue(tx.receipt_number.startswith(f'REC-{self.school.id}-'))

    def test_chain_links_correctly(self):
        """La 2e transaction doit pointer vers le hash de la 1ère."""
        tx1 = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        tx2 = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=30000, payment_method='mobile_money', recorded_by=self.user,
        )
        self.assertEqual(tx2.previous_hash, tx1.hash)

    def test_verify_single_valid_receipt(self):
        """Un reçu valide doit passer la vérification (hash + signature)."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        result = TransactionService.verify_single(tx.uuid)
        self.assertTrue(result['valid'])
        self.assertTrue(result['hash_valid'])
        self.assertTrue(result['signature_valid'])
        self.assertEqual(result['receipt_number'], tx.receipt_number)

    def test_verify_detects_tampered_hash(self):
        """Si le payload est modifié en base, la vérification doit échouer."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        # Simuler une falsification directe en base (bypass append-only)
        Transaction.unrestricted.filter(pk=tx.pk).update(
            payload_json=tx.payload_json.replace('50000', '999999')
        )
        result = TransactionService.verify_single(tx.uuid)
        self.assertFalse(result['hash_valid'])
        self.assertFalse(result['valid'])

    def test_verify_chain_detects_break(self):
        """La vérification de chaîne doit détecter une rupture de previous_hash."""
        tx1 = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        tx2 = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=30000, payment_method='cash', recorded_by=self.user,
        )
        # Casser la chaîne (bypass append-only pour le test)
        Transaction.unrestricted.filter(pk=tx2.pk).update(previous_hash='HASH_BIDON')

        result = TransactionService.verify_chain(self.school)
        self.assertFalse(result['valid'])
        self.assertTrue(any('Rupture de chaîne' in e['error'] for e in result['errors']))

    def test_verify_chain_valid_when_untouched(self):
        """Une chaîne non modifiée doit être 100% valide."""
        for i in range(3):
            TransactionService.create(
                school=self.school, student=self.student, fee_type=self.fee_type,
                amount=10000 * (i + 1), payment_method='cash', recorded_by=self.user,
            )
        result = TransactionService.verify_chain(self.school)
        self.assertTrue(result['valid'])
        self.assertEqual(result['checked'], 3)
        self.assertEqual(len(result['errors']), 0)

    def test_cancel_creates_corrective_transaction(self):
        """L'annulation doit créer une transaction corrective négative, jamais supprimer."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        corrective = TransactionService.cancel(tx, cancelled_by=self.user, reason="Erreur de saisie")

        tx.refresh_from_db()
        self.assertEqual(tx.status, 'cancelled')
        self.assertEqual(tx.cancelled_by_tx, corrective)
        self.assertEqual(corrective.amount, -50000)
        # L'originale existe toujours en base (append-only)
        self.assertTrue(Transaction.objects.filter(pk=tx.pk).exists())

    def test_cannot_cancel_twice(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        TransactionService.cancel(tx, cancelled_by=self.user)
        tx.refresh_from_db()
        with self.assertRaises(ValueError):
            TransactionService.cancel(tx, cancelled_by=self.user)

    def test_confirmed_transaction_is_immutable(self):
        """Une transaction confirmée ne doit pas pouvoir être modifiée directement."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        tx.amount = 999999
        with self.assertRaises(ValueError):
            tx.save()
