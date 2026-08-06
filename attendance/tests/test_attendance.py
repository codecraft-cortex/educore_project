"""
EduCore – Tests présences (JWT)
"""
from datetime import date

from django.test import TestCase, override_settings

from attendance.models import Attendance, AttendanceSession
from core.tests.helpers import auth_client, make_school, make_user
from students.models import Niveau, Classe, Student


@override_settings(ALLOWED_HOSTS=['*'])
class AttendanceBulkTests(TestCase):
    def setUp(self):
        self.school = make_school('École Attendance', 'att-p4')
        self.other = make_school('Autre Att', 'att-other')
        self.teacher = make_user('prof_att', school=self.school, role='teacher')
        niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        self.classe = Classe.objects.create(
            school=self.school, nom='6ème A', niveau=niveau,
        )
        self.student = Student.objects.create(
            school=self.school, matricule='ATT-001',
            nom='MBARGA', prenom='Paul', classe=self.classe,
        )
        other_niveau = Niveau.objects.create(school=self.other, nom='6ème', ordre=1)
        other_classe = Classe.objects.create(
            school=self.other, nom='6ème X', niveau=other_niveau,
        )
        self.foreign_student = Student.objects.create(
            school=self.other, matricule='ATT-X',
            nom='FOREIGN', prenom='Kid', classe=other_classe,
        )
        self.client = auth_client(self.teacher, school=self.school, role='teacher')

    def test_bulk_attendance_creates_session(self):
        response = self.client.post(
            '/api/attendance/',
            {
                'classe_id': self.classe.id,
                'date': '2026-01-15',
                'attendances': [
                    {'student_id': self.student.id, 'status': 'present'},
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            AttendanceSession.objects.filter(
                school=self.school, classe=self.classe, date=date(2026, 1, 15),
            ).exists()
        )
        self.assertEqual(
            Attendance.objects.filter(school=self.school, student=self.student).count(),
            1,
        )

    def test_bulk_rejects_foreign_student(self):
        response = self.client.post(
            '/api/attendance/',
            {
                'classe_id': self.classe.id,
                'date': '2026-01-16',
                'attendances': [
                    {'student_id': self.foreign_student.id, 'status': 'present'},
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_list_sessions(self):
        AttendanceSession.objects.create(
            school=self.school, classe=self.classe,
            date=date(2026, 1, 10), recorded_by=self.teacher,
        )
        response = self.client.get('/api/attendance/sessions/')
        self.assertEqual(response.status_code, 200)

    def test_surveillant_can_bulk_attendance(self):
        surv = make_user('surv_att', school=self.school, role='surveillant')
        client = auth_client(surv, school=self.school, role='surveillant')
        response = client.post(
            '/api/attendance/',
            {
                'classe_id': self.classe.id,
                'date': '2026-01-20',
                'attendances': [
                    {'student_id': self.student.id, 'status': 'absent'},
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            Attendance.objects.filter(
                school=self.school, student=self.student, status='absent',
            ).count(),
            1,
        )

    def test_accountant_cannot_bulk_attendance(self):
        acc = make_user('acc_att', school=self.school, role='accountant')
        client = auth_client(acc, school=self.school, role='accountant')
        response = client.post(
            '/api/attendance/',
            {
                'classe_id': self.classe.id,
                'date': '2026-01-21',
                'attendances': [
                    {'student_id': self.student.id, 'status': 'present'},
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 403)
        self.assertGreaterEqual(len(response.data), 1)
