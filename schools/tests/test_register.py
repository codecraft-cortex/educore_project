"""Tests inscription école → checkout NotchPay (pas de création immédiate)."""
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from schools.models import PendingRegistration, School


@override_settings(
    ALLOWED_HOSTS=['*'],
    NOTCHPAY_PUBLIC_KEY='test_pk',
    NOTCHPAY_HASH_KEY='test_hash',
    FRONTEND_URL='http://localhost:5173',
)
class SchoolRegisterTests(TestCase):
    @patch('schools.payments.initialize_payment')
    def test_register_starts_checkout(self, mock_init):
        mock_init.return_value = {
            'authorization_url': 'https://pay.notchpay.co/pay_reg',
            'transaction': 'trx-reg',
        }
        client = APIClient()
        response = client.post(
            '/api/schools/register/',
            {
                'school_name': 'Collège Test Register',
                'contact_name': 'Paul Responsable',
                'email': 'paul.register@test.local',
                'phone': '670111222',
                'city': 'Yaoundé',
                'plan': 'monthly_classic',
                'currency': 'XAF',
                'password': 'SecurePass123!',
                'password2': 'SecurePass123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data['authorization_url'])
        self.assertFalse(School.objects.filter(name='Collège Test Register').exists())
        self.assertTrue(
            PendingRegistration.objects.filter(
                email='paul.register@test.local', status='pending',
            ).exists()
        )

    def test_register_password_mismatch(self):
        client = APIClient()
        response = client.post(
            '/api/schools/register/',
            {
                'school_name': 'École Fail',
                'contact_name': 'X',
                'email': 'x@test.local',
                'password': 'SecurePass123!',
                'password2': 'DifferentPass123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
