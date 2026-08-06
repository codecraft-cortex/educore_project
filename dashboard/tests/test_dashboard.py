"""
EduCore – Tests étape 5c : Dashboard & Statistiques
"""
import uuid
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta, date
from schools.models import School, Subscription
from students.models import Niveau, Classe, Student, Matiere, PeriodeEvaluation, Note
from finances.models import FeeType, Transaction
from attendance.models import Attendance, AttendanceSession
from dashboard.services import (
    get_admin_dashboard,
    get_accountant_dashboard,
    get_teacher_dashboard,
    get_finance_chart_data,
    get_attendance_stats,
    _get_alertes,
    _get_subscription_alert,
)

User = get_user_model()


def make_school(name="École Dashboard", subdomain="dashboard"):
    s = School.objects.create(name=name, subdomain=subdomain)
    Subscription.objects.create(
        school=s, plan='classic', duration_months=1,
        end_date=timezone.now() + timedelta(days=30),
    )
    return s


def make_users(school):
    from accounts.models import UserSchool
    admin = User.objects.create_user(username='admin_d', password='test', role='readonly')
    comptable = User.objects.create_user(username='compta_d', password='test', role='readonly')
    prof = User.objects.create_user(username='prof_d', password='test', role='readonly')
    UserSchool.objects.create(user=admin, school=school, role='admin')
    UserSchool.objects.create(user=comptable, school=school, role='accountant')
    UserSchool.objects.create(user=prof, school=school, role='teacher')
    return admin, comptable, prof


def make_academic(school, prof):
    niveau = Niveau.objects.create(school=school, nom='Terminale', ordre=1)
    classe = Classe.objects.create(school=school, nom='Tle A', niveau=niveau, titulaire=prof)
    matiere = Matiere.objects.create(school=school, nom='Maths', coefficient=4, classe=classe, enseignant=prof)
    return niveau, classe, matiere


def make_students(school, classe, n=5):
    students = []
    for i in range(n):
        s = Student.objects.create(school=school, matricule=f'S{i:03d}', nom=f'NOM{i}', prenom=f'Prenom{i}', classe=classe)
        students.append(s)
    return students


def make_transaction(school, student, fee_type, user, amount=20000, status='confirmed'):
    tx_uuid = str(uuid.uuid4()).replace('-', '')[:64]
    return Transaction.objects.create(
        school=school, student=student, fee_type=fee_type,
        amount=amount, payment_method='cash', recorded_by=user,
        receipt_number=f'REC-{uuid.uuid4().hex[:8]}',
        hash=uuid.uuid4().hex + uuid.uuid4().hex,
        status=status,
    )


# ─────────────────────────────────────────────
# Tests Dashboard Admin
# ─────────────────────────────────────────────
class AdminDashboardTests(TestCase):

    def setUp(self):
        self.school = make_school()
        self.admin, self.comptable, self.prof = make_users(self.school)
        self.niveau, self.classe, self.matiere = make_academic(self.school, self.prof)
        self.students = make_students(self.school, self.classe, 5)
        self.fee_type = FeeType.objects.create(school=self.school, name='Scolarité', amount=50000)

    def test_dashboard_retourne_dict(self):
        data = get_admin_dashboard(self.school)
        self.assertIsInstance(data, dict)
        self.assertEqual(data['role'], 'admin')

    def test_dashboard_contient_sections_requises(self):
        data = get_admin_dashboard(self.school)
        for key in ['eleves', 'finances', 'presences', 'creances', 'abonnement', 'alertes', 'referral']:
            self.assertIn(key, data)
        self.assertIn('progress', data['referral'])
        self.assertIn('can_claim', data['referral'])

    def test_eleves_total_correct(self):
        data = get_admin_dashboard(self.school)
        self.assertEqual(data['eleves']['total'], 5)

    def test_finances_total_encaisse(self):
        make_transaction(self.school, self.students[0], self.fee_type, self.admin, 20000)
        make_transaction(self.school, self.students[1], self.fee_type, self.admin, 30000)
        data = get_admin_dashboard(self.school)
        self.assertEqual(data['finances']['total_encaisse'], 50000.0)

    def test_transaction_annulee_exclue(self):
        make_transaction(self.school, self.students[0], self.fee_type, self.admin, 20000, status='cancelled')
        data = get_admin_dashboard(self.school)
        self.assertEqual(data['finances']['total_encaisse'], 0.0)

    def test_encaissements_par_mois_format(self):
        make_transaction(self.school, self.students[0], self.fee_type, self.admin, 20000)
        data = get_admin_dashboard(self.school)
        for item in data['finances']['encaissements_par_mois']:
            self.assertIn('mois', item)
            self.assertIn('total', item)
            self.assertIn('count', item)

    def test_classes_total(self):
        data = get_admin_dashboard(self.school)
        self.assertEqual(data['eleves']['total_classes'], 1)


# ─────────────────────────────────────────────
# Tests Dashboard Comptable
# ─────────────────────────────────────────────
class AccountantDashboardTests(TestCase):

    def setUp(self):
        self.school = make_school("École Compta", "compta")
        self.admin, self.comptable, self.prof = make_users(self.school)
        self.niveau, self.classe, self.matiere = make_academic(self.school, self.prof)
        self.students = make_students(self.school, self.classe, 3)
        self.fee_type = FeeType.objects.create(school=self.school, name='Pension', amount=30000)

    def test_dashboard_comptable_retourne_dict(self):
        data = get_accountant_dashboard(self.school)
        self.assertIsInstance(data, dict)
        self.assertEqual(data['role'], 'accountant')

    def test_sections_requises(self):
        data = get_accountant_dashboard(self.school)
        for key in ['resume', 'transactions_recentes', 'types_frais']:
            self.assertIn(key, data)

    def test_transactions_recentes_limit_10(self):
        for i in range(15):
            make_transaction(self.school, self.students[0], self.fee_type, self.comptable, 10000)
        data = get_accountant_dashboard(self.school)
        self.assertLessEqual(len(data['transactions_recentes']), 10)

    def test_resume_total_correct(self):
        make_transaction(self.school, self.students[0], self.fee_type, self.comptable, 30000)
        make_transaction(self.school, self.students[1], self.fee_type, self.comptable, 30000)
        data = get_accountant_dashboard(self.school)
        self.assertEqual(data['resume']['total_encaisse'], 60000.0)


# ─────────────────────────────────────────────
# Tests Dashboard Enseignant
# ─────────────────────────────────────────────
class TeacherDashboardTests(TestCase):

    def setUp(self):
        self.school = make_school("École Prof", "prof")
        self.admin, self.comptable, self.prof = make_users(self.school)
        self.niveau, self.classe, self.matiere = make_academic(self.school, self.prof)
        self.students = make_students(self.school, self.classe, 3)
        self.periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='T1', type_periode='trimestre', numero=1, annee_scolaire='2025-2026'
        )

    def test_dashboard_prof_retourne_dict(self):
        data = get_teacher_dashboard(self.school, self.prof)
        self.assertIsInstance(data, dict)
        self.assertEqual(data['role'], 'teacher')

    def test_mes_classes_contient_classe_titulaire(self):
        data = get_teacher_dashboard(self.school, self.prof)
        noms = [c['nom'] for c in data['mes_classes']]
        self.assertIn('Tle A', noms)

    def test_mes_matieres_contient_maths(self):
        data = get_teacher_dashboard(self.school, self.prof)
        noms = [m['nom'] for m in data['mes_matieres']]
        self.assertIn('Maths', noms)

    def test_notes_recentes_format(self):
        Note.objects.create(
            school=self.school, student=self.students[0], matiere=self.matiere,
            periode=self.periode, note=15, note_max=20, saisie_par=self.prof,
        )
        data = get_teacher_dashboard(self.school, self.prof)
        self.assertEqual(len(data['notes_recentes']), 1)
        self.assertIn('note', data['notes_recentes'][0])


# ─────────────────────────────────────────────
# Tests Graphiques Finances
# ─────────────────────────────────────────────
class FinanceChartTests(TestCase):

    def setUp(self):
        self.school = make_school("École Chart", "chart")
        self.admin, self.comptable, self.prof = make_users(self.school)
        self.niveau, self.classe, self.matiere = make_academic(self.school, self.prof)
        self.students = make_students(self.school, self.classe, 2)
        self.fee_type = FeeType.objects.create(school=self.school, name='Frais', amount=20000)

    def test_chart_par_mois(self):
        make_transaction(self.school, self.students[0], self.fee_type, self.admin, 20000)
        data = get_finance_chart_data(self.school, periode='month')
        self.assertIn('series', data)
        self.assertIn('par_type_frais', data)
        self.assertIn('total_periode', data)
        self.assertEqual(data['periode'], 'month')

    def test_chart_par_semaine(self):
        make_transaction(self.school, self.students[0], self.fee_type, self.admin, 20000)
        data = get_finance_chart_data(self.school, periode='week')
        self.assertEqual(data['periode'], 'week')
        self.assertGreater(len(data['series']), 0)

    def test_chart_total_correct(self):
        make_transaction(self.school, self.students[0], self.fee_type, self.admin, 20000)
        make_transaction(self.school, self.students[1], self.fee_type, self.admin, 30000)
        data = get_finance_chart_data(self.school, periode='month')
        self.assertEqual(data['total_periode'], 50000.0)


# ─────────────────────────────────────────────
# Tests Statistiques Présences
# ─────────────────────────────────────────────
class AttendanceStatsTests(TestCase):

    def setUp(self):
        self.school = make_school("École Présence", "presence")
        self.admin, self.comptable, self.prof = make_users(self.school)
        self.niveau, self.classe, self.matiere = make_academic(self.school, self.prof)
        self.students = make_students(self.school, self.classe, 4)
        self.today = date.today()

    def _add_attendance(self, student, status='present'):
        return Attendance.objects.create(
            school=self.school, student=student, classe=self.classe,
            recorded_by=self.prof, date=self.today, status=status,
        )

    def test_stats_presences_format(self):
        data = get_attendance_stats(self.school)
        self.assertIn('global', data)
        self.assertIn('par_classe', data)
        self.assertIn('periode', data)

    def test_taux_presence_calcul(self):
        self._add_attendance(self.students[0], 'present')
        self._add_attendance(self.students[1], 'present')
        self._add_attendance(self.students[2], 'absent')
        self._add_attendance(self.students[3], 'present')
        data = get_attendance_stats(self.school)
        self.assertEqual(data['global']['present'], 3)
        self.assertEqual(data['global']['absent'], 1)

    def test_stats_filtrees_par_classe(self):
        # Créer une autre classe
        classe2 = Classe.objects.create(school=self.school, nom='Tle B', niveau=self.niveau)
        student2 = Student.objects.create(school=self.school, matricule='S999', nom='X', prenom='Y', classe=classe2)
        Attendance.objects.create(school=self.school, student=student2, classe=classe2, recorded_by=self.prof, date=self.today, status='absent')
        self._add_attendance(self.students[0], 'present')

        data = get_attendance_stats(self.school, classe_id=self.classe.id)
        # Doit contenir seulement les présences de la classe filtrée
        self.assertEqual(data['global']['total'], 1)


# ─────────────────────────────────────────────
# Tests Alertes
# ─────────────────────────────────────────────
class AlertesTests(TestCase):

    def setUp(self):
        self.school = make_school("École Alertes", "alertes")

    def test_alerte_abonnement_expirant(self):
        sub = self.school.subscription
        sub.end_date = timezone.now() + timedelta(days=3)
        sub.save()
        sub_info = _get_subscription_alert(self.school)
        self.assertTrue(sub_info['urgent'])

    def test_alerte_grace_period(self):
        sub = self.school.subscription
        sub.end_date = timezone.now() - timedelta(days=2)
        sub.save()
        sub_info = _get_subscription_alert(self.school)
        self.assertEqual(sub_info['status'], 'grace')
        alertes = _get_alertes(self.school, sub_info, {'eleves_sans_paiement': 0, 'total_creances_estimees': 0})
        codes = [a['code'] for a in alertes]
        self.assertIn('SUBSCRIPTION_GRACE', codes)

    def test_alerte_expire(self):
        sub = self.school.subscription
        sub.end_date = timezone.now() - timedelta(days=10)
        sub.save()
        sub_info = _get_subscription_alert(self.school)
        self.assertEqual(sub_info['status'], 'expired')
        alertes = _get_alertes(self.school, sub_info, {'eleves_sans_paiement': 0, 'total_creances_estimees': 0})
        codes = [a['code'] for a in alertes]
        self.assertIn('SUBSCRIPTION_EXPIRED', codes)

    def test_alerte_creances(self):
        sub_info = _get_subscription_alert(self.school)
        alertes = _get_alertes(
            self.school, sub_info,
            {'eleves_sans_paiement': 5, 'total_creances_estimees': 100000}
        )
        codes = [a['code'] for a in alertes]
        self.assertIn('UNPAID_STUDENTS', codes)

    def test_alertes_triees_par_priorite(self):
        sub = self.school.subscription
        sub.end_date = timezone.now() - timedelta(days=10)
        sub.save()
        sub_info = _get_subscription_alert(self.school)
        alertes = _get_alertes(
            self.school, sub_info,
            {'eleves_sans_paiement': 3, 'total_creances_estimees': 60000}
        )
        priorities = [a['priority'] for a in alertes]
        self.assertEqual(priorities, sorted(priorities))

    def test_pas_alerte_si_tout_ok(self):
        sub_info = _get_subscription_alert(self.school)
        alertes = _get_alertes(
            self.school, sub_info,
            {'eleves_sans_paiement': 0, 'total_creances_estimees': 0}
        )
        self.assertEqual(len(alertes), 0)
