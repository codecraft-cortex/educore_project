"""
EduCore – Tests auth multi-école / JWT
"""
from django.test import TestCase, override_settings

from accounts.models import UserSchool
from core.tests.helpers import auth_client, make_school, make_user


@override_settings(ALLOWED_HOSTS=['*'])
class AuthLoginTests(TestCase):
    def setUp(self):
        self.school = make_school('École Auth', 'auth-p4')
        self.admin = make_user('admin_auth', school=self.school, role='admin')
        self.other = make_school('Autre', 'autre-auth')
        self.other_admin = make_user('admin_other', school=self.other, role='admin')
        self.client = auth_client(self.admin, school=self.school, role='admin')

    def test_login_success_single_school(self):
        from rest_framework.test import APIClient
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'admin_auth', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data['tokens'])
        self.assertEqual(response.data['user']['username'], 'admin_auth')
        self.assertEqual(response.data['active_school']['id'], self.school.id)
        self.assertEqual(response.data['active_role'], 'admin')

    def test_login_wrong_password(self):
        from rest_framework.test import APIClient
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'admin_auth', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_login_multi_school_requires_selection(self):
        UserSchool.objects.create(
            user=self.admin, school=self.other, role='teacher',
        )
        from rest_framework.test import APIClient
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'admin_auth', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data.get('active_school'))
        self.assertGreaterEqual(len(response.data['affiliations']), 2)

    def test_select_school(self):
        UserSchool.objects.create(
            user=self.admin, school=self.other, role='teacher',
        )
        # Token sans école
        client = auth_client(self.admin)
        response = client.post(
            '/api/auth/select-school/',
            {'school_id': self.other.id},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['active_school']['id'], self.other.id)
        self.assertEqual(response.data['active_role'], 'teacher')

    def test_platform_admin_gets_admin_role_on_school_login(self):
        """Superuser / plateforme entre en école avec rôle admin (support)."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        su = User.objects.create_superuser(
            username='su_teacher', password='test1234', email='su@test.cm',
        )
        UserSchool.objects.create(user=su, school=self.school, role='teacher')
        from rest_framework.test import APIClient
        client = APIClient()
        login = client.post(
            '/api/auth/login/',
            {'username': 'su_teacher', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.data['active_role'], 'admin')
        self.assertEqual(login.data['active_school']['id'], self.school.id)
        self.assertTrue(login.data['user']['is_platform_admin'])

    def test_me_returns_active_school(self):
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['user']['username'], 'admin_auth')
        self.assertEqual(response.data['active_school']['id'], self.school.id)


@override_settings(ALLOWED_HOSTS=['*'])
class UserManagementTests(TestCase):
    def setUp(self):
        self.school = make_school('École Users', 'users-p4')
        self.admin = make_user('admin_users', school=self.school, role='admin')
        self.teacher = make_user('teacher_users', school=self.school, role='teacher')

    def test_teacher_cannot_list_users(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.get('/api/auth/users/')
        self.assertEqual(response.status_code, 403)

    def test_admin_can_list_school_users(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.get('/api/auth/users/')
        self.assertEqual(response.status_code, 200)
        usernames = [u['username'] for u in response.data]
        self.assertIn('admin_users', usernames)
        self.assertIn('teacher_users', usernames)
