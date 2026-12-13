"""
EduCore – Tests P3 : conflits, append-only, permissions structure (JWT)
"""
from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import UserSchool
from core.tests.helpers import auth_client, make_school, make_user
from exams.models import Salle, ExamSession, Epreuve, EmploiDuTemps
from exams.serializers import EpreuveSerializer, EmploiDuTempsSerializer
from finances.models import FeeType, Transaction
from finances.services.transaction_service import TransactionService
from finances.tests.keys import ensure_test_rsa_keys
from students.models import Niveau, Classe, Matiere, Student

User = get_user_model()
TEST_KEYS_DIR = '/tmp/educore_keys_p3'


class ConflictBlockTests(TestCase):
    def setUp(self):
        self.school = make_school('École Conflicts', 'conflicts-p3')
        self.user = make_user('admin_cf', school=self.school, role='admin')
        self.niveau = Niveau.objects.create(school=self.school, nom='Terminale', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='Tle A', niveau=self.niveau)
        self.classe2 = Classe.objects.create(school=self.school, nom='Tle B', niveau=self.niveau)
        self.matiere = Matiere.objects.create(
            school=self.school, nom='Maths', coefficient=4, classe=self.classe,
        )
        self.matiere2 = Matiere.objects.create(
            school=self.school, nom='Physique', coefficient=3, classe=self.classe2,
        )
        self.salle = Salle.objects.create(school=self.school, nom='Salle 101', capacite=40)
        self.session = ExamSession.objects.create(
            school=self.school, nom='Compo T1',
            type_examen='composition', annee_scolaire='2025-2026',
            date_debut=date(2026, 1, 10), date_fin=date(2026, 1, 15),
        )
        Epreuve.objects.create(
            school=self.school, session=self.session,
            matiere=self.matiere, classe=self.classe, salle=self.salle,
            date=date(2026, 1, 10), heure_debut=time(8, 0), heure_fin=time(10, 0),
            duree_minutes=120,
        )

    def test_serializer_allows_same_salle_different_classe(self):
        """Produit: pas de conflit salle (la classe = salle). Deux classes, même salle OK."""
        class Req:
            school = self.school

        serializer = EpreuveSerializer(
            data={
                'session': self.session.id,
                'matiere': self.matiere2.id,
                'classe': self.classe2.id,
                'salle': self.salle.id,
                'date': '2026-01-10',
                'heure_debut': '08:00:00',
                'heure_fin': '10:00:00',
                'duree_minutes': 120,
            },
            context={'request': Req()},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_serializer_blocks_classe_conflict(self):
        """Même classe + même créneau → conflit."""
        class Req:
            school = self.school

        serializer = EpreuveSerializer(
            data={
                'session': self.session.id,
                'matiere': self.matiere.id,
                'classe': self.classe.id,
                'salle': self.salle.id,
                'date': '2026-01-10',
                'heure_debut': '09:00:00',
                'heure_fin': '11:00:00',
                'duree_minutes': 120,
            },
            context={'request': Req()},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('conflicts', serializer.errors)

    def test_edt_serializer_blocks_classe_conflict(self):
        EmploiDuTemps.objects.create(
            school=self.school, classe=self.classe, matiere=self.matiere,
            enseignant=self.user, salle=self.salle,
            jour=0, heure_debut=time(8, 0), heure_fin=time(10, 0),
            annee_scolaire='2025-2026',
        )

        class Req:
            school = self.school

        serializer = EmploiDuTempsSerializer(
            data={
                'classe': self.classe.id,
                'matiere': self.matiere2.id,
                'enseignant': self.user.id,
                'salle': self.salle.id,
                'jour': 0,
                'heure_debut': '08:30:00',
                'heure_fin': '09:30:00',
                'annee_scolaire': '2025-2026',
            },
            context={'request': Req()},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('conflicts', serializer.errors)


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS_DIR}/public_key.pem',
)
class FinanceAppendOnlyTests(TestCase):
    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS_DIR)
        self.school = make_school('École Fin P3', 'fin-p3')
        self.user = make_user('acc_p3', school=self.school, role='accountant')
        self.niveau = Niveau.objects.create(school=self.school, nom='Terminale', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='Tle A', niveau=self.niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='P3-001',
            nom='TEST', prenom='Eleve', classe=self.classe,
        )
        self.fee_type = FeeType.objects.create(
            school=self.school, name='Scolarité', amount=50000,
        )

    def test_queryset_update_blocked(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=1000, payment_method='cash', recorded_by=self.user,
        )
        with self.assertRaises(ValueError):
            Transaction.objects.filter(pk=tx.pk).update(amount=1)

    def test_instance_delete_blocked(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=1000, payment_method='cash', recorded_by=self.user,
        )
        with self.assertRaises(ValueError):
            tx.delete()

    def test_genesis_create_locks_school(self):
        tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=self.fee_type,
            amount=5000, payment_method='cash', recorded_by=self.user,
        )
        self.assertEqual(tx.previous_hash, 'GENESIS')


@override_settings(ALLOWED_HOSTS=['*'])
class StructurePermissionsTests(TestCase):
    def setUp(self):
        self.school = make_school('École Perms', 'perms-p3')
        self.admin = make_user('admin_p3', school=self.school, role='admin')
        self.teacher = make_user('teacher_p3', school=self.school, role='teacher')

    def test_teacher_cannot_create_niveau(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.post(
            '/api/students/niveaux/',
            {'nom': '6ème', 'ordre': 1},
            format='json',
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_can_create_niveau(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.post(
            '/api/students/niveaux/',
            {'nom': '6ème', 'ordre': 1},
            format='json',
        )
        self.assertEqual(response.status_code, 201)

    def test_teacher_can_list_niveaux(self):
        Niveau.objects.create(school=self.school, nom='Terminale', ordre=1)
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.get('/api/students/niveaux/')
        self.assertEqual(response.status_code, 200)

    def test_teacher_cannot_create_emploi_du_temps(self):
        niveau = Niveau.objects.create(school=self.school, nom='Terminale', ordre=1)
        classe = Classe.objects.create(school=self.school, nom='Tle A', niveau=niveau)
        matiere = Matiere.objects.create(
            school=self.school, nom='Maths', coefficient=4, classe=classe,
        )
        salle = Salle.objects.create(school=self.school, nom='S1', capacite=30)
        client = auth_client(self.teacher, school=self.school, role='teacher')
        response = client.post(
            '/api/exams/emploi-du-temps/',
            {
                'classe': classe.id,
                'matiere': matiere.id,
                'enseignant': self.teacher.id,
                'salle': salle.id,
                'jour': 0,
                'heure_debut': '08:00:00',
                'heure_fin': '10:00:00',
                'annee_scolaire': '2025-2026',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 403)

    def test_multi_school_different_roles(self):
        school2 = make_school('École B', 'perms-b')
        UserSchool.objects.create(
            user=self.teacher, school=school2, role='admin',
        )
        client_t = auth_client(self.teacher, school=self.school, role='teacher')
        self.assertEqual(client_t.post('/api/students/niveaux/', {'nom': 'X', 'ordre': 9}, format='json').status_code, 403)
        client_a = auth_client(self.teacher, school=school2, role='admin')
        self.assertEqual(client_a.post('/api/students/niveaux/', {'nom': 'Y', 'ordre': 9}, format='json').status_code, 201)
