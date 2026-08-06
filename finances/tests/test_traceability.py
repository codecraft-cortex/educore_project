"""
EduCore – Tests du service de traçabilité
(formule concat + chaîne globale + REVERSAL)
"""
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.db.models import Sum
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
            school=self.school, plan='classic', duration_months=1,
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
        self.student2 = Student.objects.create(
            school=self.school, matricule='2026-002',
            nom='MARTIN', prenom='Alice', classe=self.classe,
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
        self.assertEqual(tx.tx_type, Transaction.TX_TYPE_PAYMENT)
        self.assertIsNone(tx.reverses_tx_id)
        self.assertEqual(len(tx.hash), 64)
        self.assertFalse(tx.signature.startswith('NO_KEY'))
        self.assertFalse(tx.signature.startswith('ERROR'))
        self.assertEqual(tx.status, 'confirmed')
        self.assertTrue(tx.receipt_number.startswith(f'REC-{self.school.id}-'))
        # payload = chaîne canonique (pas du JSON)
        self.assertFalse(tx.payload_json.startswith('{'))
        expected_input = TransactionService.hash_input_from_tx(tx)
        self.assertEqual(tx.payload_json, expected_input)
        self.assertEqual(tx.hash, TransactionService.compute_hash(expected_input))

    def test_hash_formula_includes_required_fields(self):
        """hash_n = SHA256(previous_hash + id + student_id + montant + timestamp + recu)."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        manual = (
            f"{tx.previous_hash}"
            f"{tx.id}"
            f"{tx.student_id}"
            f"{TransactionService.format_amount(tx.amount)}"
            f"{TransactionService.format_timestamp(tx.signed_at)}"
            f"{tx.receipt_number}"
        )
        self.assertEqual(tx.payload_json, manual)
        self.assertEqual(tx.hash, TransactionService.compute_hash(manual))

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

    def test_global_chain_across_students(self):
        """Chaîne globale : previous_hash lie les TX quel que soit l'élève."""
        tx1 = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=10000, payment_method='cash', recorded_by=self.user,
        )
        tx2 = TransactionService.create(
            school=self.school, student=self.student2, fee_type=self.fee_type,
            amount=20000, payment_method='cash', recorded_by=self.user,
        )
        self.assertEqual(tx2.previous_hash, tx1.hash)
        self.assertNotEqual(tx1.student_id, tx2.student_id)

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
        self.assertEqual(result['algorithm'], 'sha256_chain_v2')
        self.assertEqual(result['hash'], tx.hash)
        self.assertEqual(result['previous_hash'], tx.previous_hash)
        self.assertEqual(result['tx_type'], 'payment')
        self.assertIn('signature', result)
        self.assertIn('hash_input', result)
        self.assertEqual(
            result['formula'],
            'hash_n = SHA256(previous_hash + id + student_id + montant + timestamp + recu_numero)',
        )

    def test_verify_by_receipt_number(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        result = TransactionService.verify_lookup(tx.receipt_number)
        self.assertTrue(result['valid'])
        self.assertEqual(result['uuid'], str(tx.uuid))

    def test_verify_detects_tampered_amount(self):
        """Si le montant est modifié en base, la vérification doit échouer."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        Transaction.unrestricted.filter(pk=tx.pk).update(amount=999999)
        result = TransactionService.verify_single(uuid=tx.uuid)
        self.assertFalse(result['hash_valid'])
        self.assertFalse(result['valid'])

    def test_verify_detects_tampered_hash(self):
        """Si le hash stocké est modifié en base, la vérification doit échouer."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        Transaction.unrestricted.filter(pk=tx.pk).update(hash='0' * 64)
        result = TransactionService.verify_single(uuid=tx.uuid)
        self.assertFalse(result['hash_valid'])
        self.assertFalse(result['valid'])

    def test_verify_chain_detects_break(self):
        """La vérification de chaîne doit détecter une rupture de previous_hash."""
        TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        tx2 = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=30000, payment_method='cash', recorded_by=self.user,
        )
        Transaction.unrestricted.filter(pk=tx2.pk).update(previous_hash='HASH_BIDON')

        result = TransactionService.verify_chain(self.school)
        self.assertFalse(result['valid'])
        self.assertTrue(any('Rupture de chaîne' in e['error'] for e in result['errors']))

    def test_verify_chain_valid_when_untouched(self):
        """Une chaîne non modifiée doit être 100% valide (rejeu auditeur)."""
        for i in range(3):
            TransactionService.create(
                school=self.school, student=self.student, fee_type=self.fee_type,
                amount=10000 * (i + 1), payment_method='cash', recorded_by=self.user,
            )
        result = TransactionService.verify_chain(self.school)
        self.assertTrue(result['valid'])
        self.assertEqual(result['checked'], 3)
        self.assertEqual(result['chain_scope'], 'global_per_school')
        self.assertEqual(len(result['errors']), 0)

    def test_cancel_creates_reversal_transaction(self):
        """L'annulation crée une TX REVERSAL référencant l'originale, sans DELETE."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        reversal = TransactionService.cancel(tx, cancelled_by=self.user, reason="Erreur de saisie")

        tx.refresh_from_db()
        self.assertEqual(tx.status, 'cancelled')
        self.assertEqual(tx.cancelled_by_tx, reversal)
        self.assertEqual(reversal.tx_type, Transaction.TX_TYPE_REVERSAL)
        self.assertEqual(reversal.reverses_tx_id, tx.id)
        self.assertEqual(reversal.amount, -50000)
        self.assertEqual(reversal.previous_hash, tx.hash)
        self.assertTrue(Transaction.objects.filter(pk=tx.pk).exists())

        chain = TransactionService.verify_chain(self.school)
        self.assertTrue(chain['valid'])
        self.assertEqual(chain['checked'], 2)

        # Agrégats : après cancel, le solde doit revenir à 0 (pas -50000)
        self.assertEqual(self.student.solde, 0)
        payments = Transaction.objects.for_school(self.school).confirmed_payments()
        self.assertEqual(payments.count(), 0)
        self.assertEqual(payments.aggregate(t=Sum('amount'))['t'] or 0, 0)

    def test_cannot_cancel_twice(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        TransactionService.cancel(tx, cancelled_by=self.user)
        tx.refresh_from_db()
        with self.assertRaises(ValueError):
            TransactionService.cancel(tx, cancelled_by=self.user)

    def test_cannot_cancel_a_reversal(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        reversal = TransactionService.cancel(tx, cancelled_by=self.user)
        with self.assertRaises(ValueError):
            TransactionService.cancel(reversal, cancelled_by=self.user)

    def test_confirmed_transaction_is_immutable(self):
        """Une transaction confirmée ne doit pas pouvoir être modifiée directement."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        tx.amount = 999999
        with self.assertRaises(ValueError):
            tx.save()

    def test_delete_is_forbidden(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        with self.assertRaises(ValueError):
            tx.delete()
