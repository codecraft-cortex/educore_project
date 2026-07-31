"""
EduCore – Tests de génération de reçus PDF
"""
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from schools.models import School, Subscription
from students.models import Student, Classe, Niveau
from finances.models import FeeType
from finances.services.transaction_service import TransactionService
from finances.receipt import generate_receipt_pdf
from finances.tests.keys import ensure_test_rsa_keys

User = get_user_model()
TEST_KEYS_DIR = '/tmp/educore_keys'


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS_DIR}/public_key.pem',
)
class ReceiptPDFTests(TestCase):

    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS_DIR)
        self.school = School.objects.create(
            name="Lycée Bilingue de Yaoundé", subdomain="lbye", city="Yaoundé", phone="699000000"
        )
        Subscription.objects.create(
            school=self.school, plan='monthly_classic',
            end_date=timezone.now() + timedelta(days=30),
        )
        from accounts.models import UserSchool
        self.user = User.objects.create_user(
            username='caissier', password='test1234',
            role='readonly',
            first_name='Paul', last_name='Mbarga',
        )
        UserSchool.objects.create(user=self.user, school=self.school, role='accountant')
        self.niveau = Niveau.objects.create(school=self.school, nom='Terminale', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='Tle A', niveau=self.niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='2026-001',
            nom='DUPONT', prenom='Jean', classe=self.classe,
        )
        self.fee_type = FeeType.objects.create(
            school=self.school, name='Scolarité Trimestre 1', amount=50000,
        )

    def test_generate_pdf_for_signed_transaction(self):
        """Le PDF doit se générer sans erreur pour une transaction signée RSA."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
        )
        pdf_bytes = generate_receipt_pdf(tx)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertGreater(len(pdf_bytes), 1000)  # Un vrai PDF fait plusieurs Ko
        self.assertEqual(pdf_bytes[:4], b'%PDF')  # Signature de fichier PDF

    @override_settings(
        DEBUG=True,
        EDUCORE_PRIVATE_KEY_PATH='/tmp/nonexistent/private.pem',
    )
    def test_generate_pdf_for_provisional_transaction(self):
        """Le PDF doit aussi se générer pour une transaction sans clé (mode hors-ligne/dégradé)."""
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=25000, payment_method='mobile_money', recorded_by=self.user,
        )
        self.assertTrue(tx.signature.startswith('NO_KEY'))
        pdf_bytes = generate_receipt_pdf(tx)
        self.assertEqual(pdf_bytes[:4], b'%PDF')
