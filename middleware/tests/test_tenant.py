"""
Gescole – Tests du TenantMiddleware
Détection de l'école via le sous-domaine.
"""
from django.test import TestCase, RequestFactory, override_settings
from django.http import HttpResponse

from middleware.tenant import TenantMiddleware
from schools.models import School


@override_settings(ALLOWED_HOSTS=['*'])
class TenantMiddlewareTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()
        self.captured = {}

        def get_response(request):
            self.captured['school'] = getattr(request, 'school', 'UNSET')
            return HttpResponse('ok')

        self.middleware = TenantMiddleware(get_response)

    def _request(self, host, **extra):
        return self.factory.get('/api/students/', HTTP_HOST=host, **extra)

    def test_bare_domain_passes_through_without_school(self):
        """Un domaine sans sous-domaine (2 parties) ne déclenche aucune résolution."""
        response = self.middleware(self._request('gescole.cm'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.captured['school'])

    def test_system_subdomain_is_ignored(self):
        """Les sous-domaines système (www, api, ...) ne sont pas des écoles."""
        response = self.middleware(self._request('www.gescole.cm'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.captured['school'])

    def test_valid_subdomain_attaches_school(self):
        school = School.objects.create(name="Lycée Bleu", subdomain="lycee-bleu")
        response = self.middleware(self._request('lycee-bleu.gescole.cm'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.captured['school'], school)

    def test_unknown_subdomain_returns_404(self):
        response = self.middleware(self._request('inconnu.gescole.cm'))
        self.assertEqual(response.status_code, 404)
        self.assertIn(b'SCHOOL_NOT_FOUND', response.content)

    def test_inactive_school_returns_404(self):
        School.objects.create(name="Lycée Fermé", subdomain="ferme", is_active=False)
        response = self.middleware(self._request('ferme.gescole.cm'))
        self.assertEqual(response.status_code, 404)
        self.assertIn(b'SCHOOL_NOT_FOUND', response.content)

    def test_port_is_stripped_from_host(self):
        school = School.objects.create(name="Lycée Vert", subdomain="lycee-vert")
        response = self.middleware(self._request('lycee-vert.gescole.cm:8000'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.captured['school'], school)

    def test_localhost_uses_header_subdomain(self):
        """En dev local, l'école est fournie via l'en-tête X-School-Subdomain."""
        school = School.objects.create(name="Lycée Dev", subdomain="lycee-dev")
        request = self._request('127.0.0.1', HTTP_X_SCHOOL_SUBDOMAIN='lycee-dev')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.captured['school'], school)

    def test_localhost_without_header_passes_through(self):
        request = self._request('127.0.0.1')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.captured['school'])
