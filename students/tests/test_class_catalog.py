from decimal import Decimal

from django.test import TestCase

from core.tests.helpers import auth_client, make_school, make_user
from students.catalog_service import seed_catalog, sync_offers
from students.subject_catalog_service import seed_subject_catalog
from students.models import (
    CatalogLevel, CatalogVariant, Classe, Matiere, Niveau, Student,
)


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

    def test_duplicate_classe_rejected_with_clean_error(self):
        niveau = Niveau.objects.create(school=self.school, nom='6ème (dup)', ordre=1)
        res = self.client.post('/api/students/classes/', {
            'nom': '6ème A', 'niveau': niveau.id, 'effectif_max': 30,
            'annee_scolaire': '2025-2026', 'is_active': True,
        }, format='json')
        self.assertEqual(res.status_code, 201)

        # Même nom → 400 propre
        res2 = self.client.post('/api/students/classes/', {
            'nom': '6ème A', 'niveau': niveau.id, 'effectif_max': 30,
            'annee_scolaire': '2025-2026', 'is_active': True,
        }, format='json')
        self.assertEqual(res2.status_code, 400)
        self.assertIn('existe déjà', res2.data['error'])

    def test_duplicate_niveau_rejected(self):
        res = self.client.post('/api/students/niveaux/', {'nom': 'Terminale', 'ordre': 10}, format='json')
        self.assertEqual(res.status_code, 201)
        res2 = self.client.post('/api/students/niveaux/', {'nom': 'Terminale', 'ordre': 11}, format='json')
        self.assertEqual(res2.status_code, 400)
        self.assertIn('existe déjà', res2.data['error'])

    def test_custom_subject_on_school_class(self):
        """Classe créée par l'école (hors catalogue) : matières libres possibles."""
        niveau = Niveau.objects.create(school=self.school, nom='Créche', ordre=99)
        classe = Classe.objects.create(
            school=self.school, nom='Créche 1', niveau=niveau,
            annee_scolaire='2025-2026', is_active=True,
        )
        self.assertIsNone(classe.catalog_level_id)

        res = self.client.post(f'/api/students/classes/{classe.id}/subjects/', {
            'custom_subjects': [{'nom': 'Coloriage', 'coefficient': 1}],
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        created = Matiere.objects.for_school(self.school).filter(
            classe=classe, nom='Coloriage',
        )
        self.assertTrue(created.exists())
        self.assertIsNone(created.first().catalog_subject_id)

        # Doublon → warning, pas de création
        res2 = self.client.post(f'/api/students/classes/{classe.id}/subjects/', {
            'custom_subjects': [{'nom': 'Coloriage'}],
        }, format='json')
        self.assertEqual(res2.status_code, 400)
        self.assertTrue(res2.data['warnings'])

    def test_catalog_subjects_on_free_class(self):
        """Classe hors catalogue : les matières des offres école sont attribuables."""
        seed_subject_catalog()
        from students.models import SchoolSubjectOffer, CatalogSubject
        # L'école coche 2 matières du catalogue dans ses offres
        subjects = list(CatalogSubject.objects.filter(is_active=True)[:2])
        self.assertEqual(len(subjects), 2)
        for subject in subjects:
            SchoolSubjectOffer.objects.create(school=self.school, catalog_subject=subject)

        niveau = Niveau.objects.create(school=self.school, nom='Créche (cat)', ordre=98)
        classe = Classe.objects.create(
            school=self.school, nom='Créche A (cat)', niveau=niveau,
            annee_scolaire='2025-2026', is_active=True,
        )
        self.assertIsNone(classe.catalog_level_id)

        # GET : suggestions = les offres de l'école
        res = self.client.get(f'/api/students/classes/{classe.id}/subjects/')
        self.assertEqual(res.status_code, 200, res.data)
        sugg_ids = {s['catalog_subject_id'] for s in res.data['suggestions']}
        self.assertEqual(sugg_ids, {s.id for s in subjects})

        # POST : attribution en un clic
        res2 = self.client.post(
            f'/api/students/classes/{classe.id}/subjects/',
            {'apply_suggested': True},
            format='json',
        )
        self.assertEqual(res2.status_code, 201, res2.data)
        matieres = Matiere.objects.for_school(self.school).filter(classe=classe)
        self.assertEqual(
            {m.catalog_subject_id for m in matieres},
            {s.id for s in subjects},
        )
        self.assertTrue(all(m.coefficient == Decimal('1.00') for m in matieres))

        # Une matière NON cochée dans les offres reste refusée
        other = CatalogSubject.objects.filter(is_active=True).exclude(
            pk__in=[s.id for s in subjects],
        ).first()
        if other:
            res3 = self.client.post(
                f'/api/students/classes/{classe.id}/subjects/',
                {'subject_ids': [other.id]},
                format='json',
            )
            self.assertEqual(res3.status_code, 400)

    def test_school_data_isolated(self):
        """Une classe / matière d'une école n'apparaît pas chez les autres."""
        Niveau.objects.create(school=self.school, nom='6ème (test)', ordre=1)
        classe = Classe.objects.create(
            school=self.school, nom='6ème Douala Spéciale', niveau=Niveau.objects.get(
                school=self.school, nom='6ème (test)',
            ),
            annee_scolaire='2025-2026', is_active=True,
        )
        Matiere.objects.create(school=self.school, classe=classe, nom='Gestion libre')
        other = make_school(name='Autre Ecole', subdomain='autre')
        other_admin = make_user('autre-admin', school=other, role='admin')
        other_client = auth_client(other_admin, school=other, role='admin')

        res = other_client.get('/api/students/classes/', {'active': 'true'})
        names = [c['nom'] for c in res.data]
        self.assertNotIn('6ème Douala Spéciale', names)
        # La classe d'une autre école est carrément introuvable (404)
        res2 = other_client.get(
            f'/api/students/classes/{classe.id}/',
        )
        self.assertEqual(res2.status_code, 404)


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


class ClassGroupNamingTests(TestCase):
    """Style de nommage des classes parallèles choisi par l'école."""

    @classmethod
    def setUpTestData(cls):
        seed_catalog()
        cls.school = make_school(name='Naming Test', subdomain='naming-test')
        cls.school.education_system = 'fr'
        cls.school.current_year = '2025-2026'
        cls.school.save(update_fields=['education_system', 'current_year'])
        cls.admin = make_user('naming-admin', school=cls.school, role='admin')

    def setUp(self):
        self.client = auth_client(self.admin, school=self.school, role='admin')
        self.level = CatalogLevel.objects.get(code='6eme')

    def _set_naming(self, naming):
        res = self.client.patch(
            '/api/schools/profile/',
            {'class_group_naming': naming},
            format='json',
        )
        self.assertEqual(res.status_code, 200, res.data)
        self.school.refresh_from_db()
        self.assertEqual(self.school.class_group_naming, naming)

    def _catalog_groups(self, code='6eme'):
        res = self.client.get('/api/students/catalog/')
        self.assertEqual(res.status_code, 200)
        level = next(lvl for lvl in res.data['levels'] if lvl['code'] == code)
        return level['groups']

    def _sync(self, groups):
        return self.client.put(
            '/api/students/class-offers/',
            {'offers': [
                {'catalog_level_id': self.level.id, 'group_code': g} for g in groups
            ]},
            format='json',
        )

    def test_default_naming_is_mixed(self):
        self.assertEqual(self.school.class_group_naming, 'mixed')
        self.assertEqual(self._catalog_groups(), ['M1', 'M2', 'M3', 'M4', 'M5'])

        res = self._sync(['M1', 'M2'])
        self.assertEqual(res.status_code, 200, res.data)
        names = set(Classe.objects.for_school(self.school).values_list('nom', flat=True))
        self.assertEqual(names, {'6ème M1', '6ème M2'})

    def test_letters_naming_accepts_any_letter(self):
        self._set_naming('letters')
        self.assertEqual(
            self._catalog_groups(), ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'],
        )

        res = self._sync(['A', 'B', 'J'])
        self.assertEqual(res.status_code, 200, res.data)
        names = set(Classe.objects.for_school(self.school).values_list('nom', flat=True))
        self.assertEqual(names, {'6ème A', '6ème B', '6ème J'})

    def test_numbers_naming_has_no_limit(self):
        self._set_naming('numbers')
        self.assertEqual(self._catalog_groups(), [str(i) for i in range(1, 10)])

        res = self._sync(['1', '12', '42'])
        self.assertEqual(res.status_code, 200, res.data)
        names = set(Classe.objects.for_school(self.school).values_list('nom', flat=True))
        self.assertEqual(names, {'6ème 1', '6ème 12', '6ème 42'})

    def test_existing_group_still_accepted_after_naming_change(self):
        res = self._sync(['M1'])
        self.assertEqual(res.status_code, 200, res.data)

        self._set_naming('numbers')
        # L'ancien groupe M1 doit rester enregistrable, sinon le simple
        # enregistrement de la structure désactiverait la classe existante.
        res = self._sync(['M1', '2'])
        self.assertEqual(res.status_code, 200, res.data)
        names = set(Classe.objects.for_school(self.school).values_list('nom', flat=True))
        self.assertEqual(names, {'6ème M1', '6ème 2'})

    def test_mixed_naming_accepts_multi_digit(self):
        res = self._sync(['M7', 'M12'])
        self.assertEqual(res.status_code, 200, res.data)
        names = set(Classe.objects.for_school(self.school).values_list('nom', flat=True))
        self.assertEqual(names, {'6ème M7', '6ème M12'})

    def test_letters_naming_rejects_numbers_and_mixed(self):
        self._set_naming('letters')
        for code in ('1', 'M1', 'AB'):
            res = self._sync([code])
            self.assertEqual(res.status_code, 400, code)
            self.assertIn('invalide', res.data['error'])
        self.assertFalse(Classe.objects.for_school(self.school).exists())

    def test_numbers_naming_rejects_letters_and_zero(self):
        self._set_naming('numbers')
        for code in ('M1', 'A', '0'):
            res = self._sync([code])
            self.assertEqual(res.status_code, 400, code)
            self.assertIn('invalide', res.data['error'])
        self.assertFalse(Classe.objects.for_school(self.school).exists())

    def test_mixed_naming_requires_m_prefix(self):
        for code in ('1', 'X1', 'M0'):
            res = self._sync([code])
            self.assertEqual(res.status_code, 400, code)
            self.assertIn('invalide', res.data['error'])
