"""
Tests pension / tranches / soldes partiels.
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient

from accounts.models import UserSchool
from finances.models import FeeType, FeeTypeNiveauAmount
from finances.services.pension import (
    payable_fee_types_qs,
    remaining_for_fee,
    resolve_fee_amount,
    student_fee_balances,
    sync_fee_class_amounts,
    sync_fee_niveau_amounts,
    sync_fee_serie_amounts,
    sync_pension_installments,
)
from finances.services.transaction_service import TransactionService
from finances.tests.keys import ensure_test_rsa_keys
from schools.models import School, Subscription
from students.models import CatalogLevel, CatalogVariant, Classe, Niveau, Serie, Student

User = get_user_model()
TEST_KEYS_DIR = '/tmp/educore_keys_pension'


@override_settings(
    EDUCORE_PRIVATE_KEY_PATH=f'{TEST_KEYS_DIR}/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH=f'{TEST_KEYS_DIR}/public_key.pem',
)
class PensionInstallmentsTests(TestCase):

    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS_DIR)
        self.school = School.objects.create(
            name='Collège Test Pension',
            subdomain='ctp',
            city='Douala',
            country='Cameroun',
        )
        Subscription.objects.create(
            school=self.school, plan='classic', duration_months=1,
            end_date=timezone.now() + timedelta(days=30),
        )
        self.admin = User.objects.create_user(
            username='admin_pension', password='test1234', role='readonly',
        )
        UserSchool.objects.create(user=self.admin, school=self.school, role='admin')
        self.niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        self.classe = Classe.objects.create(school=self.school, nom='6ème A', niveau=self.niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='P-001',
            nom='TEST', prenom='Eleve', classe=self.classe, sexe='M',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)
        # Simuler le middleware tenant
        self.client.defaults['HTTP_X_SCHOOL_ID'] = str(self.school.id)

    def _attach_school(self, request):
        request.school = self.school
        return request

    def test_new_school_pension_has_no_default_amount(self):
        """Nouvelle école : la pension semée n'a AUCUN montant par défaut."""
        from finances.services import ensure_default_fee_types

        ensure_default_fee_types(self.school)
        pension = FeeType.objects.get(school=self.school, name='Pension')
        self.assertEqual(pension.amount, Decimal('0'))
        # Sans grille : rien n'est exigible
        self.assertEqual(resolve_fee_amount(pension, student=self.student), Decimal('0'))
        # La grille est définie par l'école : 6ème a son propre montant
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '250000'},
        ])
        self.assertEqual(resolve_fee_amount(pension, student=self.student), Decimal('250000'))

    def test_sync_tranches_sum_must_match(self):
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        with self.assertRaises(Exception):
            sync_pension_installments(pension, [
                {'name': 'T1', 'amount': '100000', 'sort_order': 1},
                {'name': 'T2', 'amount': '100000', 'sort_order': 2},
            ])

    def test_three_tranches_and_partial_payment(self):
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        # La pension n'a plus de montant par défaut : chaque niveau est fixé
        # explicitement par l'école.
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '300000'},
        ])
        sync_pension_installments(pension, [
            {'name': '1ère tranche', 'amount': '100000', 'sort_order': 1},
            {'name': '2ème tranche', 'amount': '100000', 'sort_order': 2},
            {'name': '3ème tranche', 'amount': '100000', 'sort_order': 3},
        ])
        pension.refresh_from_db()
        self.assertEqual(pension.installments.filter(is_active=True).count(), 3)
        self.assertFalse(pension.is_payable())

        t1 = pension.installments.get(name='1ère tranche')
        self.assertTrue(t1.is_payable())

        payable = list(payable_fee_types_qs(self.school))
        payable_ids = {f.id for f in payable}
        self.assertIn(t1.id, payable_ids)
        self.assertNotIn(pension.id, payable_ids)

        TransactionService.create(
            school=self.school,
            student=self.student,
            fee_type=t1,
            amount=Decimal('30000'),
            payment_method='cash',
            recorded_by=self.admin,
        )
        rem = remaining_for_fee(self.school, self.student, t1)
        self.assertEqual(rem, Decimal('70000.00'))

        TransactionService.create(
            school=self.school,
            student=self.student,
            fee_type=t1,
            amount=Decimal('70000'),
            payment_method='cash',
            recorded_by=self.admin,
        )
        self.assertEqual(remaining_for_fee(self.school, self.student, t1), Decimal('0.00'))

        balances = student_fee_balances(self.school, self.student)
        t1_bal = next(b for b in balances if b['fee_type_id'] == t1.id)
        self.assertEqual(t1_bal['remaining'], '0.00')
        self.assertTrue(t1_bal['is_settled'])

    def test_api_create_pension_with_installments(self):
        # Force school on request via patching view is hard; use model path + serializer
        from finances.serializers import FeeTypeSerializer
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post('/api/finances/fees/')
        request.school = self.school
        request.user = self.admin

        ser = FeeTypeSerializer(
            data={
                'name': 'Pension annuelle',
                'amount': '300000',
                'category': 'pension',
                'installments': [
                    {'name': 'T1', 'amount': '100000', 'sort_order': 1},
                    {'name': 'T2', 'amount': '100000', 'sort_order': 2},
                    {'name': 'T3', 'amount': '100000', 'sort_order': 3},
                ],
            },
            context={'request': request},
        )
        self.assertTrue(ser.is_valid(), ser.errors)
        obj = ser.save(school=self.school)
        self.assertEqual(obj.installments.count(), 3)
        self.assertEqual(obj.display_name, 'Pension annuelle')
        t1 = obj.installments.get(sort_order=1)
        self.assertEqual(t1.display_name, 'Pension annuelle — T1')

    def test_cannot_pay_parent_pension(self):
        from finances.serializers import CreateTransactionSerializer
        from rest_framework.test import APIRequestFactory

        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': '150000', 'sort_order': 1},
            {'name': 'T2', 'amount': '150000', 'sort_order': 2},
        ])

        factory = APIRequestFactory()
        request = factory.post('/api/finances/transactions/')
        request.school = self.school
        request.user = self.admin

        ser = CreateTransactionSerializer(
            data={
                'student_id': self.student.id,
                'fee_type_id': pension.id,
                'amount': '50000',
                'payment_method': 'cash',
            },
            context={'request': request},
        )
        self.assertFalse(ser.is_valid())
        self.assertIn('fee_type_id', ser.errors)

    def test_niveau_amount_override_scales_installments(self):
        niveau5 = Niveau.objects.create(school=self.school, nom='5ème', ordre=2)
        classe5 = Classe.objects.create(school=self.school, nom='5ème A', niveau=niveau5)
        student5 = Student.objects.create(
            school=self.school, matricule='P-005',
            nom='CINQ', prenom='Eleve', classe=classe5, sexe='F',
        )
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '300000'},
            {'niveau_id': niveau5.id, 'amount': '240000'},
        ])
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': '100000', 'sort_order': 1},
            {'name': 'T2', 'amount': '100000', 'sort_order': 2},
            {'name': 'T3', 'amount': '100000', 'sort_order': 3},
        ])
        t1 = pension.installments.get(sort_order=1)
        # Montant défini par niveau : 6ème 300000 → 100000 ; 5ème 240000 → 80000
        self.assertEqual(resolve_fee_amount(t1, student=self.student), Decimal('100000'))
        self.assertEqual(resolve_fee_amount(t1, student=student5), Decimal('80000.00'))
        self.assertEqual(
            remaining_for_fee(self.school, student5, t1),
            Decimal('80000.00'),
        )

    def test_serializer_saves_niveau_amounts(self):
        from finances.serializers import FeeTypeSerializer
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post('/api/finances/fees/')
        request.school = self.school
        request.user = self.admin

        ser = FeeTypeSerializer(
            data={
                'name': 'Pension annuelle',
                'amount': '300000',
                'category': 'pension',
                'niveau_amounts': [
                    {'niveau_id': self.niveau.id, 'amount': '280000'},
                ],
            },
            context={'request': request},
        )
        self.assertTrue(ser.is_valid(), ser.errors)
        obj = ser.save(school=self.school)
        self.assertEqual(obj.niveau_amounts.count(), 1)
        row = obj.niveau_amounts.get()
        self.assertEqual(row.niveau_id, self.niveau.id)
        self.assertEqual(row.amount, Decimal('280000'))
        self.assertEqual(
            resolve_fee_amount(obj, student=self.student),
            Decimal('280000'),
        )

    def test_installment_own_niveau_override_wins(self):
        """La tranche peut porter SON montant par niveau (override direct)."""
        niveau5 = Niveau.objects.create(school=self.school, nom='5ème T', ordre=2)
        classe5 = Classe.objects.create(school=self.school, nom='5ème T A', niveau=niveau5)
        student5 = Student.objects.create(
            school=self.school, matricule='P-006',
            nom='OVR', prenom='Tranche', classe=classe5, sexe='F',
        )
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension OVR',
            amount=Decimal('0'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': '60000', 'sort_order': 1},
            {'name': 'T2', 'amount': '60000', 'sort_order': 2},
        ])
        t1 = pension.installments.get(sort_order=1)
        # Grille racine : 6ème=120000, 5ème=100000 → prorata T1 = 50000
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '120000'},
            {'niveau_id': niveau5.id, 'amount': '100000'},
        ])
        # Override direct de la tranche T1 pour la 5ème : 45000
        sync_fee_niveau_amounts(t1, [{'niveau_id': niveau5.id, 'amount': '45000'}])
        # 6ème : pas d'override tranche → prorata 60000
        self.assertEqual(resolve_fee_amount(t1, student=self.student), Decimal('60000'))
        # 5ème : override tranche → 45000
        self.assertEqual(resolve_fee_amount(t1, student=student5), Decimal('45000'))
        # T2 (sans override) suit le prorata : 50000 en 5ème
        t2 = pension.installments.get(sort_order=2)
        self.assertEqual(resolve_fee_amount(t2, student=student5), Decimal('50000'))

    def test_serializer_saves_installment_grid(self):
        """installments_data avec grille nested par tranche (API payload)."""
        from finances.serializers import FeeTypeSerializer
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post('/api/finances/fees/')
        request.school = self.school
        request.user = self.admin

        ser = FeeTypeSerializer(
            data={
                'name': 'Pension Nested',
                'amount': '0',
                'category': 'pension',
                'installments': [
                    {
                        'name': 'Tranche 1', 'amount': '50000', 'sort_order': 1,
                        'niveau_amounts': [
                            {'niveau_id': self.niveau.id, 'amount': '40000'},
                        ],
                    },
                ],
            },
            context={'request': request},
        )
        self.assertTrue(ser.is_valid(), ser.errors)
        obj = ser.save(school=self.school)
        t1 = obj.installments.get(name='Tranche 1')
        self.assertEqual(t1.niveau_amounts.count(), 1)
        self.assertEqual(
            t1.niveau_amounts.get().amount, Decimal('40000'),
        )
        self.assertEqual(
            resolve_fee_amount(t1, student=self.student), Decimal('40000'),
        )
        # Re-save avec grille supprimée (amount null) → ligne retirée
        ser2 = FeeTypeSerializer(
            obj,
            data={
                'installments': [
                    {
                        'id': t1.id, 'name': 'Tranche 1', 'amount': '50000',
                        'sort_order': 1,
                        'niveau_amounts': [
                            {'niveau_id': self.niveau.id, 'amount': None},
                        ],
                    },
                ],
            },
            partial=True,
            context={'request': request},
        )
        self.assertTrue(ser2.is_valid(), ser2.errors)
        ser2.save()
        self.assertEqual(t1.niveau_amounts.count(), 0)

    def test_stream_class_amount_override(self):
        """Arts/Science streams use per-class amounts; ABC uses niveau."""
        level, _ = CatalogLevel.objects.get_or_create(
            code='form5_test',
            defaults={
                'system': 'en', 'cycle': 'first', 'track': 'general',
                'label': 'Form 5', 'ordre': 150, 'group_mode': 'none',
                'variant_mode': 'required',
            },
        )
        arts, _ = CatalogVariant.objects.get_or_create(
            level=level, code='ARTS',
            defaults={'label': 'Arts', 'bloc': 'stream', 'ordre': 1},
        )
        science, _ = CatalogVariant.objects.get_or_create(
            level=level, code='SCIENCE',
            defaults={'label': 'Science', 'bloc': 'stream', 'ordre': 2},
        )
        niveau_f5 = Niveau.objects.create(
            school=self.school, nom='Form 5', ordre=10, catalog_level=level,
        )
        classe_arts = Classe.objects.create(
            school=self.school, nom='F5 Arts', niveau=niveau_f5,
            catalog_level=level, catalog_variant=arts,
        )
        classe_sci = Classe.objects.create(
            school=self.school, nom='F5 Science', niveau=niveau_f5,
            catalog_level=level, catalog_variant=science,
        )
        student_arts = Student.objects.create(
            school=self.school, matricule='P-ART',
            nom='ARTS', prenom='Eleve', classe=classe_arts, sexe='F',
        )
        student_sci = Student.objects.create(
            school=self.school, matricule='P-SCI',
            nom='SCI', prenom='Eleve', classe=classe_sci, sexe='M',
        )
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': niveau_f5.id, 'amount': '250000'},
        ])
        sync_fee_class_amounts(pension, [
            {'classe_id': classe_arts.id, 'amount': '220000'},
        ])
        # Arts : override classe ; Science : montant niveau
        self.assertEqual(
            resolve_fee_amount(pension, student=student_arts),
            Decimal('220000'),
        )
        self.assertEqual(
            resolve_fee_amount(pension, student=student_sci),
            Decimal('250000'),
        )
        # Classe ABC : montant niveau ignoré pour class_amounts
        with self.assertRaises(Exception):
            sync_fee_class_amounts(pension, [
                {'classe_id': self.classe.id, 'amount': '100000'},
            ])

    def test_installment_due_and_inscription_debtor(self):
        from finances.services.pension import (
            matches_payment_filter,
            student_payment_snapshot,
            sync_pension_installments,
        )

        FeeType.objects.create(
            school=self.school,
            name='Inscription',
            amount=Decimal('15000'),
            category=FeeType.CATEGORY_INSCRIPTION,
        )
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('300000'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '300000'},
        ])
        sync_pension_installments(pension, [
            {
                'name': 'T1', 'amount': '100000', 'sort_order': 1,
                'due_month': 9, 'due_year': 2020,
            },
            {
                'name': 'T2', 'amount': '200000', 'sort_order': 2,
                'due_month': 12, 'due_year': 2099,
            },
        ])
        t1 = pension.installments.get(sort_order=1)
        self.assertEqual(t1.due_month, 9)
        self.assertEqual(t1.due_year, 2020)

        snap = student_payment_snapshot(self.school, self.student)
        self.assertTrue(snap['is_debtor'])
        self.assertEqual(snap['status'], 'unpaid')
        self.assertTrue(matches_payment_filter(snap, 'debtor'))
        self.assertTrue(matches_payment_filter(snap, 'inscription_unpaid'))
        self.assertFalse(matches_payment_filter(snap, 'clear'))

        # T2 future : pas encore exigible → reste dû courant = inscription + T1
        self.assertGreater(snap['currently_due_remaining'], Decimal('100000'))

    def test_serie_amounts_no_default(self):
        """Français : 4ème ALL ≠ 4ème ESP — montant défini par série, aucun défaut."""
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('250000'),
            category=FeeType.CATEGORY_PENSION,
        )
        serie_all = Serie.objects.create(school=self.school, nom='ALL', niveau=self.niveau)
        serie_esp = Serie.objects.create(school=self.school, nom='ESP', niveau=self.niveau)
        classe_all = Classe.objects.create(
            school=self.school, nom='4ème ALL', niveau=self.niveau, serie=serie_all,
        )
        classe_esp = Classe.objects.create(
            school=self.school, nom='4ème ESP', niveau=self.niveau, serie=serie_esp,
        )
        eleve_all = Student.objects.create(
            school=self.school, matricule='P-ALL',
            nom='ALL', prenom='Eleve', classe=classe_all, sexe='M',
        )
        eleve_esp = Student.objects.create(
            school=self.school, matricule='P-ESP',
            nom='ESP', prenom='Eleve', classe=classe_esp, sexe='F',
        )
        sync_fee_serie_amounts(pension, [
            {'serie_id': serie_all.id, 'amount': '200000'},
            {'serie_id': serie_esp.id, 'amount': '220000'},
        ])
        self.assertEqual(resolve_fee_amount(pension, student=eleve_all), Decimal('200000'))
        self.assertEqual(resolve_fee_amount(pension, student=eleve_esp), Decimal('220000'))

        # Série retirée → plus aucun montant exigible (pas de défaut)
        sync_fee_serie_amounts(pension, [
            {'serie_id': serie_all.id, 'amount': None},
            {'serie_id': serie_esp.id, 'amount': '220000'},
        ])
        self.assertEqual(resolve_fee_amount(pension, student=eleve_all), Decimal('0'))
        self.assertEqual(resolve_fee_amount(pension, student=eleve_esp), Decimal('220000'))

        # Les tranches sont proportionnelles au montant résolu de la série
        sync_fee_serie_amounts(pension, [
            {'serie_id': serie_all.id, 'amount': '200000'},
            {'serie_id': serie_esp.id, 'amount': '220000'},
        ])
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': '125000', 'sort_order': 1},
            {'name': 'T2', 'amount': '125000', 'sort_order': 2},
        ])
        t1 = pension.installments.get(sort_order=1)
        self.assertEqual(resolve_fee_amount(t1, student=eleve_all), Decimal('100000.00'))
        self.assertEqual(resolve_fee_amount(t1, student=eleve_esp), Decimal('110000.00'))

    def test_installments_proportional_without_reference_amount(self):
        """Pension sans montant de référence (0) : tranches = répartition
        proportionnelle appliquée au prorata du montant réel de chaque classe."""
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('0'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '200000'},
        ])
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': '100000', 'sort_order': 1},
            {'name': 'T2', 'amount': '100000', 'sort_order': 2},
        ])
        t1 = pension.installments.get(sort_order=1)
        # Somme tranches = 200000 = montant niveau → pas de scale
        self.assertEqual(resolve_fee_amount(t1, student=self.student), Decimal('100000'))
        # Un autre niveau à 300000 → T1 = 100000 * 300000/200000 = 150000
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '300000'},
        ])
        self.assertEqual(
            resolve_fee_amount(t1, student=self.student),
            Decimal('150000.00'),
        )
        # Tranches 40/60 → répartition au prorata (poids)
        t1, t2 = [pension.installments.get(sort_order=i) for i in (1, 2)]
        sync_pension_installments(pension, [
            {'id': t1.id, 'name': 'T1', 'amount': '40000', 'sort_order': 1},
            {'id': t2.id, 'name': 'T2', 'amount': '60000', 'sort_order': 2},
        ])
        t1 = pension.installments.get(sort_order=1)
        self.assertEqual(resolve_fee_amount(t1, student=self.student), Decimal('120000.00'))

    def test_installments_without_reference_equal_split(self):
        """Tranches créées SANS aucun montant de référence (montants saisis
        directement par classe) : poids égaux (1) → répartition égale du
        montant réel de chaque classe entre les tranches."""
        pension = FeeType.objects.create(
            school=self.school,
            name='Pension 6ème',
            amount=Decimal('0'),
            category=FeeType.CATEGORY_PENSION,
        )
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '200000'},
        ])
        sync_pension_installments(pension, [
            {'name': 'T1', 'amount': None, 'sort_order': 1},
            {'name': 'T2', 'amount': '', 'sort_order': 2},
        ])
        # Poids égaux assignés automatiquement
        self.assertEqual(pension.installments.get(sort_order=1).amount, Decimal('1'))
        self.assertEqual(pension.installments.get(sort_order=2).amount, Decimal('1'))
        t1 = pension.installments.get(sort_order=1)
        # 200000 / 2 tranches = 100000 par tranche
        self.assertEqual(resolve_fee_amount(t1, student=self.student), Decimal('100000.00'))
        # Scale-invariant : un niveau à 300000 → 150000 par tranche
        sync_fee_niveau_amounts(pension, [
            {'niveau_id': self.niveau.id, 'amount': '300000'},
        ])
        self.assertEqual(
            resolve_fee_amount(t1, student=self.student),
            Decimal('150000.00'),
        )
        # Une tranche avec référence, l'autre sans → la référence fait foi
        # pour le prorata (poids 40000 vs 0 → part égale ne s'applique plus,
        # la tranche sans poids vaut 0 du prorata historique MAIS un override
        # direct par classe reste prioritaire).
        t1, t2 = [pension.installments.get(sort_order=i) for i in (1, 2)]
        sync_pension_installments(pension, [
            {'id': t1.id, 'name': 'T1', 'amount': '40000', 'sort_order': 1},
            {'id': t2.id, 'name': 'T2', 'amount': None, 'sort_order': 2},
        ])
        self.assertEqual(pension.installments.get(sort_order=1).amount, Decimal('40000'))
        # Pas de remise à 1 automatique : au moins une référence existe
        self.assertEqual(pension.installments.get(sort_order=2).amount, Decimal('0'))


class LevelAmountValidationTests(TestCase):
    """
    Simplification de la grille : les niveaux qui possèdent des séries
    (4ème ALL/ESP, 2nde A/C/D, technique F1–F8, streams Science/Arts…)
    se tarifent PAR SÉRIE uniquement — un montant « par niveau » est refusé.
    Les niveaux sans série (6ème, 5ème, Form 1–3 A/B/C) restent tarifés par niveau.
    """

    def setUp(self):
        ensure_test_rsa_keys(TEST_KEYS_DIR)
        self.school = School.objects.create(
            name='Collège Grille Simple',
            subdomain='cgs',
            city='Douala',
            country='Cameroun',
        )
        Subscription.objects.create(
            school=self.school, plan='classic', duration_months=1,
            end_date=timezone.now() + timedelta(days=30),
        )
        self.niveau_6eme = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        self.niveau_4eme = Niveau.objects.create(school=self.school, nom='4ème', ordre=3)
        self.pension = FeeType.objects.create(
            school=self.school,
            name='Pension',
            amount=Decimal('0'),
            category=FeeType.CATEGORY_PENSION,
        )

    def test_niveau_avec_series_refuse(self):
        """Un montant par niveau refusé dès que le niveau possède des séries."""
        Serie.objects.create(school=self.school, nom='A', niveau=self.niveau_4eme)
        with self.assertRaises(ValidationError):
            sync_fee_niveau_amounts(self.pension, [
                {'niveau_id': self.niveau_4eme.id, 'amount': '250000'},
            ])
        # Rien écrit
        self.assertFalse(
            FeeTypeNiveauAmount.objects.filter(
                fee_type=self.pension, niveau=self.niveau_4eme,
            ).exists()
        )

    def test_niveau_sans_serie_accepte(self):
        """Niveau sans série (6ème) : montant par niveau toujours valable."""
        sync_fee_niveau_amounts(self.pension, [
            {'niveau_id': self.niveau_6eme.id, 'amount': '180000'},
        ])
        self.assertTrue(
            FeeTypeNiveauAmount.objects.filter(
                fee_type=self.pension, niveau=self.niveau_6eme,
            ).exists()
        )
        # Journal d'audit : la modification est tracée
        from finances.models import FeeAuditLog
        log = FeeAuditLog.objects.filter(
            fee_type=self.pension, action='niveau_amount_set',
        ).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.new_value, '180000')

    def test_niveau_avec_series_devient_tarifable_par_serie(self):
        """Après refus du montant par niveau, la série seule pilote le tarif."""
        serie_a = Serie.objects.create(school=self.school, nom='A', niveau=self.niveau_4eme)
        serie_d = Serie.objects.create(school=self.school, nom='D', niveau=self.niveau_4eme)
        classe_a = Classe.objects.create(
            school=self.school, nom='1ère A', niveau=self.niveau_4eme, serie=serie_a,
        )
        classe_d = Classe.objects.create(
            school=self.school, nom='1ère D', niveau=self.niveau_4eme, serie=serie_d,
        )
        eleve_a = Student.objects.create(
            school=self.school, matricule='GS-A',
            nom='A', prenom='Eleve', classe=classe_a, sexe='M',
        )
        eleve_d = Student.objects.create(
            school=self.school, matricule='GS-D',
            nom='D', prenom='Eleve', classe=classe_d, sexe='F',
        )
        sync_fee_serie_amounts(self.pension, [
            {'serie_id': serie_a.id, 'amount': '320000'},
            {'serie_id': serie_d.id, 'amount': '350000'},
        ])
        self.assertEqual(resolve_fee_amount(self.pension, student=eleve_a), Decimal('320000'))
        self.assertEqual(resolve_fee_amount(self.pension, student=eleve_d), Decimal('350000'))

