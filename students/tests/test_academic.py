"""
EduCore – Tests étape 5b : Notes, Bulletins, Import Excel, Export Excel/PDF/Word
"""
import io
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from schools.models import School, Subscription
from students.models import (
    Niveau, Serie, Classe, Matiere, Student,
    PeriodeEvaluation, Note, Bulletin,
)
from students.services import (
    import_students_from_file,
    export_students_to_excel,
    export_students_to_pdf,
    export_students_to_word,
    generate_bulletin_pdf,
    signer_bulletin,
)

User = get_user_model()


def make_school():
    s = School.objects.create(name="Lycée Test 5b", subdomain="lycee-5b")
    Subscription.objects.create(school=s, plan='classic', duration_months=1, end_date=timezone.now()+timedelta(days=30))
    return s


def make_structure(school):
    from accounts.models import UserSchool
    niveau  = Niveau.objects.create(school=school, nom='Terminale', ordre=1)
    serie   = Serie.objects.create(school=school, nom='C', niveau=niveau)
    classe  = Classe.objects.create(school=school, nom='Tle C', niveau=niveau, serie=serie)
    user    = User.objects.create_user(username='prof_5b', password='test1234', role='readonly')
    UserSchool.objects.create(user=user, school=school, role='teacher')
    matiere = Matiere.objects.create(school=school, nom='Mathématiques', code='MATH', coefficient=4, classe=classe, enseignant=user)
    matiere2 = Matiere.objects.create(school=school, nom='Physique', code='PHY', coefficient=3, classe=classe)
    matiere3 = Matiere.objects.create(school=school, nom='Français', code='FR', coefficient=2, classe=classe)
    periode = PeriodeEvaluation.objects.create(school=school, nom='Séquence 1', type_periode='sequence', numero=1, annee_scolaire='2025-2026')
    return niveau, serie, classe, user, matiere, matiere2, matiere3, periode


def make_student(school, classe, matricule='2026-001'):
    return Student.objects.create(school=school, matricule=matricule, nom='DUPONT', prenom='Jean', classe=classe)


# ─────────────────────────────────────────────
# Tests Modèles
# ─────────────────────────────────────────────
class ModeleTests(TestCase):

    def setUp(self):
        self.school = make_school()
        self.niveau, self.serie, self.classe, self.user, self.m1, self.m2, self.m3, self.periode = make_structure(self.school)
        self.student = make_student(self.school, self.classe)

    def test_niveau_str(self):
        self.assertEqual(str(self.niveau), 'Terminale')

    def test_classe_effectif_actuel(self):
        make_student(self.school, self.classe, '2026-002')
        make_student(self.school, self.classe, '2026-003')
        self.assertEqual(self.classe.effectif_actuel, 3)

    def test_note_sur_20_identique(self):
        n = Note.objects.create(school=self.school, student=self.student, matiere=self.m1, periode=self.periode, note=15, note_max=20, saisie_par=self.user)
        self.assertEqual(n.note_sur_20, 15.0)

    def test_note_sur_20_conversion_depuis_40(self):
        n = Note.objects.create(school=self.school, student=self.student, matiere=self.m1, periode=self.periode, note=30, note_max=40, saisie_par=self.user)
        self.assertEqual(n.note_sur_20, 15.0)

    def test_note_ponderee_correcte(self):
        # coef 4, note 16/20 → 16*4 = 64
        n = Note.objects.create(school=self.school, student=self.student, matiere=self.m1, periode=self.periode, note=16, note_max=20, saisie_par=self.user)
        self.assertEqual(n.note_ponderee, 64.0)

    def test_matricule_unique_par_ecole(self):
        with self.assertRaises(Exception):
            make_student(self.school, self.classe, '2026-001')

    def test_nom_complet(self):
        self.assertEqual(self.student.nom_complet, 'DUPONT Jean')


# ─────────────────────────────────────────────
# Tests Bulletin et Moyenne
# ─────────────────────────────────────────────
class BulletinTests(TestCase):

    def setUp(self):
        self.school = make_school()
        self.niveau, self.serie, self.classe, self.user, self.m1, self.m2, self.m3, self.periode = make_structure(self.school)
        self.student = make_student(self.school, self.classe)

    def _add_notes(self, student, vals):
        for matiere, note in zip([self.m1, self.m2, self.m3], vals):
            Note.objects.create(school=self.school, student=student, matiere=matiere, periode=self.periode, note=note, note_max=20, saisie_par=self.user)

    def test_calcul_moyenne_ponderee(self):
        """
        Math coef 4 : 16 → 64
        Phy  coef 3 : 14 → 42
        Fr   coef 2 : 12 → 24
        Total = 130 / 9 ≈ 14.44
        """
        self._add_notes(self.student, [16, 14, 12])
        b, _ = Bulletin.objects.get_or_create(school=self.school, student=self.student, periode=self.periode, defaults={'classe': self.classe})
        moy = b.calculer_moyenne()
        self.assertAlmostEqual(float(moy), 14.44, places=1)

    def test_mentions(self):
        b = Bulletin(school=self.school, student=self.student, periode=self.periode, classe=self.classe)
        self.assertEqual(b.get_mention(18.0), "Excellent")
        self.assertEqual(b.get_mention(16.5), "Très Bien")
        self.assertEqual(b.get_mention(14.5), "Bien")
        self.assertEqual(b.get_mention(12.0), "Assez Bien")
        self.assertEqual(b.get_mention(10.0), "Passable")
        self.assertEqual(b.get_mention(8.5),  "Médiocre")
        self.assertEqual(b.get_mention(6.0),  "Faible")
        self.assertEqual(b.get_mention(3.0),  "Insuffisant")
        self.assertEqual(b.get_mention(1.0),  "Minable")

    def test_rang_premier(self):
        s2 = make_student(self.school, self.classe, '2026-002')
        s3 = make_student(self.school, self.classe, '2026-003')
        for s, notes in [(self.student,[16,14,12]),(s2,[10,10,10]),(s3,[8,8,8])]:
            self._add_notes(s, notes)
            Bulletin.objects.create(school=self.school, student=s, periode=self.periode, classe=self.classe)
        bulletins = Bulletin.objects.for_school(self.school).filter(periode=self.periode)
        moyennes = [(float(b.calculer_moyenne()), b) for b in bulletins if b.calculer_moyenne()]
        moyennes.sort(key=lambda x: x[0], reverse=True)
        for rang, (moy, b) in enumerate(moyennes, 1):
            b.rang = rang; b.effectif_classe = len(moyennes); b.save(update_fields=['rang','effectif_classe'])
        b1 = Bulletin.objects.get(school=self.school, student=self.student, periode=self.periode)
        self.assertEqual(b1.rang, 1)

    def test_signature_electronique(self):
        self._add_notes(self.student, [15, 13, 11])
        b, _ = Bulletin.objects.get_or_create(school=self.school, student=self.student, periode=self.periode, defaults={'classe': self.classe})
        b.calculer_moyenne()
        sig = signer_bulletin(b, self.user)
        self.assertEqual(len(sig), 64)
        self.assertIsNotNone(b.signe_par)
        self.assertEqual(b.signature_hash, sig)

    def test_generation_pdf(self):
        self._add_notes(self.student, [15, 13, 11])
        b, _ = Bulletin.objects.get_or_create(school=self.school, student=self.student, periode=self.periode, defaults={'classe': self.classe})
        b.calculer_moyenne()
        pdf = generate_bulletin_pdf(b)
        self.assertIsInstance(pdf, bytes)
        self.assertGreater(len(pdf), 1000)
        self.assertEqual(pdf[:4], b'%PDF')


# ─────────────────────────────────────────────
# Tests Import Excel
# ─────────────────────────────────────────────
class ImportExcelTests(TestCase):

    def setUp(self):
        self.school = make_school()
        self.niveau, self.serie, self.classe, self.user, self.m1, self.m2, self.m3, self.periode = make_structure(self.school)

    def _make_excel(self, rows, headers=None):
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(headers or [
            'matricule', 'nom', 'prenom', 'sexe', 'date_naissance', 'lieu_naissance',
            'nationalite', 'classe', 'nom_parent', 'phone_parent', 'email_parent',
        ])
        for row in rows:
            ws.append(row)
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        buffer.name = 'test.xlsx'
        return buffer

    def test_import_simple(self):
        f = self._make_excel([
            ['2026-001','DUPONT','Jean','M','15/03/2008','Yaoundé','Camerounaise','Tle C','Pierre DUPONT','699000001',''],
            ['2026-002','MARTIN','Marie','F','20/05/2008','Douala','Camerounaise','Tle C','Paul MARTIN','699000002',''],
        ])
        r = import_students_from_file(f, self.school)
        self.assertTrue(r['success'])
        self.assertEqual(r['created'], 2)
        self.assertEqual(r['errors'], [])

    def test_import_classe_detectee(self):
        f = self._make_excel([['2026-010','TEST','Élève','M','','','','Tle C','','','']])
        import_students_from_file(f, self.school)
        s = Student.objects.for_school(self.school).get(matricule='2026-010')
        self.assertEqual(s.classe, self.classe)

    def test_doublons_ignores(self):
        Student.objects.create(school=self.school, matricule='2026-001', nom='ANCIEN', prenom='Nom', classe=self.classe)
        f = self._make_excel([['2026-001','NOUVEAU','Nom','M','','','','','','','']])
        r = import_students_from_file(f, self.school, maj_existants=False)
        self.assertEqual(r['skipped'], 1)
        self.assertEqual(Student.objects.for_school(self.school).get(matricule='2026-001').nom, 'ANCIEN')

    def test_mise_a_jour_existant(self):
        Student.objects.create(school=self.school, matricule='2026-001', nom='ANCIEN', prenom='Nom', classe=self.classe)
        f = self._make_excel([['2026-001','NOUVEAU','Nom','M','','','','','','','']])
        r = import_students_from_file(f, self.school, maj_existants=True)
        self.assertEqual(r['updated'], 1)
        self.assertEqual(Student.objects.for_school(self.school).get(matricule='2026-001').nom, 'NOUVEAU')

    def test_colonnes_manquantes(self):
        f = self._make_excel([['Jean']], headers=['prenom'])
        r = import_students_from_file(f, self.school)
        self.assertFalse(r['success'])
        self.assertIn('nom', r['error'])

    def test_csv_rejete(self):
        f = io.BytesIO(b'matricule,nom,prenom\n1,A,B\n')
        f.name = 'test.csv'
        r = import_students_from_file(f, self.school)
        self.assertFalse(r['success'])
        self.assertIn('Excel', r['error'])

    def test_ligne_incomplete_erreur(self):
        """Une ligne sans nom doit être comptée en erreur."""
        f = self._make_excel([['', '', '', 'M', '', '', '', '', '', '', '']])
        r = import_students_from_file(f, self.school)
        self.assertTrue(r['success'])
        self.assertEqual(r['created'], 0)
        self.assertEqual(len(r['errors']), 1)

    def test_ligne_sans_matricule_auto(self):
        """Nom/prénom sans matricule → création avec matricule auto."""
        f = self._make_excel([['', 'DUPONT', 'Jean', 'M', '', '', '', '', '', '', '']])
        r = import_students_from_file(f, self.school)
        self.assertTrue(r['success'])
        self.assertEqual(r['created'], 1)
        self.assertEqual(len(r['errors']), 0)
        s = Student.objects.for_school(self.school).get(nom='DUPONT', prenom='Jean')
        self.assertTrue(s.matricule)

    def test_aliases_anglais(self):
        """En-têtes anglais reconnus (Last Name / First Name / Student ID)."""
        f = self._make_excel(
            [['STU-99', 'Smith', 'Anna', 'F']],
            headers=['Student ID', 'Last Name', 'First Name', 'Gender'],
        )
        r = import_students_from_file(f, self.school)
        self.assertTrue(r['success'])
        self.assertEqual(r['created'], 1)
        s = Student.objects.for_school(self.school).get(matricule='STU-99')
        self.assertEqual(s.nom, 'SMITH')
        self.assertEqual(s.prenom, 'Anna')
        self.assertEqual(s.sexe, 'F')


# ─────────────────────────────────────────────
# Tests Export Excel / PDF / Word
# ─────────────────────────────────────────────
class ExportStudentsTests(TestCase):

    def setUp(self):
        self.school = make_school()
        self.niveau, self.serie, self.classe, self.user, self.m1, self.m2, self.m3, self.periode = make_structure(self.school)
        for i in range(3):
            make_student(self.school, self.classe, f'2026-{i:03d}')

    def test_export_genere_fichier_valide(self):
        qs = Student.objects.for_school(self.school).filter(is_active=True)
        excel = export_students_to_excel(qs)
        self.assertIsInstance(excel, bytes)
        self.assertEqual(excel[:2], b'PK')  # XLSX = ZIP

    def test_export_contient_tous_les_eleves(self):
        import openpyxl
        qs = Student.objects.for_school(self.school).filter(is_active=True)
        excel = export_students_to_excel(qs)
        wb = openpyxl.load_workbook(io.BytesIO(excel))
        ws = wb.active
        rows = [r for r in ws.iter_rows(min_row=2, values_only=True) if any(r)]
        self.assertEqual(len(rows), 3)

    def test_export_headers_corrects(self):
        import openpyxl
        qs = Student.objects.for_school(self.school).filter(is_active=True)
        excel = export_students_to_excel(qs)
        wb = openpyxl.load_workbook(io.BytesIO(excel))
        ws = wb.active
        headers = [cell.value for cell in ws[1]]
        self.assertIn('Matricule', headers)
        self.assertIn('Nom', headers)
        self.assertIn('Prénom', headers)
        self.assertIn('Scolarité', headers)

    def test_export_pdf(self):
        qs = Student.objects.for_school(self.school).filter(is_active=True)
        pdf = export_students_to_pdf(qs, self.school.name)
        self.assertIsInstance(pdf, bytes)
        self.assertEqual(pdf[:4], b'%PDF')

    def test_export_word(self):
        qs = Student.objects.for_school(self.school).filter(is_active=True)
        docx = export_students_to_word(qs, self.school.name)
        self.assertIsInstance(docx, bytes)
        self.assertEqual(docx[:2], b'PK')
