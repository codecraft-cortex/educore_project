"""
EduCore – Tests étape 5e : Examens & Emploi du temps
"""
from datetime import date, time, timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from schools.models import School, Subscription
from students.models import Niveau, Classe, Matiere, Student
from exams.models import Salle, ExamSession, Epreuve, EmploiDuTemps
from exams.services import (
    generate_convocation_pdf,
    check_all_conflicts,
    export_emploi_du_temps_excel,
    export_emploi_du_temps_pdf,
    export_emploi_du_temps_word,
)

User = get_user_model()


def make_school():
    s = School.objects.create(name="École Exams", subdomain="exams")
    Subscription.objects.create(school=s, plan='classic', duration_months=1, end_date=timezone.now()+timedelta(days=30))
    return s

def make_structure(school):
    from accounts.models import UserSchool
    user = User.objects.create_user(username='prof_e', password='test', role='readonly')
    UserSchool.objects.create(user=user, school=school, role='teacher')
    niveau  = Niveau.objects.create(school=school, nom='Terminale', ordre=1)
    classe  = Classe.objects.create(school=school, nom='Tle A', niveau=niveau)
    classe2 = Classe.objects.create(school=school, nom='Tle B', niveau=niveau)
    matiere = Matiere.objects.create(school=school, nom='Maths', coefficient=4, classe=classe)
    matiere2= Matiere.objects.create(school=school, nom='Physique', coefficient=3, classe=classe)
    salle   = Salle.objects.create(school=school, nom='Salle 101', capacite=40)
    salle2  = Salle.objects.create(school=school, nom='Salle 102', capacite=35)
    session = ExamSession.objects.create(
        school=school, nom='Compo T1 2025-2026',
        type_examen='composition', annee_scolaire='2025-2026',
        date_debut=date(2026, 1, 10), date_fin=date(2026, 1, 15),
    )
    return user, niveau, classe, classe2, matiere, matiere2, salle, salle2, session

def make_student(school, classe):
    return Student.objects.create(school=school, matricule='S001', nom='DUPONT', prenom='Jean', classe=classe)


class SalleTests(TestCase):
    def setUp(self):
        self.school = make_school()

    def test_creer_salle(self):
        s = Salle.objects.create(school=self.school, nom='Amphi', capacite=100)
        self.assertEqual(str(s), "Amphi (100 places)")

    def test_salle_unique_par_ecole(self):
        Salle.objects.create(school=self.school, nom='Salle A', capacite=30)
        with self.assertRaises(Exception):
            Salle.objects.create(school=self.school, nom='Salle A', capacite=30)


class ExamSessionTests(TestCase):
    def setUp(self):
        self.school = make_school()
        self.user, self.niveau, self.classe, self.classe2, self.matiere, self.matiere2, self.salle, self.salle2, self.session = make_structure(self.school)

    def test_session_creee(self):
        self.assertEqual(str(self.session), "Compo T1 2025-2026 (2025-2026)")

    def test_nb_epreuves_initial(self):
        self.assertEqual(self.session.epreuves.count(), 0)

    def test_creer_epreuve(self):
        ep = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere, classe=self.classe,
            salle=self.salle, date=date(2026,1,10),
            heure_debut=time(8,0), heure_fin=time(10,0), duree_minutes=120,
        )
        self.assertEqual(self.session.epreuves.count(), 1)
        self.assertIn('Maths', str(ep))

    def test_session_date_fin_avant_debut_invalide(self):
        from django.core.exceptions import ValidationError
        s = ExamSession(
            school=self.school, nom='Test', type_examen='composition',
            annee_scolaire='2025-2026',
            date_debut=date(2026,1,15), date_fin=date(2026,1,10),
        )
        with self.assertRaises(ValidationError):
            s.clean()


class ConflitTests(TestCase):
    def setUp(self):
        self.school = make_school()
        self.user, self.niveau, self.classe, self.classe2, self.matiere, self.matiere2, self.salle, self.salle2, self.session = make_structure(self.school)

    def test_pas_conflit_horaires_differents(self):
        ep1 = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere, classe=self.classe, salle=self.salle,
            date=date(2026,1,10), heure_debut=time(8,0), heure_fin=time(10,0), duree_minutes=120,
        )
        ep2 = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere2, classe=self.classe2, salle=self.salle,
            date=date(2026,1,10), heure_debut=time(10,30), heure_fin=time(12,30), duree_minutes=120,
        )
        self.assertEqual(len(ep1.check_conflicts()), 0)

    def test_pas_de_conflit_salle_meme_horaire(self):
        """La classe représente sa salle : pas de conflit salle entre classes différentes."""
        ep1 = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere, classe=self.classe, salle=self.salle,
            date=date(2026,1,10), heure_debut=time(8,0), heure_fin=time(10,0), duree_minutes=120,
        )
        ep2 = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere2, classe=self.classe2, salle=self.salle,
            date=date(2026,1,10), heure_debut=time(8,0), heure_fin=time(10,0), duree_minutes=120,
        )
        conflicts = ep2.check_conflicts()
        types = [c['type'] for c in conflicts]
        self.assertNotIn('salle', types)
        self.assertEqual(len(ep1.check_conflicts()), 0)

    def test_conflit_classe_meme_horaire(self):
        ep1 = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere, classe=self.classe, salle=self.salle,
            date=date(2026,1,10), heure_debut=time(8,0), heure_fin=time(10,0), duree_minutes=120,
        )
        ep2 = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere2, classe=self.classe, salle=self.salle2,
            date=date(2026,1,10), heure_debut=time(8,0), heure_fin=time(10,0), duree_minutes=120,
        )
        conflicts = ep2.check_conflicts()
        types = [c['type'] for c in conflicts]
        self.assertIn('classe', types)

    def test_check_all_conflicts(self):
        result = check_all_conflicts(self.school)
        self.assertIn('total_conflicts', result)
        self.assertIn('has_conflicts', result)
        self.assertIsInstance(result['conflicts'], dict)


class EmploiDuTempsTests(TestCase):
    def setUp(self):
        self.school = make_school()
        self.user, self.niveau, self.classe, self.classe2, self.matiere, self.matiere2, self.salle, self.salle2, self.session = make_structure(self.school)

    def test_creer_creneau(self):
        edt = EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            enseignant=self.user, salle=self.salle,
            jour=0, heure_debut=time(8,0), heure_fin=time(10,0),
            annee_scolaire='2025-2026',
        )
        self.assertIn('Tle A', str(edt))
        self.assertIn('Maths', str(edt))

    def test_heure_fin_avant_debut_invalide(self):
        from django.core.exceptions import ValidationError
        edt = EmploiDuTemps(
            school=self.school, classe=self.classe, matiere=self.matiere,
            jour=0, heure_debut=time(10,0), heure_fin=time(8,0),
            annee_scolaire='2025-2026',
        )
        with self.assertRaises(ValidationError):
            edt.clean()

    def test_pas_de_conflit_salle_edt(self):
        """La classe représente sa salle : pas de conflit salle entre classes différentes."""
        EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            salle=self.salle, jour=0,
            heure_debut=time(8,0), heure_fin=time(10,0), annee_scolaire='2025-2026',
        )
        edt2 = EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe2, matiere=self.matiere2,
            salle=self.salle, jour=0,
            heure_debut=time(8,0), heure_fin=time(10,0), annee_scolaire='2025-2026',
        )
        conflicts = edt2.check_conflicts()
        types = [c['type'] for c in conflicts]
        self.assertNotIn('salle', types)

    def test_pas_conflit_jours_differents(self):
        edt1 = EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            salle=self.salle, jour=0,
            heure_debut=time(8,0), heure_fin=time(10,0), annee_scolaire='2025-2026',
        )
        edt2 = EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe2, matiere=self.matiere2,
            salle=self.salle, jour=1,
            heure_debut=time(8,0), heure_fin=time(10,0), annee_scolaire='2025-2026',
        )
        self.assertEqual(len(edt2.check_conflicts()), 0)

    def test_creneaux_adjacents_autorises(self):
        """08–10 puis 10–12 (ou 10:05) sur la même classe : pas de conflit."""
        EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            jour=0, heure_debut=time(8, 0), heure_fin=time(10, 0),
            annee_scolaire='2025-2026',
        )
        adjacent = EmploiDuTemps(
            school=self.school, classe=self.classe, matiere=self.matiere2,
            jour=0, heure_debut=time(10, 0), heure_fin=time(12, 0),
            annee_scolaire='2025-2026',
        )
        self.assertEqual(len(adjacent.check_conflicts()), 0)
        slightly_after = EmploiDuTemps(
            school=self.school, classe=self.classe, matiere=self.matiere2,
            jour=0, heure_debut=time(10, 5), heure_fin=time(12, 0),
            annee_scolaire='2025-2026',
        )
        self.assertEqual(len(slightly_after.check_conflicts()), 0)

    def test_export_excel(self):
        EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            salle=self.salle, jour=0,
            heure_debut=time(8,0), heure_fin=time(10,0), annee_scolaire='2025-2026',
        )
        excel = export_emploi_du_temps_excel(self.school, '2025-2026')
        self.assertIsInstance(excel, bytes)
        self.assertEqual(excel[:2], b'PK')

    def test_export_pdf(self):
        EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            salle=self.salle, jour=0,
            heure_debut=time(8, 0), heure_fin=time(10, 0), annee_scolaire='2025-2026',
        )
        pdf = export_emploi_du_temps_pdf(self.school, '2025-2026')
        self.assertIsInstance(pdf, bytes)
        self.assertEqual(pdf[:4], b'%PDF')

    def test_export_word(self):
        EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            salle=self.salle, jour=0,
            heure_debut=time(8, 0), heure_fin=time(10, 0), annee_scolaire='2025-2026',
        )
        docx = export_emploi_du_temps_word(self.school, '2025-2026')
        self.assertIsInstance(docx, bytes)
        self.assertEqual(docx[:2], b'PK')


class ConvocationPDFTests(TestCase):
    def setUp(self):
        self.school = make_school()
        self.user, self.niveau, self.classe, self.classe2, self.matiere, self.matiere2, self.salle, self.salle2, self.session = make_structure(self.school)
        self.student = make_student(self.school, self.classe)
        self.epreuve = Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere, classe=self.classe, salle=self.salle,
            date=date(2026,1,10), heure_debut=time(8,0), heure_fin=time(10,0), duree_minutes=120,
        )

    def test_generer_convocation_pdf(self):
        pdf = generate_convocation_pdf(self.epreuve, self.student)
        self.assertIsInstance(pdf, bytes)
        self.assertGreater(len(pdf), 500)
        self.assertEqual(pdf[:4], b'%PDF')

    def test_convocation_sans_salle(self):
        self.epreuve.salle = None
        self.epreuve.save()
        pdf = generate_convocation_pdf(self.epreuve, self.student)
        self.assertEqual(pdf[:4], b'%PDF')
