"""
EduCore – Tests années scolaires hybrides
"""
from django.test import TestCase, override_settings

from core.tests.helpers import auth_client, make_school, make_user
from schools.models import AcademicYearCatalog, SchoolAcademicYear


@override_settings(ALLOWED_HOSTS=['*'])
class AcademicYearTests(TestCase):
    def setUp(self):
        self.school = make_school('École Années', 'years-p1')
        self.admin = make_user('year_admin', school=self.school, role='admin')
        self.teacher = make_user('year_teacher', school=self.school, role='teacher')
        AcademicYearCatalog.objects.get_or_create(label='2025-2026', defaults={'is_active': True})
        AcademicYearCatalog.objects.get_or_create(label='2026-2027', defaults={'is_active': True})

    def test_list_years_for_school(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.get('/api/schools/academic-years/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('catalog', response.data)
        self.assertIn('years', response.data)

    def test_list_syncs_active_catalog_years(self):
        """Les années actives du catalogue apparaissent automatiquement à l'école."""
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.get('/api/schools/academic-years/')
        self.assertEqual(response.status_code, 200)
        labels = {y['label'] for y in response.data['years']}
        self.assertIn('2025-2026', labels)
        self.assertIn('2026-2027', labels)
        self.assertEqual(
            SchoolAcademicYear.objects.filter(school=self.school).count(),
            len(labels),
        )

    def test_admin_can_add_and_set_current(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.post(
            '/api/schools/academic-years/',
            {'label': '2027-2028', 'is_current': True},
            format='json',
        )
        self.assertIn(response.status_code, (200, 201))
        self.assertEqual(response.data['label'], '2027-2028')
        self.school.refresh_from_db()
        self.assertEqual(self.school.current_year, '2027-2028')
        self.assertTrue(
            SchoolAcademicYear.objects.filter(
                school=self.school, label='2027-2028', is_current=True,
            ).exists()
        )

    def test_teacher_cannot_create_year(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.post(
            '/api/schools/academic-years/',
            {'label': '2028-2029', 'is_current': True},
            format='json',
        )
        self.assertEqual(response.status_code, 403)

    def test_sa_catalog(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        sa = User.objects.create_superuser(
            username='sa_years', password='test1234', email='say@test.cm',
        )
        from rest_framework.test import APIClient
        from accounts.tokens import get_tokens_for_user
        tokens = get_tokens_for_user(sa)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = client.get('/api/superadmin/academic-years/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data['results']), 2)
