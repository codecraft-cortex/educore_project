"""
EduCore – Tests auth multi-école / multi-rôle / JWT
"""
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import UserSchool
from core.tests.helpers import auth_client, make_school, make_user

User = get_user_model()


@override_settings(ALLOWED_HOSTS=['*'])
class AuthLoginTests(TestCase):
    def setUp(self):
        self.school = make_school('École Auth', 'auth-p4')
        self.admin = make_user('admin_auth', school=self.school, role='admin')
        self.other = make_school('Autre', 'autre-auth')
        self.other_admin = make_user('admin_other', school=self.other, role='admin')
        self.client = auth_client(self.admin, school=self.school, role='admin')

    def test_login_success_single_school(self):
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
        self.assertEqual(len(response.data['affiliations'][0]['roles']), 1)

    def test_login_wrong_password(self):
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'admin_auth', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_login_unusable_password_generic_message(self):
        """Pas d'énumération : même message que mauvais identifiants."""
        self.admin.set_unusable_password()
        self.admin.save(update_fields=['password'])
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'admin_auth', 'password': 'anything'},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        body = str(response.data)
        self.assertIn('Identifiants incorrects', body)

    def test_login_multi_school_requires_selection(self):
        UserSchool.objects.create(
            user=self.admin, school=self.other, role='teacher',
        )
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'admin_auth', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data.get('active_school'))
        self.assertGreaterEqual(len(response.data['affiliations']), 2)

    def test_login_multi_role_same_school_requires_selection(self):
        UserSchool.objects.create(
            user=self.admin, school=self.school, role='teacher',
        )
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'admin_auth', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data.get('active_role'))
        roles = {r['role'] for r in response.data['affiliations'][0]['roles']}
        self.assertEqual(roles, {'admin', 'teacher'})

    def test_select_school_with_role(self):
        UserSchool.objects.create(
            user=self.admin, school=self.other, role='teacher',
        )
        client = auth_client(self.admin)
        response = client.post(
            '/api/auth/select-school/',
            {'school_id': self.other.id, 'role': 'teacher'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['active_school']['id'], self.other.id)
        self.assertEqual(response.data['active_role'], 'teacher')

    def test_platform_login_ok(self):
        su = User.objects.create_superuser(
            username='sa_only', password='test1234', email='sa@test.cm',
        )
        self.assertEqual(su.role, 'super_admin')
        client = APIClient()
        response = client.post(
            '/api/auth/platform-login/',
            {'username': 'sa_only', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['user']['is_platform_admin'])
        self.assertIsNone(response.data.get('active_school'))

    def test_platform_login_rejects_school_admin(self):
        client = APIClient()
        response = client.post(
            '/api/auth/platform-login/',
            {'username': 'admin_auth', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(response.status_code, 403)

    def test_school_login_redirects_pure_platform(self):
        User.objects.create_superuser(
            username='sa_pure', password='test1234', email='sap@test.cm',
        )
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'username': 'sa_pure', 'password': 'test1234'},
            format='json',
        )
        self.assertEqual(response.status_code, 403)
        self.assertTrue(response.data.get('platform_login'))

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

    def test_admin_can_list_users_as_manager(self):
        manager = make_user('manager_u', school=self.school, role='admin')
        client = auth_client(manager, school=self.school, role='admin')
        response = client.get('/api/auth/users/')
        self.assertEqual(response.status_code, 200)

    def test_surveillant_cannot_list_users(self):
        surv = make_user('surv_u', school=self.school, role='surveillant')
        client = auth_client(surv, school=self.school, role='surveillant')
        response = client.get('/api/auth/users/')
        self.assertEqual(response.status_code, 403)


@override_settings(ALLOWED_HOSTS=['*'])
class RememberMeLoginTests(TestCase):
    def setUp(self):
        self.school = make_school('École Remember', 'remember-p4')
        self.user = make_user('remember_user', school=self.school, role='admin')
        self.client = APIClient()

    def _refresh_lifetime(self, remember_me):
        from datetime import timedelta

        from rest_framework_simplejwt.tokens import RefreshToken

        response = self.client.post(
            '/api/auth/login/',
            {
                'username': 'remember_user',
                'password': 'test1234',
                'remember_me': remember_me,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        refresh = RefreshToken(response.data['tokens']['refresh'])
        lifetime = refresh['exp'] - refresh['iat']
        return timedelta(seconds=lifetime), refresh

    def test_remember_me_refresh_about_30_days(self):
        from datetime import timedelta

        lifetime, refresh = self._refresh_lifetime(True)
        self.assertTrue(refresh.get('remember_me'))
        self.assertGreaterEqual(lifetime, timedelta(days=29))
        self.assertLessEqual(lifetime, timedelta(days=31))

    def test_session_login_refresh_about_12_hours(self):
        from datetime import timedelta

        lifetime, refresh = self._refresh_lifetime(False)
        self.assertFalse(refresh.get('remember_me'))
        self.assertGreaterEqual(lifetime, timedelta(hours=11))
        self.assertLessEqual(lifetime, timedelta(hours=13))


@override_settings(ALLOWED_HOSTS=['*'])
class PasswordResetTests(TestCase):
    def setUp(self):
        from accounts.models import PasswordResetTicket

        self.PasswordResetTicket = PasswordResetTicket
        self.school = make_school('École Reset', 'reset-p4')
        self.user = make_user(
            'reset_user',
            school=self.school,
            role='admin',
            email='reset.user@example.com',
        )
        self.client = APIClient()

    def test_request_creates_ticket_without_changing_password(self):
        from django.core import mail

        response = self.client.post(
            '/api/auth/password-reset/',
            {
                'email': 'reset.user@example.com',
                'reason': "J'ai oublié mon mot de passe",
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('e-mail', response.data['message'].lower())
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('test1234'))
        ticket = self.PasswordResetTicket.objects.get(
            identifier='reset.user@example.com',
        )
        self.assertEqual(ticket.status, 'pending')
        self.assertEqual(ticket.user_id, self.user.id)
        self.assertGreaterEqual(len(mail.outbox), 1)

    def test_request_by_username(self):
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': 'reset_user', 'reason': 'test'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            self.PasswordResetTicket.objects.filter(identifier='reset_user').exists()
        )

    def test_unknown_identifier_still_creates_ticket(self):
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': 'nobody@example.com'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        ticket = self.PasswordResetTicket.objects.get(
            identifier='nobody@example.com',
        )
        self.assertIsNone(ticket.user_id)

    def test_confirm_endpoint_resets_password(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': token,
                'new_password': 'NewSecurePass9!',
                'new_password2': 'NewSecurePass9!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewSecurePass9!'))

    def test_confirm_rejects_bad_token(self):
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'uid': 'x',
                'token': 'y',
                'new_password': 'NewSecurePass9!',
                'new_password2': 'NewSecurePass9!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
