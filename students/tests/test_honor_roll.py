"""
EduCore – Tests tableau d'honneur
"""
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from schools.models import School, Subscription
from students.models import (
    Niveau, Serie, Classe, Matiere, Student,
    PeriodeEvaluation, Note, Bulletin, HonorRollAward,
)
from students.honor_roll import (
    list_eligible_bulletins,
    issue_honor_roll_awards,
    generate_honor_roll_pdf,
    BACKGROUND_PATH,
)

User = get_user_model()


class HonorRollTests(TestCase):

    def setUp(self):
        from accounts.models import UserSchool
        self.school = School.objects.create(name="Lycée Honneur", subdomain="lycee-honneur")
        Subscription.objects.create(
            school=self.school, plan='classic', duration_months=1,
            end_date=timezone.now() + timedelta(days=30),
        )
        self.admin = User.objects.create_user(username='dir_honneur', password='test1234', role='readonly')
        UserSchool.objects.create(user=self.admin, school=self.school, role='admin')
        self.niveau = Niveau.objects.create(school=self.school, nom='3ème', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='3ème A', niveau=self.niveau)
        self.periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Trimestre 1', type_periode='trimestre',
            numero=1, annee_scolaire='2025-2026',
        )
        self.matiere = Matiere.objects.create(
            school=self.school, nom='Maths', code='M', coefficient=1, classe=self.classe,
        )
        # 6 élèves avec moyennes croissantes
        self.students = []
        self.bulletins = []
        notes = [8, 11, 12.5, 14, 16, 18]
        for i, moy in enumerate(notes, 1):
            st = Student.objects.create(
                school=self.school, matricule=f'H-00{i}',
                nom=f'ELEVE{i}', prenom='Test', classe=self.classe,
            )
            Note.objects.create(
                school=self.school, student=st, matiere=self.matiere,
                periode=self.periode, note=moy, note_max=20, saisie_par=self.admin,
            )
            bull = Bulletin.objects.create(
                school=self.school, student=st, periode=self.periode, classe=self.classe,
            )
            bull.calculer_moyenne()
            self.students.append(st)
            self.bulletins.append(bull)

        # Assign ranks by moyenne desc
        ranked = sorted(self.bulletins, key=lambda b: -float(b.moyenne_generale))
        for rang, b in enumerate(ranked, 1):
            b.rang = rang
            b.effectif_classe = len(ranked)
            b.save(update_fields=['rang', 'effectif_classe'])

    def test_background_exists(self):
        self.assertTrue(BACKGROUND_PATH.exists(), f"Missing {BACKGROUND_PATH}")

    def test_eligible_top_5(self):
        eligible = list_eligible_bulletins(
            self.school, self.classe, self.periode,
            criterion='top_n', top_n=5,
        )
        self.assertEqual(len(eligible), 5)
        self.assertEqual(eligible[0].rang, 1)
        # ranks 1..5 = moyennes 18, 16, 14, 12.5, 11
        self.assertGreaterEqual(float(eligible[-1].moyenne_generale), 11.0)

    def test_eligible_min_average_12(self):
        eligible = list_eligible_bulletins(
            self.school, self.classe, self.periode,
            criterion='min_average', min_average=Decimal('12'),
        )
        # 12.5, 14, 16, 18 → 4
        self.assertEqual(len(eligible), 4)
        self.assertTrue(all(float(b.moyenne_generale) >= 12 for b in eligible))

    def test_issue_with_custom_reason(self):
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='top_n',
            reason="Félicitations pour votre assiduité et votre excellence.",
            issued_by=self.admin,
            top_n=3,
        )
        self.assertEqual(len(awards), 3)
        self.assertTrue(all(a.reason.startswith('Félicitations') for a in awards))
        self.assertEqual(HonorRollAward.objects.for_school(self.school).count(), 3)

    def test_issue_default_reason_per_student(self):
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='min_average',
            reason='',
            issued_by=self.admin,
            min_average=Decimal('12'),
        )
        self.assertEqual(len(awards), 4)
        self.assertTrue(all('moyenne' in a.reason.lower() for a in awards))

    def test_pdf_generation(self):
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='top_n',
            reason="Pour l'excellence scolaire.",
            issued_by=self.admin,
            top_n=1,
        )
        pdf = generate_honor_roll_pdf(awards[0])
        self.assertTrue(pdf.startswith(b'%PDF'))
        self.assertGreater(len(pdf), 1000)

    def test_english_school_labels_and_reason(self):
        self.school.education_system = 'en'
        self.school.save(update_fields=['education_system'])
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='top_n',
            reason='',
            issued_by=self.admin,
            top_n=1,
        )
        self.assertIn('average', awards[0].reason.lower())
        self.assertIn('outstanding', awards[0].reason.lower())
        pdf = generate_honor_roll_pdf(awards[0])
        self.assertTrue(pdf.startswith(b'%PDF'))

    def test_bilingual_uses_student_system(self):
        from schools.document_i18n import is_document_english, honor_roll_labels
        self.school.education_system = 'bilingual'
        self.school.save(update_fields=['education_system'])
        st_en = self.students[-1]
        st_en.education_system = 'en'
        st_en.save(update_fields=['education_system'])
        st_fr = self.students[0]
        st_fr.education_system = 'fr'
        st_fr.save(update_fields=['education_system'])
        self.assertTrue(is_document_english(self.school, st_en))
        self.assertFalse(is_document_english(self.school, st_fr))
        self.assertEqual(honor_roll_labels(True)['title'], 'HONOR ROLL')
        self.assertEqual(honor_roll_labels(False)['title'], "TABLEAU D'HONNEUR")
