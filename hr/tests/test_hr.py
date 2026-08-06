"""
EduCore – Tests RH (JWT)
"""
from django.test import TestCase, override_settings

from core.tests.helpers import auth_client, make_school, make_user
from hr.models import Personnel, AbsencePersonnel


@override_settings(ALLOWED_HOSTS=['*'])
class PersonnelAPITests(TestCase):
    def setUp(self):
        self.school = make_school('École HR', 'hr-p4')
        self.other = make_school('Autre HR', 'hr-other')
        self.admin = make_user('hr_admin', school=self.school, role='admin')
        self.teacher = make_user('hr_teacher', school=self.school, role='teacher')
        self.personnel = Personnel.objects.create(
            school=self.school, matricule='P-001',
            nom='NANA', prenom='Alice', type_personnel='enseignant',
        )
        Personnel.objects.create(
            school=self.other, matricule='P-X',
            nom='OTHER', prenom='Bob', type_personnel='enseignant',
        )

    def test_admin_lists_only_own_school_personnel(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.get('/api/hr/personnel/')
        self.assertEqual(response.status_code, 200)
        results = response.data['results'] if isinstance(response.data, dict) else response.data
        matricules = [p['matricule'] for p in results]
        self.assertIn('P-001', matricules)
        self.assertNotIn('P-X', matricules)

    def test_admin_can_create_personnel(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.post(
            '/api/hr/personnel/',
            {
                'matricule': 'P-002',
                'nom': 'TALLA',
                'prenom': 'Jean',
                'type_personnel': 'administratif',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Personnel.objects.filter(school=self.school, matricule='P-002').exists()
        )

    def test_teacher_cannot_create_personnel(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.post(
            '/api/hr/personnel/',
            {
                'matricule': 'P-003',
                'nom': 'X',
                'prenom': 'Y',
                'type_personnel': 'enseignant',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 403)

    def test_list_syncs_teacher_userschool_into_personnel(self):
        """Un enseignant affilié (UserSchool) apparaît en RH même sans fiche manuelle."""
        self.teacher.first_name = 'Paul'
        self.teacher.last_name = 'Mbarga'
        self.teacher.save(update_fields=['first_name', 'last_name'])
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.get('/api/hr/personnel/')
        self.assertEqual(response.status_code, 200)
        results = response.data['results'] if isinstance(response.data, dict) else response.data
        names = [p.get('nom_complet', '') for p in results]
        self.assertTrue(
            any('Mbarga' in n and 'Paul' in n for n in names),
            names,
        )
        self.assertTrue(
            Personnel.objects.filter(
                school=self.school, user=self.teacher, type_personnel='enseignant',
            ).exists()
        )


@override_settings(ALLOWED_HOSTS=['*'])
class AbsenceAPITests(TestCase):
    def setUp(self):
        self.school = make_school('École Abs', 'hr-abs')
        self.admin = make_user('hr_abs_admin', school=self.school, role='admin')
        self.personnel = Personnel.objects.create(
            school=self.school, matricule='ABS-1',
            nom='FOE', prenom='Marc', type_personnel='enseignant',
        )

    def test_create_absence(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.post(
            '/api/hr/absences/',
            {
                'personnel': self.personnel.id,
                'type_absence': 'conge_annuel',
                'date_debut': '2026-02-01',
                'date_fin': '2026-02-05',
                'motif': 'Congé annuel',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            AbsencePersonnel.objects.filter(
                school=self.school, personnel=self.personnel,
            ).exists()
        )
