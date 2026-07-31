"""
EduCore – Tests P1 : authz profil école, HR approuver, JWT
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework_simplejwt.settings import api_settings

from core.tests.helpers import auth_client, make_school, make_user
from hr.models import Personnel, AbsencePersonnel

User = get_user_model()


@override_settings(ALLOWED_HOSTS=['*'])
class SchoolProfileAuthzTests(TestCase):
    def setUp(self):
        self.school = make_school('École P1', 'ecole-p1')
        self.admin = make_user('admin_p1', school=self.school, role='admin')
        self.teacher = make_user('teacher_p1', school=self.school, role='teacher')

    def test_teacher_can_get_school_profile(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.get('/api/schools/profile/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], self.school.name)

    def test_teacher_cannot_patch_school_profile(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.patch(
            '/api/schools/profile/',
            {'phone': '699999999'},
            format='json',
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_can_patch_school_profile(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.patch(
            '/api/schools/profile/',
            {'phone': '699111222'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.school.refresh_from_db()
        self.assertEqual(self.school.phone, '699111222')


@override_settings(ALLOWED_HOSTS=['*'])
class HRApprouverTests(TestCase):
    def setUp(self):
        self.school = make_school('École HR', 'ecole-hr')
        self.admin = make_user('hr_admin', school=self.school, role='admin')
        self.personnel = Personnel.objects.create(
            school=self.school, matricule='HR-1',
            nom='TEST', prenom='Pers', type_personnel='enseignant',
        )
        self.absence = AbsencePersonnel.objects.create(
            school=self.school,
            personnel=self.personnel,
            type_absence='conge_annuel',
            date_debut=timezone.now().date(),
            date_fin=timezone.now().date() + timedelta(days=2),
            motif='Test',
        )

    def test_approuver_uses_full_name_or_username(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.post(f'/api/hr/absences/{self.absence.id}/approuver/')
        self.assertEqual(response.status_code, 200)
        self.absence.refresh_from_db()
        self.assertEqual(self.absence.statut, 'approuvee')
        self.assertEqual(self.absence.approuve_par_id, self.admin.id)


class JWTHardeningSettingsTests(TestCase):
    def test_blacklist_after_rotation_enabled(self):
        self.assertTrue(api_settings.BLACKLIST_AFTER_ROTATION)

    def test_access_lifetime_is_one_hour(self):
        self.assertEqual(api_settings.ACCESS_TOKEN_LIFETIME, timedelta(hours=1))
