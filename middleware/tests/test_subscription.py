"""
EduCore – Tests du SubscriptionMiddleware
Contrôle d'accès selon l'état de l'abonnement.
"""
from datetime import timedelta

from django.test import TestCase, RequestFactory
from django.http import HttpResponse
from django.utils import timezone

from middleware.subscription import SubscriptionMiddleware
from schools.models import School, Subscription


class SubscriptionMiddlewareTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = SubscriptionMiddleware(lambda request: HttpResponse('ok'))
        self.school = School.objects.create(name="Lycée Test", subdomain="lycee-test")

    def _request(self, path='/api/students/', school='UNSET'):
        request = self.factory.get(path)
        if school != 'UNSET':
            request.school = school
        return request

    def _subscription(self, days_from_now):
        return Subscription.objects.create(
            school=self.school,
            plan='classic', duration_months=1,
            end_date=timezone.now() + timedelta(days=days_from_now),
        )

    def test_no_school_passes_through(self):
        """Sans école attachée (route publique/racine), on laisse passer."""
        response = self.middleware(self._request(school=None))
        self.assertEqual(response.status_code, 200)

    def test_public_path_bypasses_subscription_check(self):
        """Les routes publiques restent accessibles même sans abonnement."""
        response = self.middleware(self._request(path='/api/auth/login/', school=self.school))
        self.assertEqual(response.status_code, 200)

    def test_missing_subscription_returns_403(self):
        response = self.middleware(self._request(school=self.school))
        self.assertEqual(response.status_code, 403)
        self.assertIn(b'NO_SUBSCRIPTION', response.content)

    def test_expired_subscription_returns_403(self):
        # end_date bien au-delà de la période de grâce (7j)
        self._subscription(days_from_now=-30)
        self.school.refresh_from_db()
        response = self.middleware(self._request(school=self.school))
        self.assertEqual(response.status_code, 403)
        self.assertIn(b'SUBSCRIPTION_EXPIRED', response.content)

    def test_active_subscription_passes_through(self):
        self._subscription(days_from_now=30)
        self.school.refresh_from_db()
        request = self._request(school=self.school)
        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(hasattr(request, 'subscription_warning'))

    def test_grace_period_passes_but_sets_warning(self):
        # Expiré depuis 3j → dans la période de grâce (7j)
        self._subscription(days_from_now=-3)
        self.school.refresh_from_db()
        request = self._request(school=self.school)
        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(hasattr(request, 'subscription_warning'))
        self.assertEqual(request.subscription_warning['code'], 'GRACE_PERIOD')

    def test_is_public_path_matches_prefixes(self):
        self.assertTrue(self.middleware._is_public_path('/api/health/'))
        self.assertTrue(self.middleware._is_public_path('/admin/schools/school/'))
        self.assertTrue(self.middleware._is_public_path('/api/schools/subscription/'))
        self.assertFalse(self.middleware._is_public_path('/api/students/'))

    def test_expired_still_allows_subscription_status_endpoint(self):
        """Le statut abonnement reste lisible même après expiration (CTA renew)."""
        self._subscription(days_from_now=-30)
        self.school.refresh_from_db()
        request = self._request(path='/api/schools/subscription/', school=self.school)
        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)
