"""
Tests du passage d'année scolaire (promotion en masse).
"""
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from finances.models import FeeType, FeeTypeClassAmount
from schools.models import School, Subscription
from students.catalog_data import LEVELS
from students.catalog_service import seed_catalog, sync_offers
from students.models import (
    Bulletin, CatalogLevel, CatalogVariant, Classe, Niveau, PeriodeEvaluation,
    SchoolClassOffer, Student,
)
from students.promotion import (
    _copy_class_amounts,
    apply_promotion,
    build_promotion_plan,
    inherit_variant,
    next_academic_year,
    next_catalog_level,
)


def _make_school(name='Lycée Promo', subdomain='promo'):
    school = School.objects.create(
        name=name, subdomain=subdomain, city='Douala', country='Cameroun',
    )
    Subscription.objects.create(
        school=school, plan='classic', duration_months=1,
        end_date=timezone.now() + timedelta(days=30),
    )
    return school


class NextLevelLadderTests(TestCase):
    """Échelle de niveaux suivants par (system, track)."""

    def setUp(self):
        seed_catalog()

    def _level(self, code):
        return CatalogLevel.objects.get(code=code)

    def test_ladder_general_fr(self):
        self.assertEqual(next_catalog_level(self._level('6eme')).code, '5eme')
        self.assertEqual(next_catalog_level(self._level('4eme')).code, '3eme')
        self.assertEqual(next_catalog_level(self._level('2nde')).code, '1ere')
        self.assertEqual(next_catalog_level(self._level('1ere')).code, 'tle')

    def test_terminal_levels(self):
        for code in ('tle', 'tle_tech', 'tle_stt', 'upper_sixth', '3eme_cap'):
            self.assertIsNone(next_catalog_level(self._level(code)), code)

    def test_technical_branches_dont_mix(self):
        """La filière technique sépare _tech / _stt malgré l'ordre proche."""
        self.assertEqual(next_catalog_level(self._level('2nde_tech')).code, '1ere_tech')
        self.assertEqual(next_catalog_level(self._level('1ere_tech')).code, 'tle_tech')
        self.assertEqual(next_catalog_level(self._level('2nde_stt')).code, '1ere_stt')
        self.assertEqual(next_catalog_level(self._level('1ere_stt')).code, 'tle_stt')

    def test_english_stream(self):
        self.assertEqual(next_catalog_level(self._level('form4')).code, 'form5')
        self.assertEqual(next_catalog_level(self._level('form5')).code, 'lower_sixth')

    def test_next_academic_year(self):
        self.assertEqual(next_academic_year('2025-2026'), '2026-2027')
        self.assertEqual(next_academic_year('2029-2030'), '2030-2031')


class StreamVariantInheritanceTests(TestCase):
    """Streams Arts/Science anglophones : correspondances explicites."""

    def setUp(self):
        seed_catalog()

    def test_form4_to_form5(self):
        arts = CatalogVariant.objects.get(level__code='form4', code='ARTS')
        target = CatalogVariant.objects.get(level__code='form5', code='ARTS')
        self.assertEqual(
            inherit_variant(arts, arts.level, target.level), target,
        )

    def test_form5_to_lower_sixth(self):
        arts = CatalogVariant.objects.get(level__code='form5', code='ARTS')
        lsa = CatalogVariant.objects.get(level__code='lower_sixth', code='LSA')
        self.assertEqual(
            inherit_variant(arts, arts.level, lsa.level), lsa,
        )
        science = CatalogVariant.objects.get(level__code='form5', code='SCIENCE')
        lss = CatalogVariant.objects.get(level__code='lower_sixth', code='LSS')
        self.assertEqual(
            inherit_variant(science, science.level, lss.level), lss,
        )

    def test_lower_to_upper_sixth(self):
        lss = CatalogVariant.objects.get(level__code='lower_sixth', code='LSS')
        uss = CatalogVariant.objects.get(level__code='upper_sixth', code='USS')
        self.assertEqual(
            inherit_variant(lss, lss.level, uss.level), uss,
        )

    def test_same_code_language(self):
        """4ème ALL → 3ème ALL : le code passe tel quel."""
        all4 = CatalogVariant.objects.get(level__code='4eme', code='ALL')
        all3 = CatalogVariant.objects.get(level__code='3eme', code='ALL')
        self.assertEqual(
            inherit_variant(all4, all4.level, all3.level), all3,
        )


class PromotionApplyTests(TestCase):
    """
    Promotion réelle : classes ressées par offres, élèves réaffectés,
    terminaux diplômés, montants par classe recopiés.
    """

    def setUp(self):
        seed_catalog()
        self.school = _make_school()
        # Niveux élevés N : 6ème M1 + 5ème M1 (francophone)
        sync_offers(
            self.school,
            [
                {
                    'catalog_level_id': CatalogLevel.objects.get(code='6eme').id,
                    'group_code': 'M1',
                },
                {
                    'catalog_level_id': CatalogLevel.objects.get(code='5eme').id,
                    'group_code': 'M1',
                },
                {
                    'catalog_level_id': CatalogLevel.objects.get(code='tle').id,
                    'catalog_variant_id': CatalogVariant.objects.get(
                        level__code='tle', code='A',
                    ).id,
                },
            ],
        )
        classe_6 = Classe.objects.get(school=self.school, nom='6ème M1')
        classe_5 = Classe.objects.get(school=self.school, nom='5ème M1')
        classe_tle = Classe.objects.get(school=self.school, nom='Tle A')
        self.e1 = Student.objects.create(
            school=self.school, matricule='PR-01', nom='KI', prenom='Ana',
            classe=classe_6, sexe='F',
        )
        self.e2 = Student.objects.create(
            school=self.school, matricule='PR-02', nom='BEL', prenom='Bob',
            classe=classe_6, sexe='M',
        )
        self.g1 = Student.objects.create(
            school=self.school, matricule='PR-03', nom='NGUE', prenom='Carl',
            classe=classe_tle, sexe='M',
        )
        self.classe_5 = classe_5
        self.classe_6 = classe_6

    def test_preview_plan(self):
        plan = build_promotion_plan(self.school, from_year=None)
        # resolve_current_year = défaut → la promotion fonctionne avec défaut.
        rows = {r['source_nom']: r for r in plan.rows}
        self.assertIn('6ème M1', rows)
        self.assertEqual(rows['6ème M1']['target_classe_id'], self.classe_5.pk)
        self.assertEqual(len(rows['6ème M1']['promote_ids']), 2)
        self.assertIn('Tle A', rows)
        self.assertTrue(rows['Tle A']['graduating'])
        self.assertTrue(plan.ready)

    def test_apply_promotes_and_graduates(self):
        result = apply_promotion(self.school)
        self.e1.refresh_from_db()
        self.g1.refresh_from_db()
        self.assertEqual(self.e1.classe_id, self.classe_5.pk)
        self.assertEqual(self.e1.status, 'active')
        self.assertEqual(self.g1.status, 'graduated')
        self.assertFalse(self.g1.is_active)
        self.assertEqual(result['promoted'], 2)
        self.assertEqual(result['graduated'], 1)
        # Classe 6ème M1 reste avec uniquement le redoublant
        remaining = Student.objects.filter(classe=self.classe_6, is_active=True)
        self.assertEqual(remaining.count(), 0)

    def test_apply_excludes_repeaters(self):
        apply_promotion(self.school, exclude_student_ids=[self.e2.id])
        self.e1.refresh_from_db()
        self.e2.refresh_from_db()
        self.assertEqual(self.e1.classe_id, self.classe_5.pk)
        # Redoublant : reste dans sa classe de 6ème
        self.assertEqual(self.e2.classe_id, self.classe_6.pk)
        self.assertEqual(self.e2.status, 'active')

    def test_missing_target_blocks(self):
        # L'école n'a pas encore créé les classes de l'année suivante :
        # on masque la classe 5ème pour simuler une rentrée non préparée.
        SchoolClassOffer.objects.for_school(self.school).filter(
            catalog_level__code='5eme',
        ).update(is_active=False)
        Classe.objects.filter(nom='5ème M1').update(nom='5ème M1-Ancienne')
        with self.assertRaises(ValueError):
            apply_promotion(self.school)

    def test_class_amounts_copied(self):
        """Fallback legacy : montants par classe recopiés source → cible."""
        classe_4_niveau = Niveau.objects.create(school=self.school, nom='F4', ordre=9)
        pension = FeeType.objects.create(
            school=self.school, name='Pension stream', amount=Decimal('0'),
            category=FeeType.CATEGORY_PENSION,
        )
        src = Classe.objects.create(
            school=self.school, nom='F4 Science', niveau=classe_4_niveau,
        )
        FeeTypeClassAmount.objects.create(
            school=self.school, fee_type=pension, classe=src, amount=Decimal('300000'),
        )
        dest = Classe.objects.create(
            school=self.school, nom='F5 Science 2027',
            niveau=classe_4_niveau,
        )
        copied = _copy_class_amounts(self.school, src.pk, dest.pk)
        self.assertEqual(copied, 1)
        self.assertTrue(FeeTypeClassAmount.objects.filter(
            fee_type=pension, classe=dest, amount=Decimal('300000'),
        ).exists())

    def test_stream_migration(self):
        """F4 Science anglophone → F5 Science."""
        self.school.form4_mode = 'stream'
        self.school.save(update_fields=['form4_mode'])
        sync_offers(
            self.school,
            [
                {'catalog_level_id': CatalogLevel.objects.get(code='form4').id,
                 'catalog_variant_id': CatalogVariant.objects.get(
                     level__code='form4', code='SCIENCE').id},
                {'catalog_level_id': CatalogLevel.objects.get(code='form5').id,
                 'catalog_variant_id': CatalogVariant.objects.get(
                     level__code='form5', code='SCIENCE').id},
            ],
        )
        f4 = Classe.objects.get(school=self.school, nom='F4 Science')
        f5 = Classe.objects.get(school=self.school, nom='F5 Science')
        student = Student.objects.create(
            school=self.school, matricule='PR-04', nom='MOA', prenom='Dora',
            classe=f4, sexe='F',
        )
        result = apply_promotion(self.school)
        student.refresh_from_db()
        self.assertEqual(student.classe_id, f5.pk)
        self.assertEqual(result['promoted'] >= 1, True)


class AutoPromotionThresholdTests(TestCase):
    """
    Promotion automatique : moyenne annuelle ≥ 10/20 → promu,
    < 10/20 → redoublant automatique (reste dans sa classe),
    sans bulletin annuel → promu (pas de blocage).
    """

    def setUp(self):
        seed_catalog()
        self.school = _make_school(name='Lycée Seuil', subdomain='seuil')
        sync_offers(
            self.school,
            [
                {'catalog_level_id': CatalogLevel.objects.get(code='6eme').id,
                 'group_code': 'M1'},
                {'catalog_level_id': CatalogLevel.objects.get(code='5eme').id,
                 'group_code': 'M1'},
            ],
        )
        self.classe_6 = Classe.objects.get(school=self.school, nom='6ème M1')
        self.classe_5 = Classe.objects.get(school=self.school, nom='5ème M1')
        self.periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Année 2025-2026',
            type_periode='annuel', numero=1, annee_scolaire='2025-2026',
        )
        self.bas = Student.objects.create(
            school=self.school, matricule='SE-01', nom='BAS', prenom='Léa',
            classe=self.classe_6, sexe='F',
        )
        self.haut = Student.objects.create(
            school=self.school, matricule='SE-02', nom='HAUT', prenom='Marc',
            classe=self.classe_6, sexe='M',
        )
        self.sans_bulletin = Student.objects.create(
            school=self.school, matricule='SE-03', nom='SANS', prenom='Sam',
            classe=self.classe_6, sexe='M',
        )
        Bulletin.objects.create(
            school=self.school, student=self.bas, periode=self.periode,
            classe=self.classe_6, moyenne_generale=Decimal('8.50'),
        )
        Bulletin.objects.create(
            school=self.school, student=self.haut, periode=self.periode,
            classe=self.classe_6, moyenne_generale=Decimal('12.00'),
        )

    def test_plan_splits_by_average(self):
        plan = build_promotion_plan(self.school, from_year='2025-2026')
        row = next(r for r in plan.rows if r['source_classe_id'] == self.classe_6.pk)
        self.assertEqual(row['promote_ids'], [self.haut.id, self.sans_bulletin.id])
        self.assertEqual(row['hold_ids'], [self.bas.id])
        self.assertEqual(plan.promote_count, 2)
        self.assertEqual(plan.hold_count, 1)

    def test_apply_keeps_low_average_students(self):
        result = apply_promotion(self.school, from_year='2025-2026')
        self.bas.refresh_from_db()
        self.haut.refresh_from_db()
        self.sans_bulletin.refresh_from_db()
        # Moyenne ≥ 10 (ou pas de bulletin) → promus en 5ème
        self.assertEqual(self.haut.classe_id, self.classe_5.pk)
        self.assertEqual(self.sans_bulletin.classe_id, self.classe_5.pk)
        # Moyenne < 10 → redoublant automatique, reste en 6ème
        self.assertEqual(self.bas.classe_id, self.classe_6.pk)
        self.assertEqual(self.bas.status, 'active')
        self.assertEqual(result['promoted'], 2)
        self.assertEqual(result['auto_repeaters'], 1)

    def test_threshold_uses_school_setting(self):
        """seuil_admission de l'école = 15 → 12.00 devient redoublant."""
        self.school.seuil_admission = Decimal('15')
        self.school.save(update_fields=['seuil_admission'])
        plan = build_promotion_plan(self.school, from_year='2025-2026')
        row = next(r for r in plan.rows if r['source_classe_id'] == self.classe_6.pk)
        self.assertEqual(row['hold_ids'], [self.bas.id, self.haut.id])
        self.assertEqual(row['promote_ids'], [self.sans_bulletin.id])

    def test_preview_exposes_hold_count(self):
        plan = build_promotion_plan(self.school, from_year='2025-2026')
        self.assertEqual(plan.hold_count, 1)


class OrientationPivotDispatchTests(TestCase):
    """Paliers d'orientation (ex. F3 A → F4 Arts / F4 Science) et répartition par élève."""

    def setUp(self):
        seed_catalog()
        self.school = _make_school(name='GBHS Orientation Test', subdomain='gbhs-orient')
        self.school.education_system = 'en'
        self.school.form4_mode = 'stream'
        self.school.current_year = '2025-2026'
        self.school.save(update_fields=['education_system', 'form4_mode', 'current_year'])

        l_f3 = CatalogLevel.objects.get(code='form3')
        l_f4 = CatalogLevel.objects.get(code='form4')
        v_arts = CatalogVariant.objects.get(level=l_f4, code='ARTS')
        v_sci = CatalogVariant.objects.get(level=l_f4, code='SCIENCE')

        sync_offers(self.school, [
            {'catalog_level_id': l_f3.id, 'group_code': 'A'},
            {'catalog_level_id': l_f4.id, 'catalog_variant_id': v_arts.id, 'group_code': ''},
            {'catalog_level_id': l_f4.id, 'catalog_variant_id': v_sci.id, 'group_code': ''},
        ], annee_scolaire='2025-2026')
        self.f3_a = Classe.objects.for_school(self.school).get(nom='F3 A')
        self.f4_arts = Classe.objects.for_school(self.school).get(nom='F4 Arts')
        self.f4_sci = Classe.objects.for_school(self.school).get(nom='F4 Science')

        self.s_arts = Student.objects.create(
            school=self.school, matricule='GB-01', nom='Ndi', prenom='Grace',
            classe=self.f3_a, sexe='F',
        )
        self.s_sci = Student.objects.create(
            school=self.school, matricule='GB-02', nom='Tabe', prenom='Eric',
            classe=self.f3_a, sexe='M',
        )
        self.s_hold = Student.objects.create(
            school=self.school, matricule='GB-03', nom='Fru', prenom='Paul',
            classe=self.f3_a, sexe='M',
        )
        periode = PeriodeEvaluation.objects.create(
            school=self.school, nom='Annual', type_periode='annuel',
            numero=1, annee_scolaire='2025-2026',
        )
        Bulletin.objects.create(
            school=self.school, student=self.s_arts, periode=periode,
            classe=self.f3_a, moyenne_generale=Decimal('13.50'),
        )
        Bulletin.objects.create(
            school=self.school, student=self.s_sci, periode=periode,
            classe=self.f3_a, moyenne_generale=Decimal('15.00'),
        )
        Bulletin.objects.create(
            school=self.school, student=self.s_hold, periode=periode,
            classe=self.f3_a, moyenne_generale=Decimal('8.00'),
        )

    def test_f3_to_f4_stream_is_pivot_not_missing(self):
        plan = build_promotion_plan(self.school, from_year='2025-2026')
        self.assertEqual(plan.missing_targets, [])
        self.assertTrue(plan.ready)
        row = next(r for r in plan.rows if r['source_classe_id'] == self.f3_a.pk)
        self.assertTrue(row['is_orientation_pivot'])
        cand_names = [c['nom'] for c in row['candidate_classes']]
        self.assertEqual(cand_names, ['F4 Arts', 'F4 Science'])
        self.assertEqual(len(row['students_detail']), 3)

    def test_apply_promotion_dispatches_per_student(self):
        res = apply_promotion(
            self.school,
            from_year='2025-2026',
            student_mappings={
                str(self.s_arts.id): self.f4_arts.id,
                str(self.s_sci.id): self.f4_sci.id,
            },
        )
        self.s_arts.refresh_from_db()
        self.s_sci.refresh_from_db()
        self.s_hold.refresh_from_db()
        self.assertEqual(self.s_arts.classe_id, self.f4_arts.pk)
        self.assertEqual(self.s_arts.annee_scolaire, '2026-2027')
        self.assertEqual(self.s_sci.classe_id, self.f4_sci.pk)
        self.assertEqual(self.s_sci.annee_scolaire, '2026-2027')
        # Redoublant (< 10) reste en F3 A pour la nouvelle année
        self.assertEqual(self.s_hold.classe_id, self.f3_a.pk)
        self.assertEqual(self.s_hold.annee_scolaire, '2026-2027')
        self.assertEqual(res['promoted'], 2)
        self.assertEqual(res['pending_orientation'], 0)
        self.assertEqual(res['auto_repeaters'], 1)

    def test_unassigned_pivot_students_go_to_pending_orientation(self):
        """
        Un élève déjà orienté (s_arts → F4 Arts) est inscrit dans sa classe,
        tandis qu'un élève indécis (s_sci non mappé) passe en 2026-2027 SANS classe
        avec pending_orientation renseigné — sans être forcé dans une classe par défaut.
        """
        res = apply_promotion(
            self.school,
            from_year='2025-2026',
            student_mappings={
                str(self.s_arts.id): self.f4_arts.id,
            },
        )
        self.s_arts.refresh_from_db()
        self.s_sci.refresh_from_db()
        self.s_hold.refresh_from_db()

        # Élève orienté → inscrit en F4 Arts
        self.assertEqual(self.s_arts.classe_id, self.f4_arts.pk)
        self.assertEqual(self.s_arts.annee_scolaire, '2026-2027')

        # Élève indécis → en attente d'orientation (classe=None, pas forcé en F4 Arts)
        self.assertIsNone(self.s_sci.classe_id)
        self.assertEqual(self.s_sci.annee_scolaire, '2026-2027')
        pending = (self.s_sci.champs_custom or {}).get('pending_orientation')
        self.assertIsNotNone(pending)
        self.assertEqual(pending['target_level_code'], 'form4')
        self.assertEqual(pending['from_classe_nom'], 'F3 A')

        # Redoublant → reste en F3 A
        self.assertEqual(self.s_hold.classe_id, self.f3_a.pk)
        self.assertEqual(res['promoted'], 1)
        self.assertEqual(res['pending_orientation'], 1)
        self.assertEqual(res['auto_repeaters'], 1)

        # Lors de la réinscription / paiement : affectation via serializer efface pending_orientation
        from types import SimpleNamespace
        from students.serializers import StudentDetailSerializer
        ser = StudentDetailSerializer(
            instance=self.s_sci,
            data={'classe': self.f4_sci.pk},
            partial=True,
            context={'request': SimpleNamespace(school=self.school)},
        )
        self.assertTrue(ser.is_valid(), ser.errors)
        ser.save()
        self.s_sci.refresh_from_db()
        self.assertEqual(self.s_sci.classe_id, self.f4_sci.pk)
        self.assertNotIn('pending_orientation', self.s_sci.champs_custom or {})
