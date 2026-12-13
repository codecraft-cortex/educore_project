"""
Tests bulletins : seed périodes, émission selon mode, moyennes trimestre/annuel, décision, PDF.
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta

from accounts.models import UserSchool
from schools.models import School, Subscription
from students.bulletin_averages import detail_annuel, detail_trimestre
from students.models import (
    Bulletin, Classe, Matiere, Niveau, Note, PeriodeEvaluation, Serie, Student,
)
from students.period_structure import (
    ensure_period_structure,
    is_periode_emise,
    periodes_emises,
)
from students.services import generate_bulletin_pdf

User = get_user_model()


def _school(subdomain='bull-periods'):
    s = School.objects.create(
        name='École Bulletins',
        subdomain=subdomain,
        mode_bulletin=School.MODE_BULLETIN_TRIMESTRIEL,
        seuil_admission=Decimal('10.00'),
        current_year='2025-2026',
    )
    Subscription.objects.create(
        school=s, plan='classic', duration_months=1,
        end_date=timezone.now() + timedelta(days=30),
    )
    return s


def _structure(school):
    niveau = Niveau.objects.create(school=school, nom='Terminale', ordre=1)
    serie = Serie.objects.create(school=school, nom='C', niveau=niveau)
    classe = Classe.objects.create(school=school, nom='Tle C', niveau=niveau, serie=serie)
    user = User.objects.create_user(username=f'admin_{school.subdomain}', password='test1234', role='readonly')
    UserSchool.objects.create(user=user, school=school, role='admin')
    m1 = Matiere.objects.create(school=school, nom='Mathématiques', code='MATH', coefficient=4, classe=classe)
    m2 = Matiere.objects.create(school=school, nom='Physique', code='PHY', coefficient=3, classe=classe)
    m3 = Matiere.objects.create(school=school, nom='Français', code='FR', coefficient=2, classe=classe)
    ensure_period_structure(school, '2025-2026')
    student = Student.objects.create(
        school=school, matricule='2026-001', nom='DUPONT', prenom='Jean', classe=classe,
    )
    return classe, user, m1, m2, m3, student


def _seq(school, numero):
    return PeriodeEvaluation.objects.get(
        school=school, annee_scolaire='2025-2026', type_periode='sequence', numero=numero,
    )


def _trim(school, numero):
    return PeriodeEvaluation.objects.get(
        school=school, annee_scolaire='2025-2026', type_periode='trimestre', numero=numero,
    )


def _annuel(school):
    return PeriodeEvaluation.objects.get(
        school=school, annee_scolaire='2025-2026', type_periode='annuel', numero=1,
    )


def _add_notes(school, student, periode, matieres, vals, user):
    for matiere, note in zip(matieres, vals):
        Note.objects.create(
            school=school, student=student, matiere=matiere, periode=periode,
            note=note, note_max=20, saisie_par=user,
        )


class PeriodStructureTests(TestCase):
    def setUp(self):
        self.school = _school('seed-periods')
        _structure(self.school)

    def test_seed_creates_6_seq_3_trim_1_annuel(self):
        qs = PeriodeEvaluation.objects.for_school(self.school).filter(annee_scolaire='2025-2026')
        self.assertEqual(qs.filter(type_periode='sequence').count(), 6)
        self.assertEqual(qs.filter(type_periode='trimestre').count(), 3)
        self.assertEqual(qs.filter(type_periode='annuel').count(), 1)

    def test_periodes_emises_trimestriel(self):
        self.school.mode_bulletin = School.MODE_BULLETIN_TRIMESTRIEL
        self.school.save(update_fields=['mode_bulletin'])
        keys = [(p.type_periode, p.numero) for p in periodes_emises(self.school)]
        self.assertEqual(keys, [
            ('sequence', 1), ('trimestre', 1),
            ('sequence', 3), ('trimestre', 2),
            ('sequence', 5), ('annuel', 1),
        ])
        self.assertFalse(is_periode_emise(self.school, _seq(self.school, 2)))
        self.assertTrue(is_periode_emise(self.school, _trim(self.school, 1)))

    def test_periodes_emises_sequentiel(self):
        self.school.mode_bulletin = School.MODE_BULLETIN_SEQUENTIEL
        self.school.save(update_fields=['mode_bulletin'])
        keys = [(p.type_periode, p.numero) for p in periodes_emises(self.school)]
        self.assertEqual(keys, [
            ('sequence', 1), ('sequence', 2), ('sequence', 3),
            ('sequence', 4), ('sequence', 5), ('sequence', 6),
            ('annuel', 1),
        ])
        self.assertTrue(is_periode_emise(self.school, _seq(self.school, 2)))


class AggregateAverageTests(TestCase):
    def setUp(self):
        self.school = _school('agg-avg')
        self.classe, self.user, self.m1, self.m2, self.m3, self.student = _structure(self.school)
        self.mats = [self.m1, self.m2, self.m3]

    def test_trimestre_moyenne_exacte(self):
        """
        S1: Math 16 (×4=64), Phy 14 (×3=42), Fr 12 (×2=24) → 130/9 = 14.44
        S2: Math 12 (×4=48), Phy 10 (×3=30), Fr 8  (×2=16) → 94/9  = 10.44
        T1 matières: Math 14, Phy 12, Fr 10 → (56+36+20)/9 = 12.44
        """
        _add_notes(self.school, self.student, _seq(self.school, 1), self.mats, [16, 14, 12], self.user)
        _add_notes(self.school, self.student, _seq(self.school, 2), self.mats, [12, 10, 8], self.user)
        t1 = _trim(self.school, 1)
        detail = detail_trimestre(self.school, self.student, t1)
        self.assertAlmostEqual(detail['moyenne_generale'], 12.44, places=1)
        self.assertAlmostEqual(detail['moy_seq_a'], 14.44, places=1)
        self.assertAlmostEqual(detail['moy_seq_b'], 10.44, places=1)

        b = Bulletin.objects.create(
            school=self.school, student=self.student, periode=t1, classe=self.classe,
        )
        moy = b.calculer_moyenne()
        self.assertAlmostEqual(float(moy), 12.44, places=1)

    def test_trimestre_une_seule_sequence(self):
        """Si seule S1 a des notes, la moyenne matière = note S1."""
        _add_notes(self.school, self.student, _seq(self.school, 1), self.mats, [16, 14, 12], self.user)
        detail = detail_trimestre(self.school, self.student, _trim(self.school, 1))
        self.assertAlmostEqual(detail['moyenne_generale'], 14.44, places=1)

    def test_annuel_moyenne_et_decision(self):
        """
        6 séquences avec moyennes 14.44 chacune → annuel 14.44 → admis (≥10).
        """
        for n in range(1, 7):
            _add_notes(self.school, self.student, _seq(self.school, n), self.mats, [16, 14, 12], self.user)
        annuel = _annuel(self.school)
        detail = detail_annuel(self.school, self.student, annuel)
        self.assertAlmostEqual(detail['moyenne_generale'], 14.44, places=1)
        self.assertEqual(detail['decision'], Bulletin.DECISION_ADMIS)
        self.assertEqual(detail['n_sequences'], 6)

        b = Bulletin.objects.create(
            school=self.school, student=self.student, periode=annuel, classe=self.classe,
        )
        b.calculer_moyenne()
        b.refresh_from_db()
        self.assertEqual(b.decision, Bulletin.DECISION_ADMIS)

    def test_annuel_redouble_sous_seuil(self):
        for n in range(1, 4):
            _add_notes(self.school, self.student, _seq(self.school, n), self.mats, [8, 8, 8], self.user)
        annuel = _annuel(self.school)
        b = Bulletin.objects.create(
            school=self.school, student=self.student, periode=annuel, classe=self.classe,
        )
        b.calculer_moyenne()
        b.refresh_from_db()
        self.assertEqual(float(b.moyenne_generale), 8.0)
        self.assertEqual(b.decision, Bulletin.DECISION_REDOUBLE)

    def test_annuel_partiel_divise_par_n(self):
        """2 séquences seulement → moyenne sur N=2 (pas /6)."""
        _add_notes(self.school, self.student, _seq(self.school, 1), self.mats, [16, 14, 12], self.user)
        _add_notes(self.school, self.student, _seq(self.school, 2), self.mats, [12, 10, 8], self.user)
        detail = detail_annuel(self.school, self.student, _annuel(self.school))
        expected = round((14.44 + 10.44) / 2, 2)
        self.assertAlmostEqual(detail['moyenne_generale'], expected, places=1)
        self.assertEqual(detail['n_sequences'], 2)


class EmissionGenerateApiTests(TestCase):
    def setUp(self):
        from core.tests.helpers import auth_client

        self.school = _school('emit-api')
        self.classe, self.user, self.m1, self.m2, self.m3, self.student = _structure(self.school)
        self.client = auth_client(self.user, school=self.school, role='admin')

    def _generate(self, periode):
        return self.client.post('/api/students/bulletins/generate/', {
            'classe_id': self.classe.id,
            'periode_id': periode.id,
        }, format='json')

    def test_teacher_cannot_generate_bulletins(self):
        """Génération réservée à l'admin école : un enseignant reçoit 403."""
        from core.tests.helpers import auth_client

        teacher_client = auth_client(self.user, school=self.school, role='teacher')
        resp = teacher_client.post('/api/students/bulletins/generate/', {
            'classe_id': self.classe.id,
            'periode_id': _seq(self.school, 1).id,
        }, format='json')
        self.assertEqual(resp.status_code, 403)
        # L'admin passe toujours
        resp_admin = self._generate(_seq(self.school, 1))
        self.assertIn(resp_admin.status_code, (200, 201))

    def test_trimestriel_refuse_s2(self):
        self.school.mode_bulletin = School.MODE_BULLETIN_TRIMESTRIEL
        self.school.save(update_fields=['mode_bulletin'])
        _add_notes(
            self.school, self.student, _seq(self.school, 1),
            [self.m1, self.m2, self.m3], [16, 14, 12], self.user,
        )
        _add_notes(
            self.school, self.student, _seq(self.school, 2),
            [self.m1, self.m2, self.m3], [12, 10, 8], self.user,
        )
        resp = self._generate(_seq(self.school, 2))
        self.assertEqual(resp.status_code, 400)

    def test_trimestriel_accepte_t1(self):
        self.school.mode_bulletin = School.MODE_BULLETIN_TRIMESTRIEL
        self.school.save(update_fields=['mode_bulletin'])
        _add_notes(
            self.school, self.student, _seq(self.school, 1),
            [self.m1, self.m2, self.m3], [16, 14, 12], self.user,
        )
        _add_notes(
            self.school, self.student, _seq(self.school, 2),
            [self.m1, self.m2, self.m3], [12, 10, 8], self.user,
        )
        resp = self._generate(_trim(self.school, 1))
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['generated'], 1)

    def test_sequentiel_accepte_s2(self):
        self.school.mode_bulletin = School.MODE_BULLETIN_SEQUENTIEL
        self.school.save(update_fields=['mode_bulletin'])
        _add_notes(
            self.school, self.student, _seq(self.school, 2),
            [self.m1, self.m2, self.m3], [12, 10, 8], self.user,
        )
        resp = self._generate(_seq(self.school, 2))
        self.assertEqual(resp.status_code, 201)


class PdfMultiPeriodTests(TestCase):
    def setUp(self):
        self.school = _school('pdf-multi')
        self.classe, self.user, self.m1, self.m2, self.m3, self.student = _structure(self.school)
        mats = [self.m1, self.m2, self.m3]
        for n in range(1, 7):
            _add_notes(self.school, self.student, _seq(self.school, n), mats, [16, 14, 12], self.user)

    def test_pdf_trimestre_non_vide(self):
        t1 = _trim(self.school, 1)
        b = Bulletin.objects.create(
            school=self.school, student=self.student, periode=t1, classe=self.classe,
        )
        b.calculer_moyenne()
        pdf = generate_bulletin_pdf(b)
        self.assertIsInstance(pdf, bytes)
        self.assertGreater(len(pdf), 1000)
        self.assertEqual(pdf[:4], b'%PDF')

    def test_pdf_annuel_non_vide(self):
        annuel = _annuel(self.school)
        b = Bulletin.objects.create(
            school=self.school, student=self.student, periode=annuel, classe=self.classe,
        )
        b.calculer_moyenne()
        self.assertEqual(b.decision, Bulletin.DECISION_ADMIS)
        pdf = generate_bulletin_pdf(b)
        self.assertIsInstance(pdf, bytes)
        self.assertGreater(len(pdf), 1000)
        self.assertEqual(pdf[:4], b'%PDF')
