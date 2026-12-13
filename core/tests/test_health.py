from django.test import TestCase, override_settings
from rest_framework.test import APIClient


@override_settings(ALLOWED_HOSTS=['*'])
class HealthCheckTests(TestCase):
    def test_health_ok_with_database(self):
        client = APIClient()
        response = client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['status'], 'ok')
        self.assertEqual(body['service'], 'EduCore API')
        self.assertEqual(body['checks']['database'], 'ok')
        self.assertIn('time', body)

    def test_health_degraded_when_db_fails(self):
        from unittest.mock import patch

        client = APIClient()
        with patch(
            'core.views.HealthCheckView._check_database',
            return_value='error',
        ):
            response = client.get('/api/health/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['status'], 'degraded')
        self.assertEqual(response.json()['checks']['database'], 'error')
