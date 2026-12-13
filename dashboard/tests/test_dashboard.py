"""
EduCore – Tests étape 5c : Dashboard & Statistiques
"""
import uuid
from django.core.cache import cache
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
    get_teacher_performance_kpis,
    _get_alertes,
    _get_recent_activity,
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
        # Cache locmem persistant entre les tests du même processus :
        # on repart d'un cache vide pour chaque test.
        cache.clear()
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

    def test_activity_feed_inclut_notes_presence_paiements(self):
        """Le flux d'activité montre qui a saisi notes / pointé / encaissé."""
        periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Séquence 1', type_periode='sequence',
            numero=1, annee_scolaire='2025-2026',
            date_debut=date.today() - timedelta(days=20),
            date_fin=date.today() - timedelta(days=10),
        )
        Note.objects.create(
            school=self.school, student=self.students[0], matiere=self.matiere,
            periode=periode, note=12, saisie_par=self.prof,
        )
        AttendanceSession.objects.create(
            school=self.school, classe=self.classe, date=date.today(),
            recorded_by=self.prof, is_complete=True,
        )
        make_transaction(self.school, self.students[0], self.fee_type, self.comptable, 15000)

        activity = _get_recent_activity(self.school)
        codes = {a['code'] for a in activity}
        self.assertIn('ACTIVITY_NOTES', codes)
        self.assertIn('ACTIVITY_ATTENDANCE', codes)
        self.assertIn('ACTIVITY_PAYMENT', codes)

        notes_item = next(a for a in activity if a['code'] == 'ACTIVITY_NOTES')
        self.assertIn('prof_d', notes_item['title'])
        self.assertIn('1 note', notes_item['message'])

        att_item = next(a for a in activity if a['code'] == 'ACTIVITY_ATTENDANCE')
        self.assertIn('prof_d', att_item['title'])

        pay_item = next(a for a in activity if a['code'] == 'ACTIVITY_PAYMENT')
        self.assertIn('compta_d', pay_item['title'])
        self.assertIn('15 000', pay_item['message'])

        # Fusionné dans les alertes (source 'activity', priorité basse)
        alertes = _get_alertes(self.school, _get_subscription_alert(self.school), {
            'eleves_sans_paiement': 0, 'total_creances_estimees': 0,
        })
        self.assertTrue(any(a.get('source') == 'activity' for a in alertes))

    def test_activity_feed_ignore_vieilles_actions(self):
        """Les actions de plus de 7 jours n'apparaissent pas."""
        from attendance.models import AttendanceSession as Sess
        old = timezone.now() - timedelta(days=15)
        periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Séq 0', type_periode='sequence',
            numero=2, annee_scolaire='2025-2026',
            date_debut=date.today() - timedelta(days=30),
            date_fin=date.today() - timedelta(days=20),
        )
        note = Note.objects.create(
            school=self.school, student=self.students[0], matiere=self.matiere,
            periode=periode, note=12, saisie_par=self.prof,
        )
        Note.objects.filter(pk=note.pk).update(created_at=old)
        sess = Sess.objects.create(
            school=self.school, classe=self.classe, date=date.today() - timedelta(days=15),
            recorded_by=self.prof,
        )
        Sess.objects.filter(pk=sess.pk).update(created_at=old)
        self.assertEqual(_get_recent_activity(self.school), [])


# ─────────────────────────────────────────────
# Tests Dashboard Comptable
# ─────────────────────────────────────────────
class AccountantDashboardTests(TestCase):

    def setUp(self):
        cache.clear()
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


# ─────────────────────────────────────────────
# KPI enseignants (taux de réussite)
# ─────────────────────────────────────────────
class TeacherPerformanceKpiTests(TestCase):

    def setUp(self):
        self.school = make_school(name='École KPI', subdomain='kpi-ens')
        self.school.seuil_admission = 10
        self.school.current_year = '2025-2026'
        self.school.save(update_fields=['seuil_admission', 'current_year'])
        self.admin, self.comptable, self.prof = make_users(self.school)
        self.prof2 = User.objects.create_user(username='prof_kpi2', password='test', role='readonly')
        from accounts.models import UserSchool
        UserSchool.objects.create(user=self.prof2, school=self.school, role='teacher')

        self.niveau, self.classe, self.matiere = make_academic(self.school, self.prof)
        self.matiere.set_enseignants([self.prof])

        self.classe_b = Classe.objects.create(
            school=self.school, nom='Tle B', niveau=self.niveau, titulaire=self.prof2,
        )
        self.matiere_phys = Matiere.objects.create(
            school=self.school, nom='Physique', code='PHYS',
            coefficient=3, classe=self.classe_b,
        )
        self.matiere_phys.set_enseignants([self.prof2])

        # Maths co-enseignée
        self.matiere_co = Matiere.objects.create(
            school=self.school, nom='Maths avancée', code='MATH2',
            coefficient=4, classe=self.classe,
        )
        self.matiere_co.set_enseignants([self.prof, self.prof2])

        self.periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Trimestre 1', type_periode='trimestre',
            numero=1, annee_scolaire='2025-2026', is_active=True,
        )
        self.students = make_students(self.school, self.classe, 4)
        self.students_b = []
        for i in range(2):
            self.students_b.append(Student.objects.create(
                school=self.school,
                matricule=f'B{i:03d}',
                nom=f'NOMB{i}',
                prenom=f'PrenomB{i}',
                classe=self.classe_b,
            ))

    def _note(self, student, matiere, value, note_max=20):
        return Note.objects.create(
            school=self.school,
            student=student,
            matiere=matiere,
            periode=self.periode,
            note=value,
            note_max=note_max,
            saisie_par=self.prof,
        )

    def test_classement_matiere_et_meilleur_enseignant(self):
        # Maths : 3 réussites / 4 → 75%
        for i, val in enumerate([14, 12, 11, 8]):
            self._note(self.students[i], self.matiere, val)
        # Physique : 2/2 → 100% → top matière, prof2
        self._note(self.students_b[0], self.matiere_phys, 15)
        self._note(self.students_b[1], self.matiere_phys, 13)

        data = get_teacher_performance_kpis(
            self.school, periode_id=self.periode.id,
        )
        self.assertTrue(data['success'])
        self.assertEqual(data['seuil_admission'], 10.0)
        self.assertGreaterEqual(len(data['classement_matieres']), 2)

        top = data['classement_matieres'][0]
        self.assertEqual(top['matiere_nom'], 'Physique')
        self.assertEqual(top['classe_nom'], 'Tle B')
        self.assertEqual(top['taux_reussite'], 100.0)
        self.assertEqual(len(top['enseignants']), 1)
        self.assertEqual(top['enseignants'][0]['id'], self.prof2.id)

        best = data['meilleur_enseignant']
        self.assertIsNotNone(best)
        self.assertEqual(best['enseignant_id'], self.prof2.id)
        self.assertEqual(best['taux_reussite'], 100.0)

    def test_matiere_multi_enseignants_listes(self):
        for i, val in enumerate([16, 15, 14, 13]):
            self._note(self.students[i], self.matiere_co, val)

        data = get_teacher_performance_kpis(
            self.school, periode_id=self.periode.id, classe_id=self.classe.id,
        )
        row = next(r for r in data['classement_matieres'] if r['matiere_id'] == self.matiere_co.id)
        self.assertTrue(row['multi_enseignants'])
        ids = {e['id'] for e in row['enseignants']}
        self.assertEqual(ids, {self.prof.id, self.prof2.id})

        # Les deux enseignants apparaissent dans le classement agrégé
        ens_ids = {e['enseignant_id'] for e in data['classement_enseignants']}
        self.assertEqual(ens_ids, {self.prof.id, self.prof2.id})

    def test_meme_enseignant_plusieurs_matieres(self):
        # Prof enseigne Maths (classe A) et Physique (on lui assigne aussi)
        self.matiere_phys.add_enseignant(self.prof)
        for i, val in enumerate([18, 17, 16, 15]):
            self._note(self.students[i], self.matiere, val)
        self._note(self.students_b[0], self.matiere_phys, 12)
        self._note(self.students_b[1], self.matiere_phys, 9)  # 1/2 = 50%

        data = get_teacher_performance_kpis(self.school, periode_id=self.periode.id)
        ens = next(
            e for e in data['classement_enseignants']
            if e['enseignant_id'] == self.prof.id
        )
        mat_names = {m['matiere_nom'] for m in ens['matieres']}
        self.assertIn('Maths', mat_names)
        self.assertIn('Physique', mat_names)
        self.assertGreaterEqual(ens['n_matieres'], 2)

    def test_filtre_classe(self):
        self._note(self.students[0], self.matiere, 14)
        self._note(self.students_b[0], self.matiere_phys, 14)
        data = get_teacher_performance_kpis(
            self.school, periode_id=self.periode.id, classe_id=self.classe.id,
        )
        classes = {r['classe_nom'] for r in data['classement_matieres']}
        self.assertEqual(classes, {'Tle A'})

    def test_vide_sans_notes(self):
        data = get_teacher_performance_kpis(self.school, periode_id=self.periode.id)
        self.assertTrue(data['success'])
        self.assertEqual(data['classement_matieres'], [])
        self.assertIsNone(data['meilleur_enseignant'])

