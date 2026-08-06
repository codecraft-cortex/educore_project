from django.test import TestCase

from core.tests.helpers import auth_client, make_school, make_user
from students.catalog_service import seed_catalog, sync_offers
from students.models import CatalogLevel, CatalogSubject, CatalogVariant, Classe, Matiere
from students.subject_catalog_service import seed_subject_catalog, sync_subject_offers


class SubjectCatalogApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_catalog()
        seed_subject_catalog()
        cls.school = make_school(name='LT Matieres', subdomain='lt-mat')
        cls.school.education_system = 'fr'
        cls.school.save(update_fields=['education_system'])
        cls.admin = make_user('mat-admin', school=cls.school, role='admin')
        cls.teacher = make_user('mat-teacher', school=cls.school, role='teacher')

        level = CatalogLevel.objects.get(code='6eme')
        sync_offers(cls.school, [
            {'catalog_level_id': level.id, 'group_code': 'M1'},
        ])
        cls.classe = Classe.objects.for_school(cls.school).get(nom='6ème M1')

    def setUp(self):
        self.client = auth_client(self.admin, school=self.school, role='admin')

    def test_subject_catalog_filtered_fr(self):
        res = self.client.get('/api/students/subject-catalog/')
        self.assertEqual(res.status_code, 200)
        codes = {s['code'] for s in res.data['subjects']}
        self.assertIn('FR', codes)
        self.assertIn('MATH', codes)
        self.assertNotIn('ENG', codes)

    def test_sync_offers_and_apply_to_class(self):
        fr = CatalogSubject.objects.get(code='FR')
        math = CatalogSubject.objects.get(code='MATH')
        sync_subject_offers(self.school, [fr.id, math.id])

        res = self.client.post(
            f'/api/students/classes/{self.classe.id}/subjects/',
            {'apply_suggested': True},
            format='json',
        )
        self.assertEqual(res.status_code, 201, res.data)
        names = {m['nom'] for m in res.data['matieres']}
        self.assertIn('Français', names)
        self.assertIn('Mathématiques', names)

    def test_assign_multiple_teachers_to_same_subject(self):
        fr = CatalogSubject.objects.get(code='FR')
        teacher2 = make_user('mat-teacher-2', school=self.school, role='teacher')
        sync_subject_offers(self.school, [fr.id])
        self.client.post(
            f'/api/students/classes/{self.classe.id}/subjects/',
            {'apply_suggested': True},
            format='json',
        )
        res = self.client.post('/api/students/matieres/assign-teacher/', {
            'enseignant_ids': [self.teacher.id, teacher2.id],
            'catalog_subject_id': fr.id,
            'classe_ids': [self.classe.id],
            'mode': 'add',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        matiere = Matiere.objects.for_school(self.school).get(
            classe=self.classe, catalog_subject=fr,
        )
        ids = set(matiere.enseignants.values_list('id', flat=True))
        self.assertEqual(ids, {self.teacher.id, teacher2.id})
        self.assertIn(matiere.enseignant_id, ids)

    def test_4eme_esp_suggests_espagnol(self):
        level = CatalogLevel.objects.get(code='4eme')
        variant = CatalogVariant.objects.get(level=level, code='ESP')
        sync_offers(self.school, [{
            'catalog_level_id': level.id,
            'catalog_variant_id': variant.id,
        }])
        classe = Classe.objects.for_school(self.school).get(nom='4ème ESP')
        # offer all fr subjects for suggestions
        ids = list(CatalogSubject.objects.filter(system='fr').values_list('id', flat=True))
        sync_subject_offers(self.school, ids)

        res = self.client.get(f'/api/students/classes/{classe.id}/subjects/')
        self.assertEqual(res.status_code, 200)
        codes = {s['code'] for s in res.data['suggestions']}
        self.assertIn('ESP', codes)
        self.assertNotIn('ALL', codes)
