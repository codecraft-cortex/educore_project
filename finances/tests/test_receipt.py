"""
EduCore – Tests de génération de reçus PDF
"""
import re

from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from schools.models import School, Subscription
from students.models import Student, Classe, Niveau
from finances.models import FeeType
from finances.services.transaction_service import TransactionService
from finances.receipt import (
    generate_receipt_pdf,
    _labels,
    _is_english,
    _remaining_for_fee,
    _contact_block,
    _payment_code,
)
from finances.tests.keys import ensure_test_rsa_keys
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet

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
            name="Lycée Bilingue de Yaoundé",
            subdomain="lbye",
            city="Yaoundé",
            country="Cameroun",
            phone="699000000",
            email="contact@lbye.test",
            education_system='fr',
        )
        Subscription.objects.create(
            school=self.school, plan='classic', duration_months=1,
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
            nom='DUPONT', prenom='Jean', classe=self.classe, sexe='M',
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
        self.assertGreater(len(pdf_bytes), 1000)
        self.assertEqual(pdf_bytes[:4], b'%PDF')
        self.assertRegex(pdf_bytes, rb'/MediaBox\s*\[\s*0\s+0\s+595\.\d+\s+841\.\d+')
        self.assertEqual(len(re.findall(rb'/Type\s*/Page[^s]', pdf_bytes)), 1)
        self.assertFalse(_is_english(self.school, self.student))
        self.assertEqual(
            _labels(False)['republic'],
            'REPUBLIQUE DEMOCRATIQUE DU CAMEROUN',
        )
        self.assertRegex(_payment_code(tx), r'^[0-9A-F]{4}-[0-9A-F]{4}$')

    def test_anglophone_republic_header(self):
        self.school.education_system = 'en'
        self.school.name = 'Government Bilingual High School'
        self.school.save(update_fields=['education_system', 'name'])
        self.assertTrue(_is_english(self.school, self.student))
        self.assertEqual(
            _labels(True)['republic'],
            'DEMOCRATIC REPUBLIC OF CAMEROON',
        )
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=10000, payment_method='cash', recorded_by=self.user,
        )
        pdf_bytes = generate_receipt_pdf(tx)
        self.assertEqual(pdf_bytes[:4], b'%PDF')
        self.assertIn('RECEIPT', _labels(True)['receipt'])
        self.assertEqual(_labels(True)['student'], 'STUDENT')

    def test_contact_block_uses_country_city_email_phone(self):
        style = ParagraphStyle('t', parent=getSampleStyleSheet()['Normal'])
        lines = _contact_block(self.school, style)
        text = ' | '.join(p.text for p in lines)
        self.assertIn('Cameroun', text)
        self.assertIn('Yaoundé', text)
        self.assertIn('contact@lbye.test', text)
        self.assertIn('699000000', text)

    def test_remaining_balance_after_partial_payment(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=20000, payment_method='cash', recorded_by=self.user,
        )
        remaining = _remaining_for_fee(tx)
        self.assertEqual(remaining, 30000)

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
        self.assertIn('PROVISOIRE', _labels(False)['provisional'])
