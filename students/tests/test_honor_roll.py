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
            shared_reason=True,
        )
        self.assertEqual(len(awards), 3)
        self.assertTrue(all(a.reason.startswith('Félicitations') for a in awards))
        self.assertEqual(HonorRollAward.objects.for_school(self.school).count(), 3)

    def test_issue_blank_reason_differs_per_student(self):
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='top_n',
            reason='',
            issued_by=self.admin,
            top_n=3,
        )
        self.assertEqual(len(awards), 3)
        reasons = {a.reason for a in awards}
        self.assertEqual(len(reasons), 3)
        for award in awards:
            self.assertIn(f'{float(award.moyenne):.2f}', award.reason)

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

    def test_chart_helpers(self):
        """Conversion hex → RGB + lisibilité des couleurs de charte."""
        from students.honor_roll import _hex_rgb, _readable, _tint

        self.assertEqual(_hex_rgb('#FF8000', (0, 0, 0)), (1.0, 128 / 255, 0.0))
        self.assertEqual(_hex_rgb('#f00', (0, 0, 0)), (1.0, 0.0, 0.0))
        self.assertEqual(_hex_rgb('nawak', (0.1, 0.2, 0.3)), (0.1, 0.2, 0.3))
        self.assertEqual(_hex_rgb(None, (0.1, 0.2, 0.3)), (0.1, 0.2, 0.3))
        # Une couleur très claire est assombrie pour rester lisible
        pale = (0.95, 0.95, 0.95)
        dark = _readable(pale, target=0.32)
        self.assertLess(dark[0], pale[0])
        # Une couleur déjà foncée est conservée telle quelle
        navy = (0.07, 0.15, 0.30)
        self.assertEqual(_readable(navy, target=0.32), navy)
        # _tint mélange avec le blanc
        self.assertEqual(_tint((0.0, 0.0, 0.0), 0.5), (0.5, 0.5, 0.5))

    def test_pdf_with_custom_brand_and_motto(self):
        """Charte personnalisée + devise : le certificat se génère sans erreur."""
        self.school.theme_color = '#7C2D12'
        self.school.theme_color_secondary = '#B45309'
        self.school.motto = 'Travail · Discipline · Excellence'
        self.school.save(update_fields=[
            'theme_color', 'theme_color_secondary', 'motto',
        ])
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

    def test_pdf_with_default_brand(self):
        """Sans charte renseignée, le certificat garde les couleurs par défaut."""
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

    def test_resolve_stale_shared_reason(self):
        """PDF/API reason regenerates when stored text has another student's average."""
        from schools.document_i18n import resolve_honor_reason
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='top_n',
            reason='For outstanding academic work during Séquence 1, with an average of 16.00/20 (rank 1/5).',
            issued_by=self.admin,
            top_n=3,
            shared_reason=True,
        )
        # Force a lower-ranked award to keep the shared stale reason
        last = awards[-1]
        last.reason = awards[0].reason
        last.save(update_fields=['reason'])
        fixed = resolve_honor_reason(last)
        self.assertIn(f'{float(last.moyenne):.2f}', fixed)
        self.assertNotIn('16.00', fixed)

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

    def test_bilingual_uses_classe_catalog_system(self):
        from schools.document_i18n import is_document_english
        from students.models import CatalogLevel
        self.school.education_system = 'bilingual'
        self.school.save(update_fields=['education_system'])
        cat_en, _ = CatalogLevel.objects.get_or_create(
            code='form1-test-honor',
            defaults={
                'label': 'Form 1',
                'system': 'en',
                'cycle': 'first',
                'ordre': 1,
            },
        )
        if cat_en.system != 'en':
            cat_en.system = 'en'
            cat_en.save(update_fields=['system'])
        self.classe.catalog_level = cat_en
        self.classe.save(update_fields=['catalog_level'])
        self.assertTrue(is_document_english(self.school, classe=self.classe))

    def test_multi_page_honor_roll_pdf(self):
        from students.honor_roll import generate_honor_rolls_pdf
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='top_n',
            reason='Félicitations',
            issued_by=self.admin,
            top_n=2,
        )
        self.assertGreaterEqual(len(awards), 2)
        pdf = generate_honor_rolls_pdf(awards)
        self.assertTrue(pdf.startswith(b'%PDF'))
        self.assertIn(b'/Type /Page', pdf)  # at least one page object

    def test_four_templates_produce_distinct_pdfs(self):
        """Les 4 modèles (prestige_royal, moderne_geometrique, academique_classique, excellence_or)
        produisent 4 PDF valides et structurellement distincts."""
        awards = issue_honor_roll_awards(
            school=self.school,
            classe=self.classe,
            periode=self.periode,
            criterion='top_n',
            reason='Excellence académique',
            issued_by=self.admin,
            top_n=1,
        )
        award = awards[0]
        templates = [
            'prestige_royal',
            'moderne_geometrique',
            'academique_classique',
            'excellence_or',
        ]
        pdfs = {}
        for tpl in templates:
            self.school.honor_roll_template = tpl
            self.school.save(update_fields=['honor_roll_template'])
            award.school = self.school
            pdf = generate_honor_roll_pdf(award)
            self.assertTrue(pdf.startswith(b'%PDF'), f"Invalid PDF for {tpl}")
            pdfs[tpl] = pdf

        # Vérifier que les tailles / contenus ne sont pas identiques
        unique_sizes = {len(p) for p in pdfs.values()}
        self.assertEqual(len(unique_sizes), 4, f"Expected 4 distinct PDF layouts, got sizes: { {k: len(v) for k, v in pdfs.items()} }")

    def test_prepare_transparent_logo_strips_white_background(self):
        """Un logo avec fond blanc uni voit son fond extérieur rendu transparent tout en gardant le blason central."""
        import tempfile
        from PIL import Image
        from students.honor_roll import _prepare_transparent_logo

        img = Image.new('RGB', (80, 80), (255, 255, 255))
        # Dessiner un carré bleu foncé au centre (20..60)
        for x in range(20, 60):
            for y in range(20, 60):
                img.putpixel((x, y), (15, 60, 140))
        # Et un petit cercle blanc à l'intérieur du carré (doit rester opaque !)
        for x in range(35, 45):
            for y in range(35, 45):
                img.putpixel((x, y), (255, 255, 255))

        with tempfile.NamedTemporaryFile(suffix='.png') as tmp:
            img.save(tmp.name, format='PNG')
            buf = _prepare_transparent_logo(tmp.name)
            self.assertIsNotNone(buf)
            out = Image.open(buf).convert('RGBA')
            # L'image recadrée fait ~44x44 (le carré central + 2px padding)
            self.assertLess(out.size[0], 60)
            # Coin extérieur = transparent (alpha == 0)
            self.assertEqual(out.getpixel((0, 0))[3], 0)
            # Centre blanc interne au blason = toujours opaque (alpha == 255)
            mid_x, mid_y = out.size[0] // 2, out.size[1] // 2
            self.assertEqual(out.getpixel((mid_x, mid_y))[3], 255)
