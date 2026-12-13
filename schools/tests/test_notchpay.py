"""Tests NotchPay signup / webhook / renew checkout."""
import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.hashers import check_password
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import CustomUser, UserSchool
from schools.models import PendingRegistration, School, Subscription, SubscriptionPayment
from schools.payments import fulfill_payment
from schools.pricing import get_plan_amount


def _sign(body: bytes, hash_key: str) -> str:
    return hmac.new(hash_key.encode('utf-8'), body, hashlib.sha256).hexdigest()


@override_settings(
    ALLOWED_HOSTS=['*'],
    NOTCHPAY_PUBLIC_KEY='test_pk',
    NOTCHPAY_HASH_KEY='test_hash',
    FRONTEND_URL='http://localhost:5173',
)
class PricingHelperTests(TestCase):
    def test_classic_6_months(self):
        self.assertEqual(get_plan_amount('classic', 6), 48_000)

    def test_legacy_alias_and_unknown_currency(self):
        self.assertEqual(get_plan_amount('monthly_classic', currency='ZZZ'), 10_000)
        self.assertEqual(get_plan_amount('classic', 12), 84_000)


@override_settings(
    ALLOWED_HOSTS=['*'],
    NOTCHPAY_PUBLIC_KEY='test_pk',
    NOTCHPAY_HASH_KEY='test_hash',
    FRONTEND_URL='http://localhost:5173',
)
class SignupCheckoutTests(TestCase):
    @patch('schools.payments.initialize_payment')
    def test_register_creates_pending_not_school(self, mock_init):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_test',
            'transaction': 'trx-abc',
            'code': 201,
        }
        client = APIClient()
        response = client.post(
            '/api/schools/register/',
            {
                'school_name': 'Collège Notch',
                'contact_name': 'Paul Responsable',
                'email': 'paul.notch@test.local',
                'phone': '670111222',
                'city': 'Yaoundé',
                'plan': 'classic',
                'duration_months': 1,
                'currency': 'XAF',
                'password': 'SecurePass123!',
                'password2': 'SecurePass123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(
            response.data['authorization_url'],
            'https://pay.notchpay.co/pay_test',
        )
        self.assertEqual(response.data['currency'], 'XAF')
        self.assertEqual(response.data['amount'], 10_000)
        self.assertFalse(School.objects.filter(name='Collège Notch').exists())
        pending = PendingRegistration.objects.get(email='paul.notch@test.local')
        self.assertEqual(pending.status, 'pending')
        self.assertTrue(check_password('SecurePass123!', pending.password_hash))
        payment = SubscriptionPayment.objects.get(reference=response.data['reference'])
        self.assertEqual(payment.purpose, 'signup')
        self.assertEqual(payment.amount, 10_000)
        self.assertEqual(payment.notch_transaction, 'trx-abc')

    @patch('schools.payments.initialize_payment')
    def test_register_handles_object_transaction_id(self, mock_init):
        """NotchPay often returns transaction as an object — must not stringify the dict."""
        mock_init.return_value = {
            'code': 201,
            'authorization_url': 'https://pay.notchpay.co/pay_obj',
            'transaction': {
                'amount': 10000,
                'currency': 'XAF',
                'status': 'pending',
                'transaction': {
                    'id': 'tr.' + ('x' * 40),
                    'reference': 'ref_nested',
                    'customer': 'cus_long_identifier_value_here',
                    'amount': 10000,
                    'currency': 'XAF',
                    'status': 'pending',
                    'description': 'EduCore — classic 3m — École Test',
                },
            },
        }
        client = APIClient()
        response = client.post(
            '/api/schools/register/',
            {
                'school_name': 'École Objet Trx',
                'contact_name': 'Ada Admin',
                'email': 'ada.trx@test.local',
                'phone': '+237670111222',
                'plan': 'classic',
                'duration_months': 3,
                'currency': 'XAF',
                'password': 'SecurePass123!',
                'password2': 'SecurePass123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.data)
        payment = SubscriptionPayment.objects.get(reference=response.data['reference'])
        self.assertEqual(payment.amount, 27_000)
        # Nested id preferred; must fit CharField and not be a Python dict repr
        self.assertTrue(payment.notch_transaction.startswith('tr.'))
        self.assertLessEqual(len(payment.notch_transaction), 255)
        self.assertNotIn('{', payment.notch_transaction)

    @patch('schools.payments.retrieve_payment')
    @patch('schools.payments.initialize_payment')
    def test_register_resumes_existing_pending_checkout(self, mock_init, mock_retrieve):
        """Re-soumettre le même e-mail reprend l'URL NotchPay au lieu d'erreur."""
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_resume',
            'transaction': {'reference': 'trx-resume-1', 'status': 'pending'},
            'code': 201,
        }
        mock_retrieve.return_value = {
            'code': 200,
            'transaction': {'reference': 'trx-resume-1', 'status': 'pending'},
        }
        client = APIClient()
        payload = {
            'school_name': 'DevCraft College',
            'contact_name': 'Cassandra Collins',
            'email': 'cassandra.resume@test.local',
            'phone': '+237698070143',
            'city': 'Yaounde',
            'country': 'Cameroun',
            'plan': 'sandbox',
            'duration_months': 1,
            'currency': 'XAF',
            'password': 'SecurePass123!',
            'password2': 'SecurePass123!',
        }
        first = client.post('/api/schools/register/', payload, format='json')
        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(mock_init.call_count, 1)

        payload['password'] = 'NewSecurePass123!'
        payload['password2'] = 'NewSecurePass123!'
        payload['contact_name'] = 'Cassandra Updated'
        second = client.post('/api/schools/register/', payload, format='json')
        self.assertEqual(second.status_code, 201, second.data)
        self.assertEqual(second.data['authorization_url'], first.data['authorization_url'])
        self.assertEqual(second.data['reference'], first.data['reference'])
        # Pas de second appel NotchPay init
        self.assertEqual(mock_init.call_count, 1)
        self.assertEqual(
            PendingRegistration.objects.filter(
                email='cassandra.resume@test.local', status='pending',
            ).count(),
            1,
        )
        pending = PendingRegistration.objects.get(
            email='cassandra.resume@test.local', status='pending',
        )
        self.assertEqual(pending.contact_name, 'Cassandra Updated')
        self.assertTrue(check_password('NewSecurePass123!', pending.password_hash))

    @patch('schools.payments.initialize_payment')
    def test_register_supersedes_pending_when_plan_changes(self, mock_init):
        mock_init.side_effect = [
            {
                'authorization_url': 'https://pay.notchpay.co/pay_old',
                'transaction': 'trx-old',
                'code': 201,
            },
            {
                'authorization_url': 'https://pay.notchpay.co/pay_new',
                'transaction': 'trx-new',
                'code': 201,
            },
        ]
        client = APIClient()
        base = {
            'school_name': 'École Plan Change',
            'contact_name': 'Ada',
            'email': 'plan.change@test.local',
            'phone': '670111222',
            'currency': 'XAF',
            'password': 'SecurePass123!',
            'password2': 'SecurePass123!',
        }
        first = client.post(
            '/api/schools/register/',
            {**base, 'plan': 'sandbox', 'duration_months': 1},
            format='json',
        )
        self.assertEqual(first.status_code, 201, first.data)

        second = client.post(
            '/api/schools/register/',
            {**base, 'plan': 'classic', 'duration_months': 3},
            format='json',
        )
        self.assertEqual(second.status_code, 201, second.data)
        self.assertEqual(second.data['authorization_url'], 'https://pay.notchpay.co/pay_new')
        self.assertNotEqual(second.data['reference'], first.data['reference'])
        self.assertEqual(mock_init.call_count, 2)
        self.assertEqual(
            PendingRegistration.objects.filter(
                email='plan.change@test.local', status='pending',
            ).count(),
            1,
        )
        self.assertTrue(
            PendingRegistration.objects.filter(
                email='plan.change@test.local', status='expired',
            ).exists()
        )

    @patch('schools.payments.retrieve_payment')
    @patch('schools.payments.process_payment')
    @patch('schools.payments.initialize_payment')
    def test_direct_charge_process_endpoint(self, mock_init, mock_process, mock_retrieve):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_dc',
            'transaction': {'reference': 'trx-dc-1', 'status': 'pending'},
            'code': 201,
        }
        mock_retrieve.return_value = {
            'code': 200,
            'transaction': {'reference': 'trx-dc-1', 'status': 'pending'},
        }
        mock_process.return_value = {
            'code': 202,
            'message': 'Confirm your transaction by dialing #150*50#',
            'status': 'Accepted',
        }
        client = APIClient()
        reg = client.post(
            '/api/schools/register/',
            {
                'school_name': 'École Direct Charge',
                'contact_name': 'Cassandra',
                'email': 'dc.signup@test.local',
                'phone': '+237698070143',
                'plan': 'sandbox',
                'duration_months': 1,
                'currency': 'XAF',
                'password': 'SecurePass123!',
                'password2': 'SecurePass123!',
            },
            format='json',
        )
        self.assertEqual(reg.status_code, 201, reg.data)
        reference = reg.data['reference']

        bad = client.post(
            '/api/payments/notchpay/process/',
            {'reference': reference, 'channel': 'cm.foo', 'phone': '+237698070143'},
            format='json',
        )
        self.assertEqual(bad.status_code, 400)

        # MTN with Orange number → validation error
        wrong_op = client.post(
            '/api/payments/notchpay/process/',
            {
                'reference': reference,
                'channel': 'cm.mtn',
                'phone': '+237698070143',
            },
            format='json',
        )
        self.assertEqual(wrong_op.status_code, 400, wrong_op.data)

        ok = client.post(
            '/api/payments/notchpay/process/',
            {
                'reference': reference,
                'channel': 'cm.orange',
                'phone': '+237698070143',
            },
            format='json',
        )
        self.assertEqual(ok.status_code, 202, ok.data)
        self.assertTrue(ok.data['ok'])
        mock_process.assert_called()
        self.assertEqual(mock_process.call_args.kwargs['channel'], 'cm.orange')
        payment = SubscriptionPayment.objects.get(reference=reference)
        self.assertEqual(payment.raw_payload.get('direct_charge', {}).get('channel'), 'cm.orange')


@override_settings(
    ALLOWED_HOSTS=['*'],
    NOTCHPAY_PUBLIC_KEY='test_pk',
    NOTCHPAY_HASH_KEY='test_hash',
    FRONTEND_URL='http://localhost:5173',
)
class WebhookProvisionTests(TestCase):
    def _make_pending_payment(self):
        from django.contrib.auth.hashers import make_password

        pending = PendingRegistration.objects.create(
            school_name='École Webhook',
            contact_name='Ada Admin',
            email='ada.webhook@test.local',
            phone='670000001',
            city='Douala',
            country='CM',
            username='ada.webhook',
            password_hash=make_password('SecurePass123!'),
            plan='classic',
            duration_months=1,
            currency='XAF',
            status='pending',
            expires_at=timezone.now() + timedelta(hours=12),
        )

        payment = SubscriptionPayment.objects.create(
            purpose='signup',
            pending_registration=pending,
            plan='classic',
            duration_months=1,
            currency='XAF',
            amount=10_000,
            reference='signup_testref001',
            notch_transaction='trx-webhook-1',
            status='pending',
        )
        return pending, payment

    def test_invalid_signature_rejected(self):
        client = APIClient()
        body = json.dumps({
            'type': 'payment.complete',
            'data': {'reference': 'signup_testref001', 'status': 'complete'},
        }).encode('utf-8')
        response = client.post(
            '/api/payments/notchpay/webhook/',
            data=body,
            content_type='application/json',
            HTTP_X_NOTCH_SIGNATURE='deadbeef',
        )
        self.assertEqual(response.status_code, 403)

    @patch('schools.payments.retrieve_payment')
    def test_payment_complete_creates_school(self, mock_retrieve):
        pending, payment = self._make_pending_payment()
        mock_retrieve.return_value = {
            'code': 202,
            'status': 'Accepted',
            'transaction': {
                'id': payment.notch_transaction,
                'reference': payment.reference,
                'status': 'complete',
                'amount': 10_000,
                'currency': 'XAF',
            },
        }
        client = APIClient()
        payload = {
            'type': 'payment.complete',
            'data': {
                'reference': payment.reference,
                'status': 'complete',
                'id': payment.notch_transaction,
            },
        }
        body = json.dumps(payload).encode('utf-8')
        sig = _sign(body, 'test_hash')
        response = client.post(
            '/api/payments/notchpay/webhook/',
            data=body,
            content_type='application/json',
            HTTP_X_NOTCH_SIGNATURE=sig,
        )
        self.assertEqual(response.status_code, 200, response.data)
        school = School.objects.get(name='École Webhook')
        membership = UserSchool.objects.get(user__username='ada.webhook', school=school)
        self.assertEqual(membership.role, 'admin')
        sub = Subscription.objects.get(school=school)
        self.assertTrue(sub.is_currently_active)
        self.assertEqual(int(sub.amount_paid), 10_000)
        pending.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(pending.status, 'completed')
        self.assertEqual(payment.status, 'complete')
        user = CustomUser.objects.get(username='ada.webhook')
        self.assertTrue(user.check_password('SecurePass123!'))

    @patch('schools.payments.retrieve_payment')
    def test_webhook_complete_event_ignored_if_remote_expired(self, mock_retrieve):
        """Ne jamais créer l'école si l'API dit expired, même avec type payment.complete."""
        pending, payment = self._make_pending_payment()
        mock_retrieve.return_value = {
            'status': 'Accepted',
            'transaction': {
                'id': payment.notch_transaction,
                'reference': payment.reference,
                'status': 'expired',
            },
        }
        client = APIClient()
        payload = {
            'type': 'payment.complete',
            'data': {
                'reference': payment.reference,
                'status': 'complete',
                'id': payment.notch_transaction,
            },
        }
        body = json.dumps(payload).encode('utf-8')
        sig = _sign(body, 'test_hash')
        response = client.post(
            '/api/payments/notchpay/webhook/',
            data=body,
            content_type='application/json',
            HTTP_X_NOTCH_SIGNATURE=sig,
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data.get('action'), 'failed')
        self.assertFalse(School.objects.filter(name='École Webhook').exists())
        pending.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'expired')
        self.assertEqual(pending.status, 'failed')
        self.assertIsNone(pending.created_school_id)

    @patch('schools.payments.retrieve_payment')
    def test_verify_expired_does_not_create_school(self, mock_retrieve):
        pending, payment = self._make_pending_payment()
        mock_retrieve.return_value = {
            'status': 'Accepted',
            'transaction': {
                'id': payment.notch_transaction,
                'reference': payment.reference,
                'status': 'expired',
            },
        }
        client = APIClient()
        response = client.get(
            f'/api/payments/notchpay/verify/?reference={payment.reference}',
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['status'], 'expired')
        self.assertIsNone(response.data.get('school'))
        self.assertFalse(School.objects.filter(name='École Webhook').exists())
        pending.refresh_from_db()
        self.assertEqual(pending.status, 'failed')

    def test_webhook_idempotent(self):
        _, payment = self._make_pending_payment()
        fulfill_payment(payment)
        count_before = School.objects.filter(name='École Webhook').count()
        fulfill_payment(payment)
        self.assertEqual(
            School.objects.filter(name='École Webhook').count(),
            count_before,
        )

@override_settings(
    ALLOWED_HOSTS=['*'],
    NOTCHPAY_PUBLIC_KEY='test_pk',
    NOTCHPAY_HASH_KEY='test_hash',
    FRONTEND_URL='http://localhost:5173',
)
class RenewCheckoutTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(
            name='École Renew', subdomain='ecole-renew',
            email='renew@test.local', is_active=True,
        )
        now = timezone.now()
        Subscription.objects.create(
            school=self.school,
            plan='classic',
            duration_months=1,
            start_date=now - timedelta(days=20),
            end_date=now + timedelta(days=10),
            is_active=True,
            is_first_payment=False,
            renewal_count=1,
        )
        self.user = CustomUser.objects.create_user(
            username='renew.admin',
            email='renew.admin@test.local',
            password='SecurePass123!',
            role='readonly',
        )
        UserSchool.objects.create(
            user=self.user, school=self.school, role='admin', is_active=True,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        # Attach tenant school like middleware
        self.client.credentials()

    @patch('schools.payments.retrieve_payment')
    @patch('schools.payments.initialize_payment')
    def test_checkout_renewal(self, mock_init, mock_retrieve):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_renew',
            'transaction': 'trx-renew',
        }
        # Simulate TenantMiddleware
        from accounts.tokens import get_tokens_for_user
        tokens = get_tokens_for_user(self.user, school=self.school, role='admin')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        response = self.client.post(
            '/api/schools/subscription/checkout/',
            {'plan': 'classic', 'duration_months': 1, 'currency': 'XAF'},
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn('authorization_url', response.data)
        payment = SubscriptionPayment.objects.get(reference=response.data['reference'])
        self.assertEqual(payment.purpose, 'renewal')
        self.assertEqual(payment.school_id, self.school.id)
        self.assertEqual(payment.amount, 10_000)
        self.assertEqual(payment.plan, 'classic')

        mock_retrieve.return_value = {
            'status': 'Accepted',
            'transaction': {
                'id': 'trx-renew',
                'reference': payment.reference,
                'status': 'complete',
            },
        }
        # Webhook completes renew
        payload = {
            'type': 'payment.complete',
            'data': {'reference': payment.reference, 'status': 'complete'},
        }
        body = json.dumps(payload).encode('utf-8')
        anon = APIClient()
        r = anon.post(
            '/api/payments/notchpay/webhook/',
            data=body,
            content_type='application/json',
            HTTP_X_NOTCH_SIGNATURE=_sign(body, 'test_hash'),
        )
        self.assertEqual(r.status_code, 200, r.data)
        sub = self.school.subscription
        sub.refresh_from_db()
        self.assertEqual(sub.plan, 'classic')
        self.assertEqual(sub.renewal_count, 2)

    def test_legacy_renew_post_rejected(self):
        from accounts.tokens import get_tokens_for_user
        tokens = get_tokens_for_user(self.user, school=self.school, role='admin')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post(
            '/api/schools/subscription/renew/',
            {
                'plan': 'monthly_classic',
                'payment_amount': 10_000,
                'payment_method': 'mobile_money',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('checkout', response.data)


@override_settings(
    ALLOWED_HOSTS=['*'],
    NOTCHPAY_PUBLIC_KEY='test_pk',
    NOTCHPAY_HASH_KEY='test_hash',
    FRONTEND_URL='http://localhost:5173',
)
class RenewIdempotencyTests(TestCase):
    """Idempotence du checkout de renouvellement : un retry réseau avec la
    même clé d'idempotence reprend la MÊME intention de paiement — jamais
    un second débit."""

    def setUp(self):
        self.school = School.objects.create(
            name='École Idem Renew', subdomain='idem-renew',
            email='idem-renew@test.local', is_active=True,
        )
        now = timezone.now()
        Subscription.objects.create(
            school=self.school, plan='classic', duration_months=1,
            start_date=now - timedelta(days=20),
            end_date=now + timedelta(days=10),
            is_active=True, is_first_payment=False, renewal_count=1,
        )
        self.user = CustomUser.objects.create_user(
            username='idem.admin', email='idem.admin@test.local',
            password='SecurePass123!', role='readonly',
        )
        UserSchool.objects.create(
            user=self.user, school=self.school, role='admin', is_active=True,
        )
        from accounts.tokens import get_tokens_for_user
        tokens = get_tokens_for_user(self.user, school=self.school, role='admin')
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    def _checkout(self, idem_key, duration_months=1):
        return self.client.post(
            '/api/schools/subscription/checkout/',
            {
                'plan': 'classic',
                'duration_months': duration_months,
                'currency': 'XAF',
                'idempotency_key': idem_key,
            },
            format='json',
        )

    @patch('schools.payments.retrieve_payment')
    @patch('schools.payments.initialize_payment')
    def test_retry_same_key_reuses_same_payment(self, mock_init, mock_retrieve):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_x',
            'transaction': 'trx-x',
        }
        mock_retrieve.return_value = {'status': 'pending', 'transaction': {'id': 'trx-x'}}
        r1 = self._checkout('idem-key-1')
        self.assertEqual(r1.status_code, 201, r1.data)
        ref1 = r1.data['reference']
        self.assertFalse(r1.data.get('resumed'))

        # Perte réseau → l'école relance avec la MÊME clé
        r2 = self._checkout('idem-key-1')
        self.assertEqual(r2.status_code, 201, r2.data)
        self.assertEqual(r2.data['reference'], ref1)
        # Flag « repris » pour la notification UI
        self.assertTrue(r2.data.get('resumed'))
        # initialize_payment n'a été appelé QU'UNE fois : pas de nouvelle
        # intention NotchPay, pas de nouvelle ligne locale.
        self.assertEqual(mock_init.call_count, 1)
        self.assertEqual(
            SubscriptionPayment.objects.filter(school=self.school).count(), 1,
        )

    @patch('schools.payments.retrieve_payment')
    @patch('schools.payments.initialize_payment')
    def test_retry_after_remote_expires_reinitializes_same_row(self, mock_init, mock_retrieve):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_x',
            'transaction': 'trx-x',
        }
        r1 = self._checkout('idem-key-2')
        ref1 = r1.data['reference']

        # NotchPay considère l'intention distante morte (introuvable)
        from schools.notchpay import NotchPayError
        mock_retrieve.side_effect = NotchPayError('not found', status_code=404)
        r2 = self._checkout('idem-key-2')
        self.assertEqual(r2.status_code, 201, r2.data)
        # MÊME ligne locale, nouvelle référence NotchPay
        self.assertNotEqual(r2.data['reference'], ref1)
        self.assertEqual(
            SubscriptionPayment.objects.filter(school=self.school).count(), 1,
        )
        self.assertEqual(
            SubscriptionPayment.objects.get(idempotency_key='idem-key-2').reference,
            r2.data['reference'],
        )

    @patch('schools.payments.retrieve_payment')
    @patch('schools.payments.initialize_payment')
    def test_retry_after_completion_returns_already_complete(self, mock_init, mock_retrieve):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_x',
            'transaction': 'trx-x',
        }
        r1 = self._checkout('idem-key-3')
        payment = SubscriptionPayment.objects.get(reference=r1.data['reference'])

        # Le paiement est complété (webhook appliqué)
        fulfill_payment(payment)
        sub = self.school.subscription
        sub.refresh_from_db()
        renewals_before = sub.renewal_count

        # Retry avec la même clé → PAS de nouveau paiement, statut complete
        r2 = self._checkout('idem-key-3')
        self.assertEqual(r2.status_code, 200, r2.data)
        self.assertTrue(r2.data.get('already_complete'))
        self.assertEqual(r2.data['reference'], payment.reference)
        self.assertEqual(
            SubscriptionPayment.objects.filter(school=self.school).count(), 1,
        )
        sub.refresh_from_db()
        self.assertEqual(sub.renewal_count, renewals_before)

    @patch('schools.payments.initialize_payment')
    def test_different_keys_create_distinct_payments(self, mock_init):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_x',
            'transaction': 'trx-x',
        }
        r1 = self._checkout('idem-key-a')
        r2 = self._checkout('idem-key-b')
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 201)
        self.assertNotEqual(r1.data['reference'], r2.data['reference'])
        self.assertEqual(
            SubscriptionPayment.objects.filter(school=self.school).count(), 2,
        )

    @patch('schools.payments.process_payment')
    @patch('schools.payments.retrieve_payment')
    @patch('schools.payments.initialize_payment')
    def test_direct_charge_retry_within_90s_no_re_prompt(
        self, mock_init, mock_retrieve, mock_process,
    ):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_x',
            'transaction': 'trx-dc',
        }
        r1 = self._checkout('idem-key-dc')
        ref = r1.data['reference']
        mock_retrieve.return_value = {'status': 'pending', 'transaction': {'id': 'trx-dc'}}

        mock_process.return_value = {'message': 'Demande envoyée', 'transaction': 'trx-dc'}
        anon = APIClient()
        p1 = anon.post(
            '/api/payments/notchpay/process/',
            {'reference': ref, 'channel': 'cm.mtn', 'phone': '670111222'},
            format='json',
        )
        self.assertEqual(p1.status_code, 202, p1.data)

        # Retry immédiat (réseau perdu après l'envoi du prompt) → le prompt
        # n'est PAS relancé : pas de double confirmation possible.
        p2 = anon.post(
            '/api/payments/notchpay/process/',
            {'reference': ref, 'channel': 'cm.mtn', 'phone': '670111222'},
            format='json',
        )
        self.assertEqual(p2.status_code, 202, p2.data)
        self.assertFalse(p2.data.get('resent', True))
        self.assertEqual(mock_process.call_count, 1)
