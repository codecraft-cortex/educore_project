"""
EduCore — Tests import Excel (matières, notes par nom, utilisateurs, présences).
"""
import io

from django.test import TestCase, override_settings

from accounts.excel_import import import_users_from_file
from accounts.models import UserSchool
from attendance.excel_import import import_attendance_from_file
from attendance.models import Attendance
from core.tests.helpers import make_school, make_user
from students.excel_import import import_matieres_from_file, import_notes_from_file
from students.models import Classe, Matiere, Niveau, Note, PeriodeEvaluation, Student


def _make_excel(headers, rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    buf.name = 'test.xlsx'
    return buf


@override_settings(ALLOWED_HOSTS=['*'])
class ExcelImportDomainTests(TestCase):
    def setUp(self):
        self.school = make_school('École Excel', 'excel-imp')
        self.admin = make_user('admin_excel', school=self.school, role='admin')
        self.t1 = make_user('prof_a', school=self.school, role='teacher')
        self.t2 = make_user('prof_b', school=self.school, role='teacher')
        self.niveau = Niveau.objects.create(school=self.school, nom='Terminale', ordre=1)
        self.classe = Classe.objects.create(
            school=self.school, nom='Tle A', niveau=self.niveau,
        )
        self.periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Trimestre 1', type_periode='trimestre',
            numero=1, annee_scolaire='2025-2026',
        )
        self.student = Student.objects.create(
            school=self.school, matricule='EX-001',
            nom='DUPONT', prenom='Jean', classe=self.classe,
        )

    def test_matiere_duplicate_rows_two_enseignants(self):
        f = _make_excel(
            ['classe', 'nom', 'code', 'coefficient', 'enseignant_username', 'is_active'],
            [
                ['Tle A', 'Mathématiques', 'MATH', '4', 'prof_a', 'TRUE'],
                ['Tle A', 'Mathématiques', 'MATH', '4', 'prof_b', 'TRUE'],
            ],
        )
        r = import_matieres_from_file(f, self.school)
        self.assertTrue(r['success'], r)
        self.assertEqual(r['created'], 1)
        matiere = Matiere.objects.for_school(self.school).get(
            classe=self.classe, nom='Mathématiques',
        )
        ids = set(matiere.enseignants.values_list('id', flat=True))
        self.assertEqual(ids, {self.t1.id, self.t2.id})

    def test_notes_resolve_by_nom_without_matricule(self):
        matiere = Matiere.objects.create(
            school=self.school, nom='Mathématiques', code='MATH',
            coefficient=4, classe=self.classe, enseignant=self.t1,
        )
        matiere.add_enseignant(self.t1)
        f = _make_excel(
            ['nom', 'prenom', 'classe', 'matiere', 'periode', 'note', 'note_max'],
            [['DUPONT', 'Jean', 'Tle A', 'MATH', 'Trimestre 1', '15', '20']],
        )
        r = import_notes_from_file(f, self.school, self.admin, 'admin')
        self.assertTrue(r['success'], r)
        self.assertEqual(r['created'], 1)
        note = Note.objects.for_school(self.school).get(student=self.student)
        self.assertEqual(float(note.note), 15.0)

    def test_users_import_creates_userschool(self):
        f = _make_excel(
            ['username', 'email', 'first_name', 'last_name', 'phone', 'role', 'password_temp', 'is_active'],
            [['newteach', 'n@ecole.cm', 'New', 'Teach', '', 'teacher', 'ChangeMe123!', 'TRUE']],
        )
        r = import_users_from_file(f, self.school)
        self.assertTrue(r['success'], r)
        self.assertEqual(r['created'], 1)
        self.assertTrue(
            UserSchool.objects.filter(
                school=self.school, user__username='newteach', role='teacher',
            ).exists()
        )

    def test_attendance_resolve_by_nom_prenom(self):
        f = _make_excel(
            ['date', 'classe', 'nom', 'prenom', 'matricule', 'status', 'notes'],
            [['03/08/2026', 'Tle A', 'DUPONT', 'Jean', '', 'present', '']],
        )
        r = import_attendance_from_file(f, self.school, self.admin)
        self.assertTrue(r['success'], r)
        self.assertEqual(r['created'], 1)
        att = Attendance.objects.for_school(self.school).get(student=self.student)
        self.assertEqual(att.status, 'present')
