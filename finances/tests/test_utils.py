"""
EduCore – Tests de finances.utils.generate_receipt_number
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone

from schools.models import School
from students.models import Student, Classe, Niveau
from finances.models import FeeType, Transaction
from finances.utils import generate_receipt_number

User = get_user_model()


class GenerateReceiptNumberTests(TestCase):

    def setUp(self):
        self.school = School.objects.create(name="Lycée Test", subdomain="lycee-test")
        self.other_school = School.objects.create(name="Autre Lycée", subdomain="autre")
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

    def _create_tx(self, receipt_number, unique_hash):
        return Transaction.objects.create(
            school=self.school, receipt_number=receipt_number,
            student=self.student, fee_type=self.fee_type, amount=1000,
            recorded_by=self.user, hash=unique_hash,
        )

    def test_format_and_first_sequence(self):
        now = timezone.now()
        expected_prefix = f"REC-{self.school.id}-{now.strftime('%Y%m')}"
        number = generate_receipt_number(self.school)
        self.assertEqual(number, f"{expected_prefix}-00001")

    def test_sequence_increments_with_existing_transactions(self):
        now = timezone.now()
        prefix = f"REC-{self.school.id}-{now.strftime('%Y%m')}"
        self._create_tx(f"{prefix}-00001", unique_hash='h1')
        self._create_tx(f"{prefix}-00002", unique_hash='h2')
        self.assertEqual(generate_receipt_number(self.school), f"{prefix}-00003")

    def test_sequence_is_scoped_per_school(self):
        """Les reçus d'une autre école ne comptent pas dans la séquence."""
        now = timezone.now()
        prefix = f"REC-{self.school.id}-{now.strftime('%Y%m')}"
        other_prefix = f"REC-{self.other_school.id}-{now.strftime('%Y%m')}"
        self._create_tx(f"{prefix}-00001", unique_hash='h1')
        Transaction.objects.create(
            school=self.other_school, receipt_number=f"{other_prefix}-00001",
            student=self.student, fee_type=self.fee_type, amount=1000,
            recorded_by=self.user, hash='other-hash',
        )
        self.assertEqual(generate_receipt_number(self.school), f"{prefix}-00002")
