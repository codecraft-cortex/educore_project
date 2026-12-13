"""Tests API paiements — rôle comptable."""
from decimal import Decimal

from django.test import TestCase, override_settings
from rest_framework import status

from core.tests.helpers import auth_client, make_school, make_user
from finances.models import FeeType
from finances.tests.keys import ensure_test_rsa_keys
from students.models import Classe, Niveau, Student

TEST_KEYS = '/tmp/educore_keys_accountant'


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS}/public_key.pem',
    ALLOWED_HOSTS=['*'],
)
class AccountantPaymentTests(TestCase):
    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS)
        self.school = make_school('École Acc', 'ecole-acc')
        self.admin = make_user('admin_acc', school=self.school, role='admin')
        self.accountant = make_user('acc_user', school=self.school, role='accountant')
        self.teacher = make_user('teach_acc', school=self.school, role='teacher')
        niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        classe = Classe.objects.create(school=self.school, nom='6A', niveau=niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='ACC-1', nom='DOE', prenom='Jane',
            classe=classe, status='active',
        )
        self.fee = FeeType.objects.create(
            school=self.school, name='Inscription', amount=Decimal('10000'),
        )

    def _payload(self):
        return {
            'student_id': self.student.id,
            'fee_type_id': self.fee.id,
            'amount': '5000.00',
            'payment_method': 'cash',
        }

    def test_accountant_can_post_payment(self):
        client = auth_client(self.accountant, school=self.school, role='accountant')
        resp = client.post('/api/finances/transactions/', self._payload(), format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)

    def test_list_newest_first(self):
        """Les « transactions récentes » : la plus récente en tête (page 1)."""
        client = auth_client(self.accountant, school=self.school, role='accountant')
        ids = []
        for _ in range(3):
            resp = client.post('/api/finances/transactions/', self._payload(), format='json')
            self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)
            ids.append(resp.data['id'])
        resp = client.get('/api/finances/transactions/', {'page_size': 50})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        got = [row['id'] for row in resp.data['results']]
        self.assertEqual(got, sorted(ids, reverse=True), got)

    def test_search_covers_all_pages(self):
        """La recherche serveur trouve une transaction hors des 50 premières."""
        client = auth_client(self.accountant, school=self.school, role='accountant')
        first = client.post('/api/finances/transactions/', self._payload(), format='json')
        self.assertEqual(first.status_code, status.HTTP_201_CREATED, first.data)
        receipt = first.data['receipt_number']
        # Recherche par référence de reçu
        resp = client.get('/api/finances/transactions/', {'search': receipt})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['count'], 1)
        self.assertEqual(resp.data['results'][0]['id'], first.data['id'])
        # Recherche par nom d'élève
        resp = client.get('/api/finances/transactions/', {'search': 'DOE'})
        self.assertEqual(resp.data['count'], 1)
        # Aucun résultat
        resp = client.get('/api/finances/transactions/', {'search': 'zzz-inexistant'})
        self.assertEqual(resp.data['count'], 0)

    def test_teacher_cannot_post_payment(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        resp = client.post('/api/finances/transactions/', self._payload(), format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
