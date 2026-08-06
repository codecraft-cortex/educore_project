from django.test import TestCase

from core.tests.helpers import auth_client, make_school, make_user
from students.catalog_service import seed_catalog, sync_offers
from students.models import CatalogLevel, CatalogVariant, Classe, Student


class ClassCatalogApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_catalog()
        cls.school = make_school(name='LT Test', subdomain='lt-test')
        cls.school.education_system = 'fr'
        cls.school.current_year = '2025-2026'
        cls.school.save(update_fields=['education_system', 'current_year'])
        cls.admin = make_user('lt-admin', school=cls.school, role='admin')

    def setUp(self):
        self.client = auth_client(self.admin, school=self.school, role='admin')

    def test_catalog_lists_fr_levels(self):
        res = self.client.get('/api/students/catalog/')
        self.assertEqual(res.status_code, 200)
        codes = {lvl['code'] for lvl in res.data['levels']}
        self.assertIn('6eme', codes)
        self.assertIn('4eme_cap', codes)
        self.assertIn('2nde_tech', codes)
        self.assertNotIn('form1', codes)

    def test_sync_offers_creates_classes(self):
        level = CatalogLevel.objects.get(code='6eme')
        items = [
            {'catalog_level_id': level.id, 'group_code': 'M1'},
            {'catalog_level_id': level.id, 'group_code': 'M2'},
        ]
        res = self.client.put('/api/students/class-offers/', {'offers': items}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data['offers']), 2)
        names = set(Classe.objects.for_school(self.school).values_list('nom', flat=True))
        self.assertEqual(names, {'6ème M1', '6ème M2'})

    def test_4eme_requires_language_variant(self):
        level = CatalogLevel.objects.get(code='4eme')
        res = self.client.put(
            '/api/students/class-offers/',
            {'offers': [{'catalog_level_id': level.id}]},
            format='json',
        )
        self.assertEqual(res.status_code, 400)

        variant = CatalogVariant.objects.get(level=level, code='ESP')
        res = self.client.put(
            '/api/students/class-offers/',
            {'offers': [{'catalog_level_id': level.id, 'catalog_variant_id': variant.id}]},
            format='json',
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['offers'][0]['display_name'], '4ème ESP')

    def test_student_system_immutable_and_class_filter(self):
        level = CatalogLevel.objects.get(code='2nde')
        variant = CatalogVariant.objects.get(level=level, code='C')
        sync_offers(self.school, [{'catalog_level_id': level.id, 'catalog_variant_id': variant.id}])
        classe = Classe.objects.for_school(self.school).get(nom='2nde C')

        res = self.client.post('/api/students/', {
            'matricule': 'MAT-001',
            'nom': 'Doe',
            'prenom': 'Jane',
            'sexe': 'F',
            'education_system': 'fr',
            'track': 'general',
            'is_redoublant': True,
            'classe': classe.id,
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        self.assertTrue(res.data['is_redoublant'])
        sid = res.data['id']

        res = self.client.patch(f'/api/students/{sid}/', {
            'education_system': 'en',
        }, format='json')
        self.assertEqual(res.status_code, 400)

        student = Student.objects.get(pk=sid)
        self.assertEqual(student.education_system, 'fr')

    def test_admin_can_create_class_directly(self):
        res = self.client.post('/api/students/niveaux/', {'nom': 'Terminale', 'ordre': 10}, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        niveau_id = res.data['id']

        res = self.client.post('/api/students/classes/', {
            'nom': 'Terminale C Spéciale',
            'niveau': niveau_id,
            'effectif_max': 45,
            'annee_scolaire': '2025-2026',
            'is_active': True,
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data['nom'], 'Terminale C Spéciale')
        self.assertTrue(
            Classe.objects.for_school(self.school).filter(nom='Terminale C Spéciale').exists()
        )

        list_res = self.client.get('/api/students/classes/', {'active': 'true'})
        self.assertEqual(list_res.status_code, 200)
        names = {c['nom'] for c in list_res.data}
        self.assertIn('Terminale C Spéciale', names)


class Form4ModeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_catalog()
        cls.school = make_school(name='GBHS Test', subdomain='gbhs-test')
        cls.school.education_system = 'en'
        cls.school.form4_mode = 'groups'
        cls.school.save(update_fields=['education_system', 'form4_mode'])
        cls.admin = make_user('gbhs-admin', school=cls.school, role='admin')

    def setUp(self):
        self.client = auth_client(self.admin, school=self.school, role='admin')

    def test_form4_groups_mode(self):
        level = CatalogLevel.objects.get(code='form4')
        res = self.client.put(
            '/api/students/class-offers/',
            {'offers': [{'catalog_level_id': level.id, 'group_code': 'A'}]},
            format='json',
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['offers'][0]['display_name'], 'F4 A')

    def test_form4_stream_mode(self):
        self.school.form4_mode = 'stream'
        self.school.save(update_fields=['form4_mode'])
        level = CatalogLevel.objects.get(code='form4')
        variant = CatalogVariant.objects.get(level=level, code='ARTS')
        res = self.client.put(
            '/api/students/class-offers/',
            {'offers': [{'catalog_level_id': level.id, 'catalog_variant_id': variant.id}]},
            format='json',
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['offers'][0]['display_name'], 'F4 Arts')
