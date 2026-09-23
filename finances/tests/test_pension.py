"""
Tests pension / tranches / soldes partiels.
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient

from accounts.models import UserSchool
from finances.models import FeeType
from finances.services.pension import (
    payable_fee_types_qs,
    remaining_for_fee,
    resolve_fee_amount,
    student_fee_balances,
    sync_fee_class_amounts,
    sync_fee_niveau_amounts,
    sync_pension_installments,
)
from finances.services.transaction_service import TransactionService
from finances.tests.keys import ensure_test_rsa_keys
from schools.models import School, Subscription
from students.models import CatalogLevel, CatalogVariant, Classe, Niveau, Student

User = get_user_model()
TEST_KEYS_DIR = '/tmp/educore_keys_pension'


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS_DIR}/public_key.pem',
)
class PensionInstallmentsTests(TestCase):

    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS_DIR)
        self.school = School.objects.create(
            name='Collège Test Pension',
            subdomain='ctp',
            city='Douala',
            country='Cameroun',
        )
        Subscription.objects.create(
            school=self.school, plan='classic', duration_months=1,
            end_date=timezone.now() + timedelta(days=30),
        )
        self.admin = User.objects.create_user(
            username='admin_pension', password='test1234', role='readonly',
        )
        UserSchool.objects.create(user=self.admin, school=self.school, role='admin')
        self.niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='6ème A', niveau=self.niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='P-001',
            nom='TEST', prenom='Eleve', classe=self.classe, sexe='M',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)
        # Simuler le middleware tenant
        self.client.defaults['HTTP_X_SCHOOL_ID'] = str(self.school.id)

    def _attach_school(self, request):
        request.school = self.school
        return request

    def test_sync_tranches_sum_must_match(self):
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        with self.assertRaises(Exception):
            sync_pension_installments(pension, [
                {'name': 'T1', 'amount': '100000', 'sort_order': 1},
                {'name': 'T2', 'amount': '100000', 'sort_order': 2},
            ])

    def test_three_tranches_and_partial_payment(self):
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_pension_installments(pension, [
            {'name': '1ère tranche', 'amount': '100000', 'sort_order': 1},
            {'name': '2ème tranche', 'amount': '100000', 'sort_order': 2},
            {'name': '3ème tranche', 'amount': '100000', 'sort_order': 3},
        ])
        pension.refresh_from_db()
        self.assertEqual(pension.installments.filter(is_active=True).count(), 3)
        self.assertFalse(pension.is_payable())

        t1 = pension.installments.get(name='1ère tranche')
        self.assertTrue(t1.is_payable())

        payable = list(payable_fee_types_qs(self.school))
        payable_ids = {f.id for f in payable}
        self.assertIn(t1.id, payable_ids)
        self.assertNotIn(pension.id, payable_ids)

        TransactionService.create(
            school=self.school,
            student=self.student,
            fee_type=t1,
            amount=Decimal('30000'),
            payment_method='cash',
            recorded_by=self.admin,
        )
        rem = remaining_for_fee(self.school, self.student, t1)
        self.assertEqual(rem, Decimal('70000.00'))

        TransactionService.create(
            school=self.school,
            student=self.student,
            fee_type=t1,
            amount=Decimal('70000'),
            payment_method='cash',
            recorded_by=self.admin,
        )
        self.assertEqual(remaining_for_fee(self.school, self.student, t1), Decimal('0.00'))

        balances = student_fee_balances(self.school, self.student)
        t1_bal = next(b for b in balances if b['fee_type_id'] == t1.id)
        self.assertEqual(t1_bal['remaining'], '0.00')
        self.assertTrue(t1_bal['is_settled'])

    def test_api_create_pension_with_installments(self):
        # Force school on request via patching view is hard; use model path + serializer
        from finances.serializers import FeeTypeSerializer
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post('/api/finances/fees/')
        request.school = self.school
        request.user = self.admin

        ser = FeeTypeSerializer(
            data={
                'name': 'Pension annuelle',
                'amount': '300000',
                'category': 'pension',
                'installments': [
                    {'name': 'T1', 'amount': '100000', 'sort_order': 1},
                    {'name': 'T2', 'amount': '100000', 'sort_order': 2},
                    {'name': 'T3', 'amount': '100000', 'sort_order': 3},
                ],
            },
            context={'request': request},
        )
        self.assertTrue(ser.is_valid(), ser.errors)
        obj = ser.save(school=self.school)
        self.assertEqual(obj.installments.count(), 3)
        self.assertEqual(obj.display_name, 'Pension annuelle')
        t1 = obj.installments.get(sort_order=1)
        self.assertEqual(t1.display_name, 'Pension annuelle — T1')

    def test_cannot_pay_parent_pension(self):
        from finances.serializers import CreateTransactionSerializer
        from rest_framework.test import APIRequestFactory

        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': '150000', 'sort_order': 1},
            {'name': 'T2', 'amount': '150000', 'sort_order': 2},
        ])

        factory = APIRequestFactory()
        request = factory.post('/api/finances/transactions/')
        request.school = self.school
        request.user = self.admin

        ser = CreateTransactionSerializer(
            data={
                'student_id': self.student.id,
                'fee_type_id': pension.id,
                'amount': '50000',
                'payment_method': 'cash',
            },
            context={'request': request},
        )
        self.assertFalse(ser.is_valid())
        self.assertIn('fee_type_id', ser.errors)

    def test_niveau_amount_override_scales_installments(self):
        niveau5 = Niveau.objects.create(school=self.school, nom='5ème', ordre=2)
        classe5 = Classe.objects.create(school=self.school, nom='5ème A', niveau=niveau5)
        student5 = Student.objects.create(
            school=self.school, matricule='P-005',
            nom='CINQ', prenom='Eleve', classe=classe5, sexe='F',
        )
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': '100000', 'sort_order': 1},
            {'name': 'T2', 'amount': '100000', 'sort_order': 2},
            {'name': 'T3', 'amount': '100000', 'sort_order': 3},
        ])
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': niveau5.id, 'amount': '240000'},
        ])
        t1 = pension.installments.get(sort_order=1)
        # 6ème (défaut) : 100000 ; 5ème : 80000 (proportion 240/300)
        self.assertEqual(resolve_fee_amount(t1, student=self.student), Decimal('100000'))
        self.assertEqual(resolve_fee_amount(t1, student=student5), Decimal('80000.00'))
        self.assertEqual(
            remaining_for_fee(self.school, student5, t1),
            Decimal('80000.00'),
        )

    def test_serializer_saves_niveau_amounts(self):
        from finances.serializers import FeeTypeSerializer
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post('/api/finances/fees/')
        request.school = self.school
        request.user = self.admin

        ser = FeeTypeSerializer(
            data={
                'name': 'Pension annuelle',
                'amount': '300000',
                'category': 'pension',
                'niveau_amounts': [
                    {'niveau_id': self.niveau.id, 'amount': '280000'},
                ],
            },
            context={'request': request},
        )
        self.assertTrue(ser.is_valid(), ser.errors)
        obj = ser.save(school=self.school)
        self.assertEqual(obj.niveau_amounts.count(), 1)
        row = obj.niveau_amounts.get()
        self.assertEqual(row.niveau_id, self.niveau.id)
        self.assertEqual(row.amount, Decimal('280000'))
        self.assertEqual(
            resolve_fee_amount(obj, student=self.student),
            Decimal('280000'),
        )

    def test_stream_class_amount_override(self):
        """Arts/Science streams use per-class amounts; ABC uses niveau."""
        level, _ = CatalogLevel.objects.get_or_create(
            code='form5_test',
            defaults={
                'system': 'en', 'cycle': 'first', 'track': 'general',
                'label': 'Form 5', 'ordre': 150, 'group_mode': 'none',
                'variant_mode': 'required',
            },
        )
        arts, _ = CatalogVariant.objects.get_or_create(
            level=level, code='ARTS',
            defaults={'label': 'Arts', 'bloc': 'stream', 'ordre': 1},
        )
        science, _ = CatalogVariant.objects.get_or_create(
            level=level, code='SCIENCE',
            defaults={'label': 'Science', 'bloc': 'stream', 'ordre': 2},
        )
        niveau_f5 = Niveau.objects.create(
            school=self.school, nom='Form 5', ordre=10, catalog_level=level,
        )
        classe_arts = Classe.objects.create(
            school=self.school, nom='F5 Arts', niveau=niveau_f5,
            catalog_level=level, catalog_variant=arts,
        )
        classe_sci = Classe.objects.create(
            school=self.school, nom='F5 Science', niveau=niveau_f5,
            catalog_level=level, catalog_variant=science,
        )
        student_arts = Student.objects.create(
            school=self.school, matricule='P-ART',
            nom='ARTS', prenom='Eleve', classe=classe_arts, sexe='F',
        )
        student_sci = Student.objects.create(
            school=self.school, matricule='P-SCI',
            nom='SCI', prenom='Eleve', classe=classe_sci, sexe='M',
        )
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': niveau_f5.id, 'amount': '250000'},
        ])
        sync_fee_class_amounts(pension, [
            {'classe_id': classe_arts.id, 'amount': '220000'},
        ])
        # Arts : override classe ; Science : montant niveau
        self.assertEqual(
            resolve_fee_amount(pension, student=student_arts),
            Decimal('220000'),
        )
        self.assertEqual(
            resolve_fee_amount(pension, student=student_sci),
            Decimal('250000'),
        )
        # Classe ABC : montant niveau ignoré pour class_amounts
        with self.assertRaises(Exception):
            sync_fee_class_amounts(pension, [
                {'classe_id': self.classe.id, 'amount': '100000'},
            ])

    def test_installment_due_and_inscription_debtor(self):
        from finances.services.pension import (
            matches_payment_filter,
            student_payment_snapshot,
            sync_pension_installments,
        )

        FeeType.objects.create(
            school=self.school,
            name='Inscription',
            amount=Decimal('15000'),
            category=FeeType.CATEGORY_INSCRIPTION,
        )
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_pension_installments(pension, [
            {
                'name': 'T1', 'amount': '100000', 'sort_order': 1,
                'due_month': 9, 'due_year': 2020,
            },
            {
                'name': 'T2', 'amount': '200000', 'sort_order': 2,
                'due_month': 12, 'due_year': 2099,
            },
        ])
        t1 = pension.installments.get(sort_order=1)
        self.assertEqual(t1.due_month, 9)
        self.assertEqual(t1.due_year, 2020)

        snap = student_payment_snapshot(self.school, self.student)
        self.assertTrue(snap['is_debtor'])
        self.assertEqual(snap['status'], 'unpaid')
        self.assertTrue(matches_payment_filter(snap, 'debtor'))
        self.assertTrue(matches_payment_filter(snap, 'inscription_unpaid'))
        self.assertFalse(matches_payment_filter(snap, 'clear'))

        # T2 future : pas encore exigible → reste dû courant = inscription + T1
        self.assertGreater(snap['currently_due_remaining'], Decimal('100000'))
