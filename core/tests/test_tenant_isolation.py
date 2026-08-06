"""
EduCore – Tests P0 : isolation tenant, FK scoping, signatures, limites abonnement
"""
from datetime import timedelta
from unittest.mock import MagicMock

from django.contrib.auth import get_user_model
from django.test import TestCase, RequestFactory, override_settings
from django.utils import timezone

from core.permissions import (
    IsSameSchool,
    IsSchoolAdmin,
    IsAccountant,
    IsTeacherOrAbove,
    user_belongs_to_request_school,
)
from core.tests.helpers import auth_client, make_school, make_user
from schools.models import School, Subscription
from students.models import Niveau, Classe, Student, Matiere
from students.serializers import ClasseSerializer, StudentDetailSerializer

User = get_user_model()


@override_settings(ALLOWED_HOSTS=['*'])
class SameSchoolPermissionTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.school_a = make_school("École A", "ecole-a")
        self.school_b = make_school("École B", "ecole-b")
        self.admin_a = make_user('admin_a', school=self.school_a, role='admin')
        self.admin_b = make_user('admin_b', school=self.school_b, role='admin')
        self.super_admin = make_user('platform', role='super_admin')
        self.view = MagicMock()

    def _request(self, user, school, role='admin'):
        request = self.factory.get('/api/students/')
        request.user = user
        request.school = school
        request.active_role = role
        return request

    def test_admin_same_school_allowed(self):
        request = self._request(self.admin_a, self.school_a)
        self.assertTrue(IsSchoolAdmin().has_permission(request, self.view))
        self.assertTrue(IsSameSchool().has_permission(request, self.view))

    def test_admin_other_school_denied(self):
        request = self._request(self.admin_a, self.school_b)
        self.assertFalse(IsSchoolAdmin().has_permission(request, self.view))
        self.assertFalse(IsSameSchool().has_permission(request, self.view))
        self.assertFalse(user_belongs_to_request_school(self.admin_a, request))

    def test_accountant_other_school_denied(self):
        accountant = make_user('compta_a', school=self.school_a, role='accountant')
        request = self._request(accountant, self.school_b, role='accountant')
        self.assertFalse(IsAccountant().has_permission(request, self.view))

    def test_teacher_other_school_denied(self):
        teacher = make_user('prof_a', school=self.school_a, role='teacher')
        request = self._request(teacher, self.school_b, role='teacher')
        self.assertFalse(IsTeacherOrAbove().has_permission(request, self.view))

    def test_platform_super_admin_can_access_any_school(self):
        request = self._request(self.super_admin, self.school_b, role='admin')
        self.assertTrue(IsSchoolAdmin().has_permission(request, self.view))
        self.assertTrue(IsSameSchool().has_permission(request, self.view))

    def test_missing_school_denied(self):
        request = self._request(self.admin_a, None)
        self.assertFalse(IsSchoolAdmin().has_permission(request, self.view))


@override_settings(ALLOWED_HOSTS=['*'])
class CrossTenantAPITests(TestCase):
    def setUp(self):
        self.school_a = make_school("API École A", "api-a")
        self.school_b = make_school("API École B", "api-b")
        self.admin_a = make_user('api_admin_a', school=self.school_a, role='admin')
        self.admin_b = make_user('api_admin_b', school=self.school_b, role='admin')
        niveau_b = Niveau.objects.create(school=self.school_b, nom='6ème', ordre=1)
        self.classe_b = Classe.objects.create(
            school=self.school_b, nom='6ème A', niveau=niveau_b,
        )
        self.student_b = Student.objects.create(
            school=self.school_b, matricule='B-001',
            nom='KOUASSI', prenom='Awa', classe=self.classe_b,
        )

    def test_school_a_admin_cannot_list_school_b_students(self):
        # JWT scoped to A — calling with B's school claim would require membership
        client = auth_client(self.admin_a, school=self.school_a, role='admin')
        response = client.get('/api/students/')
        self.assertEqual(response.status_code, 200)
        ids = [row['id'] for row in response.data.get('results', [])]
        self.assertNotIn(self.student_b.id, ids)

    def test_school_b_admin_can_list_own_students(self):
        client = auth_client(self.admin_b, school=self.school_b, role='admin')
        response = client.get('/api/students/')
        self.assertEqual(response.status_code, 200)
        ids = [row['id'] for row in response.data.get('results', [])]
        self.assertIn(self.student_b.id, ids)

    def test_school_a_admin_with_b_jwt_denied_without_membership(self):
        # Forge JWT for school B without membership — middleware sets school B,
        # permissions deny because no UserSchool
        from accounts.tokens import get_tokens_for_user
        from rest_framework.test import APIClient
        tokens = get_tokens_for_user(self.admin_a, school=self.school_b, role='admin')
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = client.get('/api/students/')
        self.assertEqual(response.status_code, 403)

    def test_school_a_admin_cannot_read_school_b_profile_via_own_token(self):
        client = auth_client(self.admin_a, school=self.school_a, role='admin')
        response = client.get('/api/schools/profile/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id'], self.school_a.id)

    def test_school_a_admin_on_own_host_does_not_see_b_students(self):
        niveau_a = Niveau.objects.create(school=self.school_a, nom='6ème', ordre=1)
        classe_a = Classe.objects.create(
            school=self.school_a, nom='6ème A', niveau=niveau_a,
        )
        student_a = Student.objects.create(
            school=self.school_a, matricule='A-001',
            nom='OWN', prenom='Student', classe=classe_a,
        )
        client = auth_client(self.admin_a, school=self.school_a, role='admin')
        response = client.get('/api/students/')
        self.assertEqual(response.status_code, 200)
        ids = [row['id'] for row in response.data.get('results', [])]
        self.assertIn(student_a.id, ids)
        self.assertNotIn(self.student_b.id, ids)


@override_settings(ALLOWED_HOSTS=['*'])
class TenantFKScopingTests(TestCase):
    def setUp(self):
        self.school_a = make_school("FK A", "fk-a")
        self.school_b = make_school("FK B", "fk-b")
        self.admin_a = make_user('fk_admin_a', school=self.school_a, role='admin')
        self.niveau_a = Niveau.objects.create(school=self.school_a, nom='5ème', ordre=1)
        self.niveau_b = Niveau.objects.create(school=self.school_b, nom='5ème', ordre=1)
        self.classe_b = Classe.objects.create(
            school=self.school_b, nom='5ème B', niveau=self.niveau_b,
        )

    def _request(self, school, user):
        request = RequestFactory().post('/api/students/')
        request.school = school
        request.user = user
        request.active_role = 'admin'
        return request

    def test_classe_serializer_rejects_foreign_niveau(self):
        serializer = ClasseSerializer(
            data={'nom': 'Hack', 'niveau': self.niveau_b.id, 'effectif_max': 40},
            context={'request': self._request(self.school_a, self.admin_a)},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('niveau', serializer.errors)

    def test_student_serializer_rejects_foreign_classe(self):
        serializer = StudentDetailSerializer(
            data={
                'matricule': 'HACK-1',
                'nom': 'HACK',
                'prenom': 'User',
                'classe': self.classe_b.id,
            },
            context={'request': self._request(self.school_a, self.admin_a)},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('classe', serializer.errors)


class SubscriptionLimitShimTests(TestCase):
    def test_subscription_exposes_safe_limit_properties(self):
        school = make_school("Limites", "limites")
        sub = school.subscription
        self.assertIsNone(sub.max_users)
        self.assertIsNone(sub.max_students)
        self.assertTrue(sub.has_finance_module)
