"""
Génère le pack Excel de 10 écoles de test + option --apply pour importer en base.

Répartition :
  2 bilingues (FR général 6ème M1→Tle + EN Form1→Upper Sixth, sans tech)
  3 FR technique (6ème M1→Tle technique)
  2 EN purs (Form1→Upper Sixth)
  3 FR général (6ème M1→Tle, sans tech)

Mot de passe test : lu depuis DEMO_USER_PASSWORD (ou généré aléatoirement) — usernames : nom_prenom
"""
from __future__ import annotations

import os
import random
import secrets
import unicodedata
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook
from openpyxl.styles import Border, Side

from accounts.models import UserSchool
from attendance.models import Attendance, AttendanceSession
from exams.models import EmploiDuTemps, Epreuve, ExamSession, Salle
from hr.models import Contrat, HeureEnseignee, Personnel
from schools.models import School, Subscription
from stock.models import ArticleStock, MouvementStock
from students.catalog_data import build_display_name
from students.models import (
    CatalogLevel,
    CatalogSubject,
    CatalogVariant,
    Classe,
    Matiere,
    Niveau,
    Note,
    PeriodeEvaluation,
    Serie,
    Student,
)
from students.subject_catalog_data import BINDINGS

PASSWORD = os.environ.get('DEMO_USER_PASSWORD') or secrets.token_urlsafe(12)
YEAR = '2025-2026'
ROOT = Path(__file__).resolve().parents[3] / 'excel_templates'
STUDENTS_PER_CLASS = 20

CustomUser = get_user_model()
thin = Border(
    left=Side(style='thin'), right=Side(style='thin'),
    top=Side(style='thin'), bottom=Side(style='thin'),
)

FIRST_NAMES_M = [
    'Jean', 'Paul', 'Pierre', 'Marc', 'Luc', 'Eric', 'Alain', 'Bruno', 'Serge', 'Patrick',
    'Joseph', 'Daniel', 'Samuel', 'David', 'Kevin', 'Boris', 'Franck', 'Yves', 'Roger', 'Claude',
]
FIRST_NAMES_F = [
    'Marie', 'Sophie', 'Claire', 'Anne', 'Julie', 'Laura', 'Nadia', 'Amina', 'Fatou', 'Grace',
    'Esther', 'Ruth', 'Sarah', 'Linda', 'Carine', 'Patricia', 'Helene', 'Diane', 'Ornella', 'Melissa',
]
LAST_NAMES = [
    'Mbarga', 'Nguema', 'Fouda', 'Kamga', 'Tchoumi', 'Owona', 'Essomba', 'Atangana', 'Bella', 'Ndjock',
    'Mekongo', 'Abega', 'Biya', 'Manga', 'Etoa', 'Ngono', 'Onana', 'Mvondo', 'Ebongo', 'Simo',
    'Tchinda', 'Fotso', 'Kuete', 'Djoumessi', 'Nana', 'Fokou', 'Tambekou', 'Njike', 'Zambo', 'Ekotto',
]

SCHOOLS = [
    {
        'name': 'Collège Bilingue de Yaoundé', 'subdomain': 'college-bilingue-yde',
        'city': 'Yaoundé', 'education_system': 'bilingual', 'mode_paie': 'horaire', 'kind': 'bilingual',
    },
    {
        'name': 'Lycée Bilingue de Douala', 'subdomain': 'lycee-bilingue-dla',
        'city': 'Douala', 'education_system': 'bilingual', 'mode_paie': 'fixe', 'kind': 'bilingual',
    },
    {
        'name': 'Lycée Technique de Bafoussam', 'subdomain': 'lycee-tech-baf',
        'city': 'Bafoussam', 'education_system': 'fr', 'mode_paie': 'horaire', 'kind': 'fr_tech',
    },
    {
        'name': 'Lycée Technique de Garoua', 'subdomain': 'lycee-tech-gar',
        'city': 'Garoua', 'education_system': 'fr', 'mode_paie': 'fixe', 'kind': 'fr_tech',
    },
    {
        'name': "Collège Technique d'Ebolowa", 'subdomain': 'college-tech-ebo',
        'city': 'Ebolowa', 'education_system': 'fr', 'mode_paie': 'horaire', 'kind': 'fr_tech',
    },
    {
        'name': 'GBHS Bamenda', 'subdomain': 'gbhs-bamenda',
        'city': 'Bamenda', 'education_system': 'en', 'mode_paie': 'fixe', 'kind': 'en',
    },
    {
        'name': 'Government High School Limbe', 'subdomain': 'ghs-limbe',
        'city': 'Limbe', 'education_system': 'en', 'mode_paie': 'horaire', 'kind': 'en',
    },
    {
        'name': 'Lycée de Joss', 'subdomain': 'lycee-joss',
        'city': 'Douala', 'education_system': 'fr', 'mode_paie': 'fixe', 'kind': 'fr_gen',
    },
    {
        'name': 'Collège du Moungo', 'subdomain': 'college-moungo',
        'city': 'Nkongsamba', 'education_system': 'fr', 'mode_paie': 'horaire', 'kind': 'fr_gen',
    },
    {
        'name': 'Lycée de Nkolbisson', 'subdomain': 'lycee-nkolbisson',
        'city': 'Yaoundé', 'education_system': 'fr', 'mode_paie': 'fixe', 'kind': 'fr_gen',
    },
]

# Subjects labels for Excel (code, nom, coef) by track
CORE_FR_FIRST = [
    ('FR', 'Français', '3'), ('ANG', 'Anglais', '2'), ('MATH', 'Mathématiques', '3'),
    ('SVT', 'SVT', '2'), ('HIST', 'Histoire', '2'), ('GEO', 'Géographie', '2'),
    ('ECM', 'ECM', '1'), ('EPS', 'EPS', '1'), ('TIC', 'Informatique', '1'),
]
CORE_FR_A = [
    ('FR', 'Français', '3'), ('ANG', 'Anglais', '2'), ('LIT_FR', 'Littérature', '3'),
    ('HIST', 'Histoire', '2'), ('GEO', 'Géographie', '2'), ('MATH', 'Mathématiques', '2'),
    ('PHILO', 'Philosophie', '4'), ('EPS', 'EPS', '1'), ('ECM', 'ECM', '1'),
]
CORE_FR_C = [
    ('MATH', 'Mathématiques', '5'), ('PHY', 'Physique', '4'), ('CHIM', 'Chimie', '3'),
    ('SVT', 'SVT', '2'), ('FR', 'Français', '2'), ('ANG', 'Anglais', '2'),
    ('HG', 'Histoire-Géo', '1'), ('EPS', 'EPS', '1'), ('TIC', 'Informatique', '2'),
]
CORE_FR_D = [
    ('SVT', 'SVT', '5'), ('MATH', 'Mathématiques', '3'), ('PHY', 'Physique', '3'),
    ('CHIM', 'Chimie', '3'), ('FR', 'Français', '2'), ('ANG', 'Anglais', '2'),
    ('HG', 'Histoire-Géo', '1'), ('EPS', 'EPS', '1'), ('TIC', 'Informatique', '1'),
]
CORE_FR_TECH = [
    ('FR', 'Français', '2'), ('ANG', 'Anglais', '2'), ('MATH', 'Mathématiques', '3'),
    ('SPA', 'Sciences Physiques Appliquées', '2'), ('DT', 'Dessin Technique', '2'),
    ('TG', 'Technologie Générale', '2'), ('ATELIER', 'Atelier', '4'),
    ('HG', 'Histoire-Géo', '1'), ('EPS', 'EPS', '1'), ('TIC', 'Informatique', '1'),
]
CORE_EN = [
    ('ANG', 'English Language', '4'), ('MATH', 'Mathematics', '4'), ('FR', 'French', '3'),
    ('SVT', 'Biology', '3'), ('CHIM', 'Chemistry', '3'), ('PHY', 'Physics', '3'),
    ('HIST', 'History', '2'), ('GEO', 'Geography', '2'), ('EPS', 'Physical Education', '1'),
    ('ECM', 'Citizenship', '1'),
]


def slug_username(nom: str, prenom: str) -> str:
    raw = f'{nom}_{prenom}'.lower().replace(' ', '_').replace("'", '')
    norm = unicodedata.normalize('NFKD', raw)
    return ''.join(c for c in norm if not unicodedata.combining(c) and (c.isalnum() or c == '_'))


def clear_sheet_data(ws, start_row=5):
    if ws.max_row >= start_row:
        ws.delete_rows(start_row, ws.max_row - start_row + 1)


def write_rows(ws, rows, start_row=5):
    clear_sheet_data(ws, start_row)
    for r_i, row in enumerate(rows, start=start_row):
        for c_i, val in enumerate(row, start=1):
            cell = ws.cell(r_i, c_i, value=val)
            cell.border = thin


def class_specs_for_kind(kind: str) -> list[dict]:
    """Retourne [{niveau_code, niveau_nom, serie_code|None, serie_nom|None, group|None, class_nom}]"""
    specs = []

    def add(level_code, variant_code=None, group=None):
        lvl = CatalogLevel.objects.filter(code=level_code).first()
        if not lvl:
            return
        var = None
        if variant_code:
            var = CatalogVariant.objects.filter(level=lvl, code=variant_code).first()
        class_nom = build_display_name(
            lvl.label, level_code,
            variant_code or '',
            var.label if var else '',
            group or '',
        )
        specs.append({
            'niveau_code': level_code,
            'niveau_nom': lvl.label,
            'serie_code': variant_code,
            'serie_nom': var.label if var else None,
            'group': group,
            'class_nom': class_nom,
            'system': lvl.system,
        })

    if kind in ('bilingual', 'fr_gen'):
        for g in ['M1', 'M2', 'M3', 'M4', 'M5']:
            add('6eme', group=g)
            add('5eme', group=g)
        add('4eme', 'ESP')
        add('3eme', 'ESP')
        for s in ['A', 'C', 'D']:
            add('2nde', s)
            add('1ere', s)
            add('tle', s)

    if kind in ('bilingual', 'en'):
        for g in ['A', 'B', 'C']:
            add('form1', group=g)
            add('form2', group=g)
            add('form3', group=g)
        add('form4', 'ARTS')
        add('form4', 'SCIENCE')
        add('form5', 'ARTS')
        add('form5', 'SCIENCE')
        add('lower_sixth', 'LSA')
        add('lower_sixth', 'LSS')
        add('upper_sixth', 'USA')
        add('upper_sixth', 'USS')

    if kind == 'fr_tech':
        for g in ['M1', 'M2', 'M3', 'M4', 'M5']:
            add('6eme', group=g)
            add('5eme', group=g)
        add('4eme_cap', 'MECA')
        add('3eme_cap', 'MECA')
        for s in ['F1', 'F2', 'F3']:
            add('2nde_tech', s)
            add('1ere_tech', s)
            add('tle_tech', s)

    return specs


def subjects_for_class(spec: dict) -> list[tuple[str, str, str]]:
    code = spec['niveau_code']
    serie = spec.get('serie_code')
    if code.startswith('form') or code in ('lower_sixth', 'upper_sixth'):
        return CORE_EN
    if 'tech' in code or 'cap' in code:
        return CORE_FR_TECH
    if code in ('6eme', '5eme', '4eme', '3eme'):
        subs = list(CORE_FR_FIRST)
        if serie == 'ESP':
            subs.append(('ESP', 'Espagnol', '2'))
        return subs
    if serie == 'A':
        return CORE_FR_A
    if serie == 'C':
        return CORE_FR_C
    if serie == 'D':
        return CORE_FR_D
    return CORE_FR_FIRST


def pick_name(i: int, sexe: str):
    last = LAST_NAMES[i % len(LAST_NAMES)]
    first = (FIRST_NAMES_M if sexe == 'M' else FIRST_NAMES_F)[i % 20]
    return last, first


class Command(BaseCommand):
    help = 'Génère (et optionnellement importe) le pack Excel 10 écoles de test'

    def add_arguments(self, parser):
        parser.add_argument(
            '--apply', action='store_true',
            help='Après génération, importer le pack et peupler notes/présences/heures',
        )
        parser.add_argument(
            '--seed-only', action='store_true',
            help='Ne régénère pas Excel : importe + peuplement ORM seulement',
        )
        parser.add_argument(
            '--runtime-only', action='store_true',
            help='Ne fait que le peuplement ORM (matières, notes, présences…)',
        )

    def handle(self, *args, **options):
        random.seed(63)
        call_command('seed_class_catalog')
        if options.get('runtime_only'):
            pack = self.build_pack()
            self.stdout.write('Peuplement ORM (runtime)…')
            self.seed_runtime(pack)
            self.stdout.write(self.style.SUCCESS('Runtime OK.'))
            return
        if not options.get('seed_only'):
            self.stdout.write('Génération des fichiers Excel…')
            pack = self.build_pack()
            self.write_excel(pack)
            self.stdout.write(self.style.SUCCESS(f'Pack écrit dans {ROOT}'))
        else:
            pack = self.build_pack()

        if options.get('apply') or options.get('seed_only'):
            self.stdout.write('Import Excel + peuplement…')
            self.import_excel()
            self.seed_runtime(pack)
            self.stdout.write(self.style.SUCCESS('Pack appliqué en base.'))

    def build_pack(self):
        """Construit toutes les lignes en mémoire (déterministe)."""
        pack = {
            'ecoles': [], 'users': [], 'affiliations': [],
            'niveaux': [], 'series': [], 'classes': [],
            'eleves': [], 'matieres': [], 'periodes': [],
            'presences': [], 'salles': [], 'sessions': [], 'epreuves': [],
            'edt': [], 'stock': [], 'mvt': [], 'personnel': [],
            'contrats': [], 'fees': [], 'meta': {},
        }

        used_usernames: set[str] = set()

        for si, school in enumerate(SCHOOLS):
            sub = school['subdomain']
            pack['ecoles'].append([
                school['name'], sub, 'True',
                f"BP {100 + si}, {school['city']}", school['city'], 'Cameroun',
                f'+2376{10000000 + si}', f'contact@{sub}.test',
                school['education_system'], YEAR, school['mode_paie'],
                'trimestriel', '10.00',
            ])

            # Staff users
            admin_nom, admin_prenom = LAST_NAMES[si], FIRST_NAMES_M[si]
            admin_u = self._unique_user(used_usernames, admin_nom, admin_prenom)
            acct_nom, acct_prenom = LAST_NAMES[(si + 3) % len(LAST_NAMES)], FIRST_NAMES_F[si]
            acct_u = self._unique_user(used_usernames, acct_nom, acct_prenom)
            surv_nom, surv_prenom = LAST_NAMES[(si + 5) % len(LAST_NAMES)], FIRST_NAMES_M[(si + 2) % 20]
            surv_u = self._unique_user(used_usernames, surv_nom, surv_prenom)

            for u, email, fn, ln, role, staff in [
                (admin_u, f'{admin_u}@{sub}.test', admin_prenom, admin_nom, 'admin', 'True'),
                (acct_u, f'{acct_u}@{sub}.test', acct_prenom, acct_nom, 'accountant', 'False'),
                (surv_u, f'{surv_u}@{sub}.test', surv_prenom, surv_nom, 'surveillant', 'False'),
            ]:
                pack['users'].append([u, email, fn, ln, f'+23769{si:02d}{hash(u) % 10000:04d}', role, staff, 'False', 'True', PASSWORD])
                pack['affiliations'].append([u, sub, role, 'True'])

            # Multi-rôles : admin aussi teacher ; surveillant aussi teacher
            pack['affiliations'].append([admin_u, sub, 'teacher', 'True'])
            pack['affiliations'].append([surv_u, sub, 'teacher', 'True'])

            specs = class_specs_for_kind(school['kind'])
            pack['meta'][sub] = {
                'admin': admin_u, 'accountant': acct_u, 'surveillant': surv_u,
                'specs': specs, 'mode_paie': school['mode_paie'], 'teachers': [],
            }

            # Niveaux / séries uniques
            niveaux_seen = {}
            series_seen = set()
            for spec in specs:
                nc = spec['niveau_code']
                if nc not in niveaux_seen:
                    ord_ = CatalogLevel.objects.filter(code=nc).values_list('ordre', flat=True).first() or 10
                    niveaux_seen[nc] = spec['niveau_nom']
                    pack['niveaux'].append([sub, spec['niveau_nom'], ord_, nc])
                if spec['serie_code']:
                    key = (spec['niveau_nom'], spec['serie_code'])
                    if key not in series_seen:
                        series_seen.add(key)
                        pack['series'].append([
                            sub, spec['serie_code'], spec['niveau_nom'],
                            spec['serie_nom'] or '', spec['serie_code'],
                        ])

            # Teachers pool (~12) + titulaires
            teacher_usernames = []
            for ti in range(12):
                sexe = 'M' if ti % 2 == 0 else 'F'
                nom, prenom = pick_name(si * 20 + ti + 7, sexe)
                tu = self._unique_user(used_usernames, nom, prenom)
                teacher_usernames.append(tu)
                pack['users'].append([
                    tu, f'{tu}@{sub}.test', prenom, nom,
                    f'+23767{si:02d}{ti:04d}', 'teacher', 'False', 'False', 'True', PASSWORD,
                ])
                pack['affiliations'].append([tu, sub, 'teacher', 'True'])
                # Some teachers also surveillant
                if ti % 4 == 0:
                    pack['affiliations'].append([tu, sub, 'surveillant', 'True'])
                pack['personnel'].append([
                    sub, f'P-{sub[-3:].upper()}-{ti+1:03d}', nom, prenom, sexe,
                    f'{1980 + ti % 15}-0{(ti % 9) + 1}-15', school['city'],
                    f'+23767{si:02d}{ti:04d}', f'{tu}@{sub}.test',
                    'enseignant', 'actif', 'Enseignant', 'Licence', 'Général',
                    '2020-09-01', tu,
                ])
                salaire = 280000 + ti * 5000
                pack['contrats'].append([
                    sub, f'P-{sub[-3:].upper()}-{ti+1:03d}', 'cdi', '2020-09-01', '',
                    str(salaire), '40000', '15000', 'Contrat enseignant test',
                ])

            pack['meta'][sub]['teachers'] = teacher_usernames

            # Classes + élèves + matières
            for ci, spec in enumerate(specs):
                titulaire = teacher_usernames[ci % len(teacher_usernames)]
                pack['classes'].append([
                    sub, spec['class_nom'], spec['niveau_nom'],
                    spec['serie_code'] or '', spec['group'] or '-',
                    YEAR, '60', 'True', titulaire,
                ])
                subjects = subjects_for_class(spec)
                for sj, (code, nom, coef) in enumerate(subjects):
                    primary = teacher_usernames[(ci + sj) % len(teacher_usernames)]
                    # Certaines matières : 2 profs
                    if sj % 3 == 0:
                        secondary = teacher_usernames[(ci + sj + 1) % len(teacher_usernames)]
                        enseignant = f'{primary};{secondary}'
                    else:
                        enseignant = primary
                    pack['matieres'].append([
                        sub, spec['class_nom'], nom, code, coef, enseignant, 'True',
                    ])

                for ei in range(STUDENTS_PER_CLASS):
                    sexe = 'M' if ei % 2 == 0 else 'F'
                    nom, prenom = pick_name(si * 1000 + ci * 50 + ei, sexe)
                    mat = f"{sub[:3].upper()}{YEAR[:4]}-{ci+1:02d}{ei+1:02d}"
                    pack['eleves'].append([
                        sub, nom, '', prenom, sexe,
                        f'{2008 + (ei % 5)}-{(ei % 12) + 1:02d}-{(ei % 27) + 1:02d}',
                        school['city'], spec['class_nom'], mat,
                        f'{nom} Parent', f'+237690{si:02d}{ei:04d}',
                        f'Quartier {ei + 1}', 'True', '',
                    ])
                    # Présences (2 jours) — ~30% absents
                    for day in (date(2026, 3, 2), date(2026, 3, 3)):
                        status = 'absent' if (ei + day.day) % 10 < 3 else 'present'
                        if (ei + day.day) % 17 == 0:
                            status = 'late'
                        pack['presences'].append([
                            sub, mat, spec['class_nom'], day.isoformat(),
                            status, surv_u, 'Maladie' if status == 'absent' else '',
                        ])

            # Périodes
            pack['periodes'].extend([
                [sub, 'Séquence 1', 'sequence', '1', YEAR, '2025-09-15', '2025-11-15', 'True'],
                [sub, 'Trimestre 1', 'trimestre', '1', YEAR, '2025-09-15', '2025-12-20', 'True'],
                [sub, 'Séquence 3', 'sequence', '3', YEAR, '2026-01-05', '2026-02-28', 'True'],
            ])

            # Salles + session + épreuves sample
            for sn in range(1, 6):
                pack['salles'].append([sub, f'Salle {sn}', str(30 + sn * 5), 'Salle normale', 'True'])
            pack['salles'].append([sub, 'Labo Sciences', '24', 'Laboratoire', 'True'])
            pack['sessions'].append([
                sub, 'Composition Trimestre 1', 'composition', YEAR,
                '2025-12-01', '2025-12-15', 'Compositions de fin de T1', 'True',
            ])
            # Une épreuve par classe (1ère matière)
            for ci, spec in enumerate(specs[:8]):
                subs = subjects_for_class(spec)
                pack['epreuves'].append([
                    sub, 'Composition Trimestre 1', subs[0][1], spec['class_nom'],
                    f'Salle {(ci % 5) + 1}', surv_u,
                    f'2025-12-{(ci % 10) + 1:02d}', '08:00', '10:00', '120', subs[0][2],
                ])
                # EDT sample
                pack['edt'].append([
                    sub, spec['class_nom'], subs[0][1],
                    teacher_usernames[ci % len(teacher_usernames)],
                    f'Salle {(ci % 5) + 1}', str(ci % 5), '08:00', '10:00', YEAR, 'True',
                ])

            # Stock
            articles = [
                ('Chemise uniforme', 'UNI-001', 'uniforme', 80, 3500, 5000),
                ('Cahier 200 pages', 'FOU-010', 'fourniture', 200, 500, 800),
                ('Manuel Maths', 'LIV-MATH', 'livre', 40, 4500, 6000),
                ('Kit labo', 'MAT-LAB', 'materiel', 15, 25000, 0),
            ]
            for nom, ref, cat, qty, pa, pv in articles:
                pack['stock'].append([sub, nom, ref, cat, 'Stock test', str(qty), '10', str(pa), str(pv), 'True'])
                pack['mvt'].append([sub, nom, 'entree', str(qty), 'Approvisionnement initial', admin_u])

            pack['fees'].extend([
                [sub, 'Scolarité', '150000', 'Frais annuels', 'True', 'False'],
                [sub, 'Inscription', '25000', 'Frais inscription', 'True', 'False'],
            ])

        return pack

    def _unique_user(self, used: set, nom: str, prenom: str) -> str:
        base = slug_username(nom, prenom)
        u = base
        n = 2
        while u in used:
            u = f'{base}{n}'
            n += 1
        used.add(u)
        return u

    def write_excel(self, pack):
        mapping = [
            ('02_ecoles.xlsx', pack['ecoles']),
            ('01_utilisateurs.xlsx', pack['users']),
            ('03_affiliations.xlsx', pack['affiliations']),
            ('04_niveaux.xlsx', pack['niveaux']),
            ('05_series.xlsx', pack['series']),
            ('06_classes.xlsx', pack['classes']),
            ('07_eleves.xlsx', pack['eleves']),
            ('21_matieres.xlsx', pack['matieres']),
            ('22_periodes_evaluation.xlsx', pack['periodes']),
            ('14_presences.xlsx', pack['presences']),
            ('17_salles.xlsx', pack['salles']),
            ('18_sessions_examen.xlsx', pack['sessions']),
            ('19_epreuves.xlsx', pack['epreuves']),
            ('20_emploi_du_temps.xlsx', pack['edt']),
            ('15_articles_stock.xlsx', pack['stock']),
            ('16_mouvements_stock.xlsx', pack['mvt']),
            ('10_personnel.xlsx', pack['personnel']),
            ('11_contrats.xlsx', pack['contrats']),
            ('08_types_frais.xlsx', pack['fees']),
        ]
        for fname, rows in mapping:
            path = ROOT / fname
            wb = load_workbook(path)
            write_rows(wb.active, rows)
            wb.save(path)
            self.stdout.write(f'  ✓ {fname}: {len(rows)} lignes')

        # Vider transactions / absences / fiches (générés à l'apply ou manuellement)
        for fname in ('09_transactions.xlsx', '12_absences_personnel.xlsx', '13_fiches_paie.xlsx'):
            path = ROOT / fname
            wb = load_workbook(path)
            clear_sheet_data(wb.active)
            wb.save(path)

    def import_excel(self):
        call_command('import_excel_schools')
        call_command('import_excel_users')
        call_command('import_excel_affiliations')
        call_command('import_excel_niveaux')
        call_command('import_excel_series')
        call_command('import_excel_classes')
        call_command('import_excel_students')
        # Modules sans commande dédiée : peuplés dans seed_runtime depuis Excel déjà écrit
        # ou via ORM ci-dessous.

    def seed_runtime(self, pack):
        """Complète matières, périodes, notes, présences, exams, stock, RH depuis pack + ORM."""
        from openpyxl import load_workbook as lw

        def rows_of(fname):
            wb = lw(ROOT / fname)
            ws = wb.active
            headers = [c.value for c in ws[4]]
            out = []
            for row in ws.iter_rows(min_row=5, values_only=True):
                if not row or not row[0]:
                    continue
                out.append(dict(zip(headers, row)))
            return out

        # Matières
        for d in rows_of('21_matieres.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            classe = Classe.objects.for_school(school).filter(nom__iexact=d['classe_nom*']).first()
            if not classe:
                continue
            code = d.get('code') or ''
            nom = d['nom*']
            coef = Decimal(str(d['coefficient*']))
            cat = CatalogSubject.objects.filter(code__iexact=code).first()
            mat, _ = Matiere.objects.update_or_create(
                school=school, classe=classe, nom=nom,
                defaults={
                    'code': code, 'coefficient': coef, 'is_active': True,
                    'catalog_subject': cat, 'taux_horaire': Decimal('2500'),
                },
            )
            teachers = [x.strip() for x in str(d.get('enseignant_username') or '').replace(',', ';').split(';') if x.strip()]
            users = list(CustomUser.objects.filter(username__in=teachers))
            if users:
                mat.enseignant = users[0]
                mat.save(update_fields=['enseignant'])
                mat.enseignants.set(users)

        # Périodes
        for d in rows_of('22_periodes_evaluation.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            PeriodeEvaluation.objects.update_or_create(
                school=school, nom=d['nom*'], annee_scolaire=d['annee_scolaire*'],
                defaults={
                    'type_periode': d['type_periode*'],
                    'numero': int(d['numero*']),
                    'date_debut': d.get('date_debut') or None,
                    'date_fin': d.get('date_fin') or None,
                    'is_active': True,
                },
            )

        # Salles / sessions / épreuves / EDT / stock / présences via ORM from pack files
        for d in rows_of('17_salles.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            Salle.objects.update_or_create(
                school=school, nom=d['nom*'],
                defaults={'capacite': int(d['capacite*']), 'type_salle': d.get('type_salle') or '', 'is_active': True},
            )

        for d in rows_of('18_sessions_examen.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            ExamSession.objects.update_or_create(
                school=school, nom=d['nom*'],
                defaults={
                    'type_examen': d['type_examen*'],
                    'annee_scolaire': d['annee_scolaire*'],
                    'date_debut': d['date_debut*'],
                    'date_fin': d['date_fin*'],
                    'description': d.get('description') or '',
                    'is_active': True,
                },
            )

        for d in rows_of('19_epreuves.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            session = ExamSession.objects.for_school(school).filter(nom__iexact=d['session_nom*']).first()
            classe = Classe.objects.for_school(school).filter(nom__iexact=d['classe_nom*']).first()
            matiere = Matiere.objects.for_school(school).filter(classe=classe, nom__iexact=d['matiere_nom*']).first() if classe else None
            salle = Salle.objects.for_school(school).filter(nom__iexact=d.get('salle_nom') or '').first()
            surv = CustomUser.objects.filter(username=d.get('surveillant_username') or '').first()
            if not (session and classe and matiere):
                continue
            Epreuve.objects.get_or_create(
                school=school, session=session, classe=classe, matiere=matiere, date=d['date*'],
                defaults={
                    'heure_debut': d['heure_debut*'], 'heure_fin': d['heure_fin*'],
                    'salle': salle, 'surveillant': surv,
                    'duree_minutes': int(d['duree_minutes'] or 120),
                    'coefficient': Decimal(str(d.get('coefficient') or matiere.coefficient)),
                },
            )

        for d in rows_of('20_emploi_du_temps.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            classe = Classe.objects.for_school(school).filter(nom__iexact=d['classe_nom*']).first()
            matiere = Matiere.objects.for_school(school).filter(classe=classe, nom__iexact=d['matiere_nom*']).first() if classe else None
            enseignant = CustomUser.objects.filter(username=d.get('enseignant_username') or '').first()
            salle = Salle.objects.for_school(school).filter(nom__iexact=d.get('salle_nom') or '').first()
            if not (classe and matiere):
                continue
            EmploiDuTemps.objects.update_or_create(
                school=school, classe=classe, matiere=matiere, jour=int(d['jour*']),
                heure_debut=d['heure_debut*'], annee_scolaire=d['annee_scolaire*'],
                defaults={
                    'heure_fin': d['heure_fin*'], 'enseignant': enseignant,
                    'salle': salle, 'is_active': True,
                },
            )

        for d in rows_of('15_articles_stock.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            ArticleStock.objects.update_or_create(
                school=school, nom=d['nom*'], reference=d.get('reference') or '',
                defaults={
                    'categorie': d.get('categorie') or 'autre',
                    'description': d.get('description') or '',
                    'quantite_actuelle': int(d.get('quantite_actuelle') or 0),
                    'seuil_alerte': int(d.get('seuil_alerte') or 10),
                    'prix_achat': Decimal(str(d.get('prix_achat') or 0)),
                    'prix_vente': Decimal(str(d.get('prix_vente') or 0)),
                    'is_active': True,
                },
            )

        for d in rows_of('16_mouvements_stock.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            art = ArticleStock.objects.for_school(school).filter(nom__iexact=d['article_nom*']).first()
            user = CustomUser.objects.filter(username=d.get('enregistre_par_username') or '').first()
            if not art:
                continue
            exists = MouvementStock.objects.filter(
                school=school, article=art, type_mvt=d['type_mvt*'],
                quantite=int(d['quantite*']), motif=d.get('motif') or '',
            ).exists()
            if not exists:
                MouvementStock.objects.create(
                    school=school, article=art, type_mvt=d['type_mvt*'],
                    quantite=int(d['quantite*']), motif=d.get('motif') or '',
                    enregistre_par=user,
                )

        for d in rows_of('10_personnel.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            user = CustomUser.objects.filter(username=d.get('username_lien') or '').first()
            defaults = {
                'nom': d['nom*'], 'prenom': d['prenom*'], 'sexe': d.get('sexe') or 'M',
                'telephone': d.get('telephone') or '', 'email': d.get('email') or '',
                'type_personnel': d.get('type_personnel') or 'enseignant',
                'statut': d.get('statut') or 'actif',
                'poste': d.get('poste') or '', 'user': user,
            }
            existing = Personnel.objects.filter(school=school, matricule=d['matricule*']).first()
            if not existing and user:
                existing = Personnel.objects.filter(school=school, user=user).first()
            if existing:
                for k, v in defaults.items():
                    setattr(existing, k, v)
                existing.matricule = d['matricule*']
                existing.save()
            else:
                Personnel.objects.create(school=school, matricule=d['matricule*'], **defaults)

        for d in rows_of('11_contrats.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            pers = Personnel.objects.for_school(school).filter(matricule=d['personnel_matricule*']).first()
            if not pers:
                continue
            Contrat.objects.update_or_create(
                school=school, personnel=pers, date_debut=d['date_debut*'],
                defaults={
                    'type_contrat': d['type_contrat*'],
                    'salaire_base': Decimal(str(d['salaire_base*'])),
                    'primes': Decimal(str(d.get('primes') or 0)),
                    'indemnites': Decimal(str(d.get('indemnites') or 0)),
                    'description': d.get('description') or '',
                },
            )

        # Présences
        for d in rows_of('14_presences.xlsx'):
            school = School.objects.get(subdomain=d['school_subdomain*'])
            student = Student.objects.for_school(school).filter(matricule=d['student_matricule*']).first()
            classe = Classe.objects.for_school(school).filter(nom__iexact=d['classe_nom*']).first()
            recorder = CustomUser.objects.filter(username=d['recorded_by_username*']).first()
            if not (student and classe):
                continue
            day = d['date*']
            if isinstance(day, str):
                day = date.fromisoformat(day)
            AttendanceSession.objects.get_or_create(
                school=school, classe=classe, date=day,
                defaults={'recorded_by': recorder, 'is_complete': False},
            )
            Attendance.objects.update_or_create(
                school=school, student=student, classe=classe, date=day,
                defaults={'status': d['status*'], 'notes': d.get('notes') or '', 'recorded_by': recorder, 'is_synced': True},
            )

        # Notes : chaque élève × chaque matière × Trimestre 1 (bulk)
        self.stdout.write('Création des notes (élèves × matières)…')
        note_count = 0
        for school in School.objects.filter(subdomain__in=[s['subdomain'] for s in SCHOOLS]):
            periode = PeriodeEvaluation.objects.for_school(school).filter(nom__iexact='Trimestre 1').first()
            if not periode:
                continue
            meta = pack['meta'].get(school.subdomain) or {}
            saisie = CustomUser.objects.filter(username=meta.get('admin') or '').first()
            if not saisie:
                saisie = CustomUser.objects.filter(is_superuser=True).first()
            # Skip if already populated
            existing = Note.objects.for_school(school).filter(periode=periode).count()
            expected_min = Student.objects.for_school(school).count() * 5
            if existing >= expected_min:
                note_count += existing
                continue
            batch = []
            for student in Student.objects.for_school(school).select_related('classe'):
                if not student.classe_id:
                    continue
                mats = list(Matiere.objects.for_school(school).filter(classe=student.classe, is_active=True))
                for mat in mats:
                    score = Decimal(str(round(random.uniform(6.0, 19.5), 2)))
                    batch.append(Note(
                        school=school, student=student, matiere=mat, periode=periode,
                        note=score, note_max=Decimal('20'), appreciation='',
                        saisie_par=saisie,
                    ))
                    if len(batch) >= 1000:
                        Note.objects.bulk_create(batch, ignore_conflicts=True)
                        note_count += len(batch)
                        batch = []
            if batch:
                Note.objects.bulk_create(batch, ignore_conflicts=True)
                note_count += len(batch)
        self.stdout.write(f'  Notes créées/MAJ: {note_count}')

        # Heures enseignées (KPI / paie horaire) — confirmées sur EDT
        self.stdout.write('Création des heures enseignées (KPI)…')
        heure_count = 0
        for school in School.objects.filter(subdomain__in=[s['subdomain'] for s in SCHOOLS]):
            for edt in EmploiDuTemps.objects.for_school(school).filter(is_active=True).select_related(
                'enseignant', 'matiere',
            ):
                if not edt.enseignant_id:
                    continue
                # taux sur matière pour KPI / paie horaire
                if edt.matiere.taux_horaire is None:
                    edt.matiere.taux_horaire = Decimal('2500')
                    edt.matiere.save(update_fields=['taux_horaire'])
                start = edt.heure_debut
                end = edt.heure_fin
                duree = Decimal('2.00')
                if start and end:
                    secs = (end.hour * 3600 + end.minute * 60) - (start.hour * 3600 + start.minute * 60)
                    if secs > 0:
                        duree = (Decimal(secs) / Decimal(3600)).quantize(Decimal('0.01'))
                for week in range(4):
                    base = date(2026, 3, 2) + timedelta(weeks=week, days=int(edt.jour or 0))
                    _, created = HeureEnseignee.objects.get_or_create(
                        school=school,
                        enseignant=edt.enseignant,
                        matiere=edt.matiere,
                        date=base,
                        heure_debut=edt.heure_debut,
                        defaults={
                            'heure_fin': edt.heure_fin,
                            'duree_heures': duree,
                            'statut': HeureEnseignee.STATUT_CONFIRMEE,
                            'source': HeureEnseignee.SOURCE_EDT,
                        },
                    )
                    if created:
                        heure_count += 1
        self.stdout.write(f'  Heures confirmées: {heure_count}')

        # Abonnements manquants
        for school in School.objects.filter(subdomain__in=[s['subdomain'] for s in SCHOOLS]):
            Subscription.objects.get_or_create(
                school=school,
                defaults={
                    'plan': 'classic', 'duration_months': 12,
                    'start_date': timezone.now(),
                    'end_date': timezone.now() + timedelta(days=365),
                    'is_active': True,
                },
            )
