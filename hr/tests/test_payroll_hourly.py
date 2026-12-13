"""
EduCore – Tests paie horaire (EDT → confirmation → fiche)
"""
from datetime import date, time, timedelta
from decimal import Decimal

from django.test import TestCase, override_settings
from django.utils import timezone

from core.tests.helpers import auth_client, make_school, make_user
from exams.models import EmploiDuTemps
from hr.models import Contrat, FichePaie, HeureEnseignee, LignePaieHoraire, Personnel
from hr.payroll import (
    build_fiche_paie_horaire,
    duree_heures,
    generate_heures_from_edt,
    generate_paie_for_school,
)
from schools.models import School
from students.models import Classe, Matiere
from students.tests.test_academic import make_structure


@override_settings(ALLOWED_HOSTS=['*'])
class PayrollHourlyTests(TestCase):
    def setUp(self):
        self.school = make_school('Collège Hourly', 'college-h')
        self.school.mode_paie = School.MODE_PAIE_HORAIRE
        self.school.save(update_fields=['mode_paie'])
        self.admin = make_user('h_admin', school=self.school, role='admin')
        self.teacher = make_user('h_teacher', school=self.school, role='teacher')
        self.other_teacher = make_user('h_other', school=self.school, role='teacher')

        niveau, serie, self.classe_f1, user, m1, m2, m3, periode = make_structure(self.school)
        self.classe_f3 = Classe.objects.create(
            school=self.school, nom='F3', niveau=niveau, serie=serie,
        )
        self.classe_f4 = Classe.objects.create(
            school=self.school, nom='F4', niveau=niveau, serie=serie,
        )

        # m1 = Mathématiques sur Tle C (classe_f1)
        self.math_f1 = m1
        self.math_f1.taux_horaire = Decimal('2000')
        self.math_f1.save(update_fields=['taux_horaire'])
        self.math_f1.set_enseignants([self.teacher])

        self.math_f3 = Matiere.objects.create(
            school=self.school, nom='Mathématiques', code='MATH',
            coefficient=4, classe=self.classe_f3, taux_horaire=Decimal('2500'),
        )
        self.math_f3.set_enseignants([self.teacher])
        self.math_f4 = Matiere.objects.create(
            school=self.school, nom='Mathématiques', code='MATH',
            coefficient=5, classe=self.classe_f4, taux_horaire=Decimal('3000'),
        )
        self.math_f4.set_enseignants([self.teacher])

        self.personnel = Personnel.objects.filter(school=self.school, user=self.teacher).first()
        if not self.personnel:
            self.personnel = Personnel.objects.create(
                school=self.school, matricule='ENS-1',
                nom='Mbarga', prenom='Paul', type_personnel='enseignant',
                user=self.teacher, statut='actif',
            )
        else:
            self.personnel.statut = 'actif'
            self.personnel.type_personnel = 'enseignant'
            self.personnel.save(update_fields=['statut', 'type_personnel'])

        self.contrat = Contrat.objects.create(
            school=self.school, personnel=self.personnel,
            type_contrat='vacation', statut='actif',
            date_debut=date(2026, 1, 1),
            salaire_base=Decimal('0'),
        )

        # Lundi 2h dans chaque classe
        for matiere, classe in [
            (self.math_f1, self.classe_f1),
            (self.math_f3, self.classe_f3),
            (self.math_f4, self.classe_f4),
        ]:
            EmploiDuTemps.objects.create(
                school=self.school,
                classe=classe,
                matiere=matiere,
                enseignant=self.teacher,
                jour=0,  # lundi
                heure_debut=time(8, 0),
                heure_fin=time(10, 0),
                annee_scolaire=self.school.current_year,
                is_active=True,
            )

    def test_duree_heures(self):
        self.assertEqual(duree_heures(time(8, 0), time(10, 0)), Decimal('2'))
        self.assertEqual(duree_heures(time(8, 0), time(9, 30)), Decimal('1.5'))

    def test_coefficient_validation_via_api(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        response = client.patch(
            f'/api/students/matieres/{self.math_f1.id}/',
            {'coefficient': 11},
            format='json',
        )
        self.assertEqual(response.status_code, 400)

        response = client.patch(
            f'/api/students/matieres/{self.math_f1.id}/',
            {'coefficient': 7, 'taux_horaire': '2200'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.math_f1.refresh_from_db()
        self.assertEqual(float(self.math_f1.coefficient), 7.0)
        self.assertEqual(self.math_f1.taux_horaire, Decimal('2200'))

    def test_generate_and_confirm_multi_class_same_day(self):
        # Août 2026 a des lundis
        result = generate_heures_from_edt(self.school, 8, 2026)
        self.assertGreater(result['created'], 0)

        # Prendre le premier lundi du mois pour les 3 classes
        first_monday = min(
            HeureEnseignee.objects.for_school(self.school).values_list('date', flat=True)
        )
        day_slots = list(
            HeureEnseignee.objects.for_school(self.school).filter(date=first_monday)
        )
        self.assertEqual(len(day_slots), 3)
        self.assertEqual(sum(float(h.duree_heures) for h in day_slots), 6.0)

        client = auth_client(self.teacher, school=self.school, role='teacher')
        ids = [h.id for h in day_slots]
        response = client.post('/api/hr/heures/confirmer/', {'ids': ids}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['confirmed'], 3)

        # Autre enseignant ne peut pas confirmer
        other_client = auth_client(self.other_teacher, school=self.school, role='teacher')
        response = other_client.post('/api/hr/heures/confirmer/', {'ids': ids}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['confirmed'], 0)

    def test_payroll_sums_distinct_rates(self):
        d = date(2026, 8, 3)  # un lundi
        while d.weekday() != 0:
            d += timedelta(days=1)
        for matiere in (self.math_f1, self.math_f3, self.math_f4):
            HeureEnseignee.objects.create(
                school=self.school,
                enseignant=self.teacher,
                matiere=matiere,
                date=d,
                heure_debut=time(8, 0),
                heure_fin=time(10, 0),
                duree_heures=Decimal('2'),
                statut=HeureEnseignee.STATUT_CONFIRMEE,
                source=HeureEnseignee.SOURCE_MANUEL,
            )

        # 2×2000 + 2×2500 + 2×3000 = 15000
        fiche = build_fiche_paie_horaire(self.school, self.personnel, d.month, d.year)
        self.assertEqual(fiche.salaire_base, Decimal('15000'))
        self.assertEqual(fiche.lignes_horaires.count(), 3)
        total_lignes = sum(l.montant for l in fiche.lignes_horaires.all())
        self.assertEqual(total_lignes, Decimal('15000'))

    def test_fixed_salary_contract_uses_base_not_hours(self):
        """Salaire_base > 0 → fiche fixe, même si des heures confirmées existent."""
        self.school.mode_paie = School.MODE_PAIE_FIXE
        self.school.save(update_fields=['mode_paie'])
        self.contrat.salaire_base = Decimal('120000')
        self.contrat.save(update_fields=['salaire_base'])

        HeureEnseignee.objects.create(
            school=self.school,
            enseignant=self.teacher,
            matiere=self.math_f1,
            date=date(2026, 8, 3),
            heure_debut=time(8, 0),
            heure_fin=time(10, 0),
            duree_heures=Decimal('2'),
            statut=HeureEnseignee.STATUT_CONFIRMEE,
            source=HeureEnseignee.SOURCE_MANUEL,
        )
        result = generate_paie_for_school(self.school, 8, 2026)
        self.assertEqual(result['mode_paie'], 'mixte')
        self.assertEqual(result['generated_fixe'], 1)
        self.assertEqual(result['generated_horaire'], 0)
        fiche = FichePaie.objects.get(pk=result['fiche_ids'][0])
        self.assertEqual(fiche.salaire_base, Decimal('120000'))
        self.assertEqual(fiche.lignes_horaires.count(), 0)

    def test_mixed_fixed_and_hourly_same_run(self):
        """Même école : vigile (fixe) + enseignant vacation (horaire)."""
        self.school.mode_paie = School.MODE_PAIE_FIXE
        self.school.save(update_fields=['mode_paie'])
        # Enseignant sans base → horaire
        self.contrat.salaire_base = Decimal('0')
        self.contrat.save(update_fields=['salaire_base'])

        vigile = Personnel.objects.create(
            school=self.school, matricule='VIG-1',
            nom='Nguema', prenom='Jean', type_personnel='surveillance',
            statut='actif',
        )
        Contrat.objects.create(
            school=self.school, personnel=vigile,
            type_contrat='cdi', statut='actif',
            date_debut=date(2026, 1, 1),
            salaire_base=Decimal('80000'),
        )

        HeureEnseignee.objects.create(
            school=self.school,
            enseignant=self.teacher,
            matiere=self.math_f1,
            date=date(2026, 8, 3),
            heure_debut=time(8, 0),
            heure_fin=time(10, 0),
            duree_heures=Decimal('2'),
            statut=HeureEnseignee.STATUT_CONFIRMEE,
            source=HeureEnseignee.SOURCE_MANUEL,
        )
        result = generate_paie_for_school(self.school, 8, 2026)
        self.assertEqual(result['mode_paie'], 'mixte')
        self.assertEqual(result['periode']['debut'], '2026-08-01')
        self.assertEqual(result['periode']['fin'], '2026-08-31')
        self.assertGreaterEqual(result['generated_fixe'], 1)
        self.assertGreaterEqual(result['generated_horaire'], 1)

        fiche_horaire = FichePaie.objects.get(pk=result['fiche_ids_horaire'][0])
        self.assertEqual(fiche_horaire.personnel_id, self.personnel.id)
        self.assertEqual(fiche_horaire.salaire_base, Decimal('4000'))  # 2h × 2000
        self.assertEqual(fiche_horaire.lignes_horaires.count(), 1)

        fiche_fixe = FichePaie.objects.get(personnel=vigile, mois=8, annee=2026)
        self.assertEqual(fiche_fixe.salaire_base, Decimal('80000'))
        self.assertEqual(fiche_fixe.lignes_horaires.count(), 0)

    def test_admin_generate_heures_api(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        today = timezone.localdate()
        mois = today.month
        annee = today.year
        response = client.post(
            '/api/hr/heures/generer-edt/',
            {'mois': mois, 'annee': annee},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertGreater(response.data['created'], 0)

        response = client.post(
            '/api/hr/paie/generer/',
            {'mois': mois, 'annee': annee},
            format='json',
        )
        # Sans confirmation, salaire_base = 0 mais fiche créée
        self.assertEqual(response.status_code, 201)

    def test_past_month_edt_generation_blocked(self):
        """Mois passé : génération EDT refusée (archivé), message explicite."""
        client = auth_client(self.admin, school=self.school, role='admin')
        past = timezone.localdate()
        past = (past.year - 1, past.month)
        response = client.post(
            '/api/hr/heures/generer-edt/',
            {'mois': past[1], 'annee': past[0]},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('archivé', response.data['error'])
