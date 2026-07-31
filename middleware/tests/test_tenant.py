"""
EduCore – Tests TenantMiddleware JWT
"""
from django.test import RequestFactory, TestCase, override_settings

from accounts.tokens import get_tokens_for_user
from core.tests.helpers import make_school, make_user
from middleware.tenant import TenantMiddleware


@override_settings(ALLOWED_HOSTS=['*'])
class TenantJWTMiddlewareTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.school = make_school('Tenant JWT', 'tenant-jwt')
        self.user = make_user('tenant_user', school=self.school, role='admin')
        self.middleware = TenantMiddleware(get_response=lambda r: r)

    def test_sets_school_from_jwt(self):
        tokens = get_tokens_for_user(self.user, school=self.school, role='admin')
        request = self.factory.get('/api/students/')
        request.META['HTTP_AUTHORIZATION'] = f"Bearer {tokens['access']}"
        self.middleware(request)
        self.assertIsNotNone(request.school)
        self.assertEqual(request.school.id, self.school.id)
        self.assertEqual(request.active_role, 'admin')

    def test_no_token_leaves_school_none(self):
        request = self.factory.get('/api/students/')
        self.middleware(request)
        self.assertIsNone(request.school)
        self.assertIsNone(request.active_role)

    def test_token_without_school_claim(self):
        tokens = get_tokens_for_user(self.user)
        request = self.factory.get('/api/students/')
        request.META['HTTP_AUTHORIZATION'] = f"Bearer {tokens['access']}"
        self.middleware(request)
        self.assertIsNone(request.school)
