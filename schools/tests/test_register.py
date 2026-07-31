"""Tests inscription école → admin auto."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import UserSchool
from schools.models import School, Subscription


@override_settings(ALLOWED_HOSTS=['*'])
class SchoolRegisterTests(TestCase):
    def test_register_creates_school_and_admin(self):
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
                'password': 'SecurePass123!',
                'password2': 'SecurePass123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['active_role'], 'admin')
        self.assertTrue(response.data['user']['username'])

        school = School.objects.get(name='Collège Test Register')
        membership = UserSchool.objects.get(
            user__email='paul.register@test.local',
            school=school,
        )
        self.assertEqual(membership.role, 'admin')
        sub = Subscription.objects.get(school=school)
        self.assertFalse(sub.is_currently_active)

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
