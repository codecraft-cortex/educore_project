"""Tests accounting summary + isolation."""
from datetime import date
from decimal import Decimal

from django.test import TestCase, override_settings

from accounting.models import LedgerEntry
from accounting.services import school_accounting_summary
from core.tests.helpers import auth_client, make_school, make_user
from finances.models import FeeType
from finances.services.transaction_service import TransactionService
from finances.tests.keys import ensure_test_rsa_keys
from students.models import Classe, Niveau, Student

TEST_KEYS = '/tmp/educore_keys_accounting'


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS}/public_key.pem',
    ALLOWED_HOSTS=['*'],
)
class AccountingSummaryTests(TestCase):
    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS)
        self.school = make_school('École Accnt', 'accnt-sch')
        self.other = make_school('Autre', 'autre-accnt')
        self.admin = make_user('accnt_admin', school=self.school, role='admin')
        niveau = Niveau.objects.create(school=self.school, nom='5ème', ordre=1)
        classe = Classe.objects.create(school=self.school, nom='5A', niveau=niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='AC-1', nom='A', prenom='B', classe=classe,
        )
        self.fee = FeeType.objects.create(
            school=self.school, name='Frais', amount=Decimal('20000'),
        )

    def test_summary_no_double_count_with_auto_ledger(self):
        TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee,
            amount=Decimal('10000'), payment_method='cash', recorded_by=self.admin,
        )
        self.assertTrue(
            LedgerEntry.objects.filter(
                school=self.school, source_type='transaction',
            ).exists()
        )
        summary = school_accounting_summary(self.school)
        self.assertAlmostEqual(summary['breakdown']['fees_and_sales'], 10000.0)
        self.assertAlmostEqual(summary['breakdown']['manual_income'], 0.0)
        self.assertAlmostEqual(summary['income'], 10000.0)

    def test_manual_income_counted_once(self):
        LedgerEntry.objects.create(
            school=self.school,
            scope=LedgerEntry.SCOPE_SCHOOL,
            kind=LedgerEntry.KIND_INCOME,
            label='Don',
            amount=Decimal('3000'),
            entry_date=date.today(),
            created_by=self.admin,
        )
        summary = school_accounting_summary(self.school)
        self.assertAlmostEqual(summary['breakdown']['manual_income'], 3000.0)

    def test_ledger_api_tenant_isolation(self):
        LedgerEntry.objects.create(
            school=self.other,
            scope=LedgerEntry.SCOPE_SCHOOL,
            kind=LedgerEntry.KIND_EXPENSE,
            label='Secret',
            amount=Decimal('1'),
            entry_date=date.today(),
        )
        client = auth_client(self.admin, school=self.school, role='admin')
        resp = client.get('/api/accounting/entries/')
        self.assertEqual(resp.status_code, 200)
        data = resp.data
        if isinstance(data, dict):
            rows = data.get('results') or data.get('entries') or []
        else:
            rows = data
        labels = [r.get('label') for r in rows]
        self.assertNotIn('Secret', labels)
