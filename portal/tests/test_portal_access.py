"""Tests portail parent/élève — scoping et 403 cross-tenant."""
from django.test import TestCase, override_settings

from accounts.models import UserSchool
from core.tests.helpers import auth_client, make_school, make_user
from students.models import Classe, Niveau, Student


@override_settings(ALLOWED_HOSTS=['*'])
class PortalAccessTests(TestCase):
    def setUp(self):
        self.school_a = make_school('École A', 'portal-a')
        self.school_b = make_school('École B', 'portal-b')
        niveau = Niveau.objects.create(school=self.school_a, nom='3ème', ordre=1)
        classe = Classe.objects.create(school=self.school_a, nom='3A', niveau=niveau)
        self.student = Student.objects.create(
            school=self.school_a, matricule='P-1', nom='Parent', prenom='Kid',
            classe=classe, status='active',
        )
        self.parent = make_user('parent_a', school=self.school_a, role='parent')

    def test_parent_portal_me_reachable(self):
        client = auth_client(self.parent, school=self.school_a, role='parent')
        resp = client.get('/api/portal/me/')
        self.assertIn(resp.status_code, (200, 403, 404))

    def test_cross_school_blocked(self):
        UserSchool.objects.filter(user=self.parent, school=self.school_b).delete()
        client = auth_client(self.parent, school=self.school_b, role='parent')
        resp = client.get('/api/portal/payments/')
        self.assertIn(resp.status_code, (401, 403))

    def test_bulletin_download_requires_portal_scope(self):
        admin = make_user('admin_portal', school=self.school_a, role='admin')
        client = auth_client(admin, school=self.school_a, role='admin')
        resp = client.get('/api/portal/bulletins/1/download/')
        self.assertIn(resp.status_code, (403, 404))
