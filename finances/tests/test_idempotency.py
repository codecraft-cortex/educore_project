"""
EduCore – Tests d'idempotence des encaissements.

Garantie : un même offline_uuid (clé d'idempotence client) ne peut créer
qu'UNE seule transaction par école — retry réseau, double flush offline
ou requête concurrente ne débitent jamais deux fois.
"""
import uuid

from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta

from core.tests.helpers import make_school, make_user
from finances.models import FeeType, Transaction
from finances.services.transaction_service import TransactionService
from finances.tests.keys import ensure_test_rsa_keys
from students.models import Classe, Niveau, Student

from rest_framework.test import APIClient

TEST_KEYS_DIR = '/tmp/educore_keys_idem'


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS_DIR}/public_key.pem',
)
class PaymentIdempotencyTests(TestCase):

    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS_DIR)
        self.school = make_school(name='École Idem', subdomain='idem')
        self.user = make_user('caissier_idem', school=self.school, role='accountant')
        self.niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='6ème A', niveau=self.niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='ID-001',
            nom='TEST', prenom='Idem', classe=self.classe,
        )
        self.fee_type = FeeType.objects.create(
            school=self.school, name='Pension', amount=50000,
        )
        from accounts.tokens import get_tokens_for_user
        tokens = get_tokens_for_user(self.user, school=self.school, role='accountant')
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    def _payload(self, offline_uuid, amount=50000):
        return {
            'student_id': self.student.id,
            'fee_type_id': self.fee_type.id,
            'amount': amount,
            'payment_method': 'cash',
            'offline_uuid': offline_uuid,
        }

    def test_same_offline_uuid_returns_same_transaction(self):
        """Retry réseau avec la même clé → 409 avec la MÊME transaction."""
        key = str(uuid.uuid4())
        r1 = self.client.post('/api/finances/transactions/', self._payload(key), format='json')
        self.assertEqual(r1.status_code, 201, r1.data)
        tx_id = r1.data['id']

        r2 = self.client.post('/api/finances/transactions/', self._payload(key), format='json')
        self.assertEqual(r2.status_code, 409)
        self.assertEqual(r2.data['id'], tx_id)
        # Une seule transaction créée
        self.assertEqual(
            Transaction.objects.filter(offline_uuid=key).count(), 1,
        )

    def test_db_constraint_blocks_concurrent_duplicate(self):
        """La contrainte (school, offline_uuid) bloque un doublon au niveau DB."""
        key = str(uuid.uuid4())
        TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
            offline_uuid=key,
        )
        with self.assertRaises(IntegrityError):
            # Course concurrente : la vue serait passée le check applicatif
            TransactionService.create(
                school=self.school, student=self.student, fee_type=self.fee_type,
                amount=50000, payment_method='cash', recorded_by=self.user,
                offline_uuid=key,
            )
        self.assertEqual(Transaction.objects.filter(offline_uuid=key).count(), 1)

    def test_view_recovers_from_race_with_409(self):
        """Si la vue rate le check applicatif, la course renvoie 409 + l'existant."""
        key = str(uuid.uuid4())
        TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=50000, payment_method='cash', recorded_by=self.user,
            offline_uuid=key,
        )
        r = self.client.post('/api/finances/transactions/', self._payload(key), format='json')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Transaction.objects.filter(offline_uuid=key).count(), 1)

    def test_different_keys_create_different_transactions(self):
        """Deux clés différentes = deux paiements distincts (cas normal)."""
        r1 = self.client.post(
            '/api/finances/transactions/',
            self._payload(str(uuid.uuid4()), 20000), format='json',
        )
        r2 = self.client.post(
            '/api/finances/transactions/',
            self._payload(str(uuid.uuid4()), 30000), format='json',
        )
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 201)
        self.assertNotEqual(r1.data['id'], r2.data['id'])

    def test_without_offline_uuid_still_works(self):
        """Encaissement manuel sans clé (comptable en ligne) : pas de dédup."""
        payload = self._payload(None)
        payload.pop('offline_uuid')
        r = self.client.post('/api/finances/transactions/', payload, format='json')
        self.assertEqual(r.status_code, 201, r.data)
