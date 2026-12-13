"""
Tests de la rubrique « Archives » : archivage d'une année, snapshot,
lecture seule (garde-fous), dossiers des années passées.
"""
from datetime import date, timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient

from core.tests.helpers import auth_client

from accounts.models import CustomUser, UserSchool
from schools.models import School, SchoolAcademicYear, Subscription
from students.archives import (
    archived_year_labels,
    archived_years_list,
    archive_year,
    assert_periode_writable,
    build_archive_snapshot,
    periode_year_archived,
    year_summary,
    year_periode_ids,
    year_classes_students,
)
from students.models import (
    Bulletin, Classe, HonorRollAward, Niveau, Note, PeriodeEvaluation, Student,
)
from students.services import generate_bulletin_pdf  # noqa: imported lazily elsewhere
from finances.models import FeeType, Transaction


PACKWAVE_EXPORT_KEYS_DIR = '/tmp/educore_keys_pension'


def _make_school(sub='arch'):
    school = School.objects.create(
        name='Collège Archives', subdomain=sub, city='Douala', country='Cameroun',
    )
    Subscription.objects.create(
        school=school, plan='classic', duration_months=1,
        end_date=timezone.now() + timedelta(days=30),
    )
    return school


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{PACKWAVE_EXPORT_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{PACKWAVE_EXPORT_KEYS_DIR}/public_key.pem',
)
class ArchiveYearTests(TestCase):

    def setUp(self):
        try:
            from finances.tests.keys import ensure_test_rsa_keys
            ensure_test_rsa_keys(PACKWAVE_EXPORT_KEYS_DIR)
        except Exception:
            pass
        self.school = _make_school()
        self.niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='6ème A', niveau=self.niveau)
        self.year_label = '2025-2026'
        self.periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Trimestre 1', type_periode='trimestre',
            numero=1, annee_scolaire=self.year_label, is_active=True,
        )
        self.e1 = Student.objects.create(
            school=self.school, matricule='AR-01', nom='MBA', prenom='Ada',
            classe=self.classe, sexe='F', annee_scolaire=self.year_label,
        )
        self.e2 = Student.objects.create(
            school=self.school, matricule='AR-02', nom='DAN', prenom='Ben',
            classe=self.classe, sexe='M', annee_scolaire=self.year_label,
        )
        self.user = CustomUser.objects.create_user(
            username='arch_user', password='x', role='readonly',
        )
        # Bulletins des deux élèves (la classe historique est portée par Bulletin)
        self.b1 = Bulletin.objects.create(
            school=self.school, student=self.e1, periode=self.periode,
            classe=self.classe, moyenne_generale=14.50, rang=1,
        )
        self.b2 = Bulletin.objects.create(
            school=self.school, student=self.e2, periode=self.periode,
            classe=self.classe, moyenne_generale=12.00, rang=2,
        )
        self.fee = FeeType.objects.create(school=self.school, name='Pension', amount=300000)
        self.tx = Transaction.objects.create(
            school=self.school, student=self.e1, fee_type=self.fee,
            amount=300000, payment_method='cash', recorded_by=self.user,
            receipt_number='REC-ARCH-1', hash='x', status='confirmed',
            academic_year=self.year_label,
        )
        self.year_entry = SchoolAcademicYear.objects.create(
            school=self.school, label=self.year_label, is_current=False,
        )
        # L'école a maintenant une année courante différente (2026-2027)
        self.next_entry = SchoolAcademicYear.objects.create(
            school=self.school, label='2026-2027', is_current=True,
        )

    def test_year_recensus(self):
        classes = year_classes_students(self.school, self.year_label)
        # Les bulletins pointent la classe → arbre classe → élèves
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0]['id'], self.classe.id)
        self.assertEqual(classes[0]['nom'], '6ème A')
        self.assertEqual(
            # Tri par nom : DAN (AR-02) avant MBA (AR-01)
            [st['matricule'] for st in classes[0]['students']],
            ['AR-02', 'AR-01'],
        )
        self.assertEqual(year_periode_ids(self.school, self.year_label), [self.periode.id])

    def test_archive_year_marks_and_snapshots(self):
        result = archive_year(self.school, self.year_entry)
        self.assertTrue(result['archived'])
        self.year_entry.refresh_from_db()
        self.assertTrue(self.year_entry.is_archived)
        self.assertIsNotNone(self.year_entry.archived_at)
        snapshot = self.year_entry.archive_snapshot
        self.assertEqual(
            self.periode.annee_scolaire in archived_year_labels(self.school),
            True,
        )
        self.assertTrue(self.year_entry.archive_snapshot.get('classes'))

        # Idempotent
        result2 = archive_year(self.school, self.year_entry)
        self.assertFalse(result2['archived'])

    def test_archive_summary_tree(self):
        archive_year(self.school, self.year_entry)
        summary = year_summary(self.school, self.year_label)
        self.assertTrue(summary['is_archived'])
        self.assertIn('classes', summary)
        self.assertEqual(summary['totals']['bulletins'], 2)
        self.assertEqual(summary['totals']['transactions_count'], 1)
        self.assertEqual(summary['totals']['transactions_total'], str(300000))
        all_students = [st for c in summary['classes'] for st in c['students']]
        self.assertTrue(
            any(st['matricule'] == 'AR-01' for st in all_students)
        )

    def test_garde_fou_ecriture(self):
        assert_periode_writable(self.school, self.periode)  # année non archivée : ok
        archive_year(self.school, self.year_entry)
        with self.assertRaises(PermissionDenied):
            assert_periode_writable(self.school, self.periode)
        self.assertTrue(periode_year_archived(self.school, self.periode))

    def test_archived_years_list(self):
        archive_year(self.school, self.year_entry)
        years = archived_years_list(self.school)
        self.assertEqual([y['label'] for y in years], [self.year_label])

    def test_api_archive_flow(self):
        self.admin = CustomUser.objects.create_user(
            username='arch_admin', password='x', role='readonly',
        )
        UserSchool.objects.create(user=self.admin, school=self.school, role='admin')
        self.client = auth_client(self.admin, school=self.school, role='admin')

        response = self.client.post(f'/api/schools/academic-years/{self.year_entry.pk}/archive/')
        self.assertEqual(response.status_code, 200)

        years_r = self.client.get('/api/students/archives/')
        self.assertIn(self.year_label, [y['label'] for y in years_r.json()['years']])

        tree_r = self.client.get(f'/api/students/archives/{self.year_label}/')
        self.assertEqual(tree_r.status_code, 200)

        roster = self.client.get(f'/api/students/archives/{self.year_label}/students/?search=AR-01')
        self.assertEqual(roster.json()['count'], 1)


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{PACKWAVE_EXPORT_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{PACKWAVE_EXPORT_KEYS_DIR}/public_key.pem',
)
class PortalArchiveTests(ArchiveYearTests):
    """Rubrique Archives côté portail élève / parent."""

    def setUp(self):
        super().setUp()
        self.parent = CustomUser.objects.create_user(
            username='arch_parent', password='x', role='readonly',
        )
        UserSchool.objects.create(user=self.parent, school=self.school, role='parent')
        from students.models import ParentAccess
        ParentAccess.objects.create(school=self.school, user=self.parent, student=self.e1)
        self.portal_client = auth_client(self.parent, school=self.school, role='parent')

    def test_portal_archive_years(self):
        archive_year(self.school, self.year_entry)
        r = self.portal_client.get('/api/portal/archives/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(self.year_label, [y['label'] for y in r.json()['years']])

    def test_portal_archive_students_and_dossier(self):
        archive_year(self.school, self.year_entry)

        # Seul l'élève lié au compte parent apparaît
        r = self.portal_client.get(f'/api/portal/archives/{self.year_label}/students/')
        self.assertEqual(r.status_code, 200)
        results = r.json()['results']
        self.assertEqual([st['matricule'] for st in results], ['AR-01'])

        # Dossier : bulletins + paiements (mais pas la note de l'autre élève)
        d = self.portal_client.get(f'/api/portal/archives/{self.year_label}/')
        self.assertEqual(d.status_code, 200)
        rows = d.json()['results']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['student']['matricule'], 'AR-01')
        self.assertEqual(len(row['bulletins']), 1)
        self.assertEqual(row['bulletins'][0]['rang'], 1)
        self.assertEqual(row['payments_total'], 300000.0)

    def test_portal_annual_year_not_listed_before_archive(self):
        r = self.portal_client.get('/api/portal/archives/')
        self.assertEqual(r.json()['years'], [])

    def test_portal_honor_roll_download_scoped(self):
        award = HonorRollAward.objects.create(
            school=self.school, student=self.e1, classe=self.classe,
            periode=self.periode, criterion='excellence',
            issued_by=self.user,
        )
        archive_year(self.school, self.year_entry)
        r = self.portal_client.get(f'/api/portal/archives/honor-roll/{award.pk}/download/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/pdf')

        # Une distinction de l'AUTRE élève (non lié) → 404
        other = HonorRollAward.objects.create(
            school=self.school, student=self.e2, classe=self.classe,
            periode=self.periode, criterion='assiduite',
            issued_by=self.user,
        )
        r2 = self.portal_client.get(f'/api/portal/archives/honor-roll/{other.pk}/download/')
        self.assertEqual(r2.status_code, 404)
