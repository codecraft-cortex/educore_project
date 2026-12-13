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

    def test_subject_attendance_and_bulletin_total_hours(self):
        """Pointage par matière + durée en heures sur la même journée, cumulé en heures sur le bulletin."""
        from students.models import Bulletin, Matiere, PeriodeEvaluation
        from students.services import sync_bulletin_absences

        maths = Matiere.objects.create(
            school=self.school, nom='Mathématiques', code='MATH', classe=self.classe, coefficient=4,
        )
        physique = Matiere.objects.create(
            school=self.school, nom='Physique', code='PHY', classe=self.classe, coefficient=3,
        )
        francais = Matiere.objects.create(
            school=self.school, nom='Français', code='FR', classe=self.classe, coefficient=3,
        )

        # Même jour (2026-02-10) : 3 matières différentes
        r1 = self.client.post(
            '/api/attendance/',
            {
                'classe_id': self.classe.id,
                'matiere_id': maths.id,
                'date': '2026-02-10',
                'heures': 2,
                'attendances': [{'student_id': self.student.id, 'status': 'absent'}],
            },
            format='json',
        )
        r2 = self.client.post(
            '/api/attendance/',
            {
                'classe_id': self.classe.id,
                'matiere_id': physique.id,
                'date': '2026-02-10',
                'heures': 1,
                'attendances': [{'student_id': self.student.id, 'status': 'absent'}],
            },
            format='json',
        )
        r3 = self.client.post(
            '/api/attendance/',
            {
                'classe_id': self.classe.id,
                'matiere_id': francais.id,
                'date': '2026-02-10',
                'heures': 2,
                'attendances': [{'student_id': self.student.id, 'status': 'excused'}],
            },
            format='json',
        )
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 201)
        self.assertEqual(r3.status_code, 201)
        self.assertEqual(
            AttendanceSession.objects.filter(school=self.school, classe=self.classe, date=date(2026, 2, 10)).count(),
            3,
        )

        # Bulletin : cumul total en heures toutes matières confondues (2h + 1h = 3h injustifiées, 2h justifiées)
        periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Séquence 1', type_periode='sequence', numero=1,
            annee_scolaire='2025-2026', date_debut=date(2026, 2, 1), date_fin=date(2026, 2, 28),
        )
        bulletin = Bulletin.objects.create(
            school=self.school, student=self.student, classe=self.classe, periode=periode,
        )
        sync_bulletin_absences(bulletin)
        bulletin.refresh_from_db()
        self.assertEqual(bulletin.absences_injustifiees, 3)
        self.assertEqual(bulletin.absences_justifiees, 2)
        self.assertEqual(bulletin.retards, 0)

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
