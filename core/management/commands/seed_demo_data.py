"""
Peuple la plateforme avec 4 écoles de démo (FR, EN, bilingue, technique).

Usage :
  DEMO_USER_PASSWORD=<mot_de_passe> python manage.py seed_demo_data
  python manage.py seed_demo_data --students-per-class 8

Mot de passe personnel école : lu depuis DEMO_USER_PASSWORD (ou généré aléatoirement).
Conserve le superadmin existant (ex. isaac_fouane).
"""
from __future__ import annotations

import os
import random
import secrets
import unicodedata
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import UserSchool
from finances.models import FeeType
from finances.services.transaction_service import TransactionService
from hr.models import Contrat, Personnel
from schools.models import AcademicYearCatalog, School, SchoolAcademicYear, Subscription
from schools.pricing import CLASSIC_PRICES, PLAN_CLASSIC, add_months, get_plan_amount
from students.catalog_data import GROUPS_ABC, GROUPS_M
from students.catalog_service import groups_for_level, level_needs_variant, sync_offers
from students.models import CatalogLevel, CatalogSubject, CatalogVariant, Classe, Student
from students.subject_catalog_service import sync_classe_subjects, sync_subject_offers

CustomUser = get_user_model()

PASSWORD = os.environ.get('DEMO_USER_PASSWORD') or secrets.token_urlsafe(12)
YEAR = '2025-2026'
INSCRIPTION_AMOUNT = Decimal('25000')

FIRST_NAMES_M = [
    'Jean', 'Paul', 'Pierre', 'Marc', 'Luc', 'Eric', 'Alain', 'Bruno', 'Serge', 'Patrick',
    'Joseph', 'Daniel', 'Samuel', 'David', 'Kevin', 'Boris', 'Franck', 'Yves', 'Roger', 'Claude',
    'Armand', 'Cédric', 'Gilles', 'Henri', 'Ibrahim', 'Jacques', 'Laurent', 'Martin', 'Nicolas', 'Olivier',
]
FIRST_NAMES_F = [
    'Marie', 'Sophie', 'Claire', 'Anne', 'Julie', 'Laura', 'Nadia', 'Amina', 'Fatou', 'Grace',
    'Esther', 'Ruth', 'Sarah', 'Linda', 'Carine', 'Patricia', 'Helene', 'Diane', 'Ornella', 'Melissa',
    'Aurore', 'Béatrice', 'Christelle', 'Dorothée', 'Élise', 'Florence', 'Gisèle', 'Hortense', 'Inès', 'Josiane',
]
LAST_NAMES = [
    'Mbarga', 'Nguema', 'Fouda', 'Kamga', 'Tchoumi', 'Owona', 'Essomba', 'Atangana', 'Bella', 'Ndjock',
    'Mekongo', 'Abega', 'Manga', 'Etoa', 'Ngono', 'Onana', 'Mvondo', 'Ebongo', 'Simo', 'Tchinda',
    'Fotso', 'Kuete', 'Djoumessi', 'Nana', 'Fokou', 'Tambekou', 'Njike', 'Zambo', 'Ekotto', 'Nkoa',
    'Assiga', 'Bengono', 'Ekongolo', 'Mbezele', 'Nkongo', 'Ombolo', 'Songue', 'Tanga', 'Yonta', 'Ze',
]

SCHOOLS = [
    {
        'name': 'Lycée Général Leclerc',
        'subdomain': 'lycee-leclerc',
        'city': 'Yaoundé',
        'education_system': 'fr',
        'form4_mode': '',
        'mode_paie': 'fixe',
        'kind': 'fr_gen',
        'theme_color': '#1B4FD8',
        'subscription': {'duration_months': 1},
    },
    {
        'name': 'GBHS Bamenda',
        'subdomain': 'gbhs-bamenda',
        'city': 'Bamenda',
        'education_system': 'en',
        'form4_mode': 'stream',
        'mode_paie': 'fixe',
        'kind': 'en',
        'theme_color': '#0F766E',
        'subscription': {'duration_months': 3},
    },
    {
        'name': 'Collège Bilingue de Douala',
        'subdomain': 'college-bilingue-dla',
        'city': 'Douala',
        'education_system': 'bilingual',
        'form4_mode': 'stream',
        'mode_paie': 'horaire',
        'kind': 'bilingual',
        'theme_color': '#7C3AED',
        'subscription': {'duration_months': 6},
    },
    {
        'name': 'Lycée Technique de Bafoussam',
        'subdomain': 'lycee-tech-baf',
        'city': 'Bafoussam',
        'education_system': 'fr',
        'form4_mode': '',
        'mode_paie': 'horaire',
        'kind': 'fr_tech',
        'theme_color': '#B45309',
        'subscription': {'duration_months': 12},
    },
]

STAFF_ROLES = (
    ('admin', 'direction', 'Proviseur'),
    ('accountant', 'administratif', 'Intendant'),
    ('surveillant', 'surveillance', 'Surveillant général'),
    ('teacher', 'enseignant', 'Enseignant'),
    ('teacher', 'enseignant', 'Enseignant'),
    ('teacher', 'enseignant', 'Enseignant'),
)


def slug_username(nom: str, prenom: str) -> str:
    raw = f'{nom}_{prenom}'.lower().replace(' ', '_').replace("'", '')
    norm = unicodedata.normalize('NFKD', raw)
    return ''.join(c for c in norm if not unicodedata.combining(c) and (c.isalnum() or c == '_'))


def unique_username(used: set[str], nom: str, prenom: str) -> str:
    base = slug_username(nom, prenom) or 'user'
    candidate = base
    n = 2
    while candidate in used or CustomUser.objects.filter(username=candidate).exists():
        candidate = f'{base}{n}'
        n += 1
    used.add(candidate)
    return candidate


def level_allowed_for_kind(level: CatalogLevel, kind: str) -> bool:
    if kind == 'fr_gen':
        return level.system == 'fr' and level.track == 'general'
    if kind == 'en':
        return level.system == 'en' and level.track == 'general'
    if kind == 'bilingual':
        return level.track == 'general' and level.system in ('fr', 'en')
    if kind == 'fr_tech':
        if level.system != 'fr':
            return False
        if level.track.startswith('technical'):
            return True
        # Collège général 6ème / 5ème avant la filière technique
        return level.track == 'general' and level.code in ('6eme', '5eme')
    return False


def build_offer_items(school, kind: str) -> list[dict]:
    """Toutes les classes catalogue disponibles pour le type d'école."""
    items = []
    form4_mode = school.form4_mode or ''
    levels = (
        CatalogLevel.objects.filter(is_active=True)
        .prefetch_related('variants')
        .order_by('ordre')
    )
    for level in levels:
        if not level_allowed_for_kind(level, kind):
            continue

        variants = [v for v in level.variants.all() if v.is_active]
        if level.code == 'form4':
            if form4_mode == 'groups':
                variants = []
            elif form4_mode == 'stream':
                variants = [v for v in variants if v.code in ('ARTS', 'SCIENCE')]
            else:
                continue

        naming = getattr(school, 'class_group_naming', '') or 'mixed'
        groups = groups_for_level(level, form4_mode, naming)
        needs_variant = level_needs_variant(level, form4_mode)

        if groups and needs_variant:
            for group in groups:
                for variant in variants:
                    items.append({
                        'catalog_level_id': level.id,
                        'catalog_variant_id': variant.id,
                        'group_code': group,
                    })
        elif groups:
            for group in groups:
                items.append({
                    'catalog_level_id': level.id,
                    'group_code': group,
                })
        elif needs_variant:
            for variant in variants:
                items.append({
                    'catalog_level_id': level.id,
                    'catalog_variant_id': variant.id,
                })
        else:
            items.append({'catalog_level_id': level.id})
    return items


def pension_amount_for_classe(classe: Classe) -> Decimal:
    """Montant pension variable par niveau (inscription reste fixe)."""
    code = (classe.catalog_level.code if classe.catalog_level_id else '') or ''
    table = {
        '6eme': 180_000, '5eme': 190_000, '4eme': 200_000, '3eme': 210_000,
        '2nde': 250_000, '1ere': 270_000, 'tle': 300_000,
        '4eme_cap': 220_000, '3eme_cap': 230_000,
        '2nde_tech': 260_000, '1ere_tech': 280_000, 'tle_tech': 310_000,
        '2nde_stt': 255_000, '1ere_stt': 275_000, 'tle_stt': 305_000,
        'form1': 180_000, 'form2': 190_000, 'form3': 200_000,
        'form4': 220_000, 'form5': 240_000,
        'lower_sixth': 280_000, 'upper_sixth': 300_000,
    }
    return Decimal(str(table.get(code, 250_000)))


class Command(BaseCommand):
    help = 'Peuple 4 écoles démo (FR / EN / bilingue / technique) avec classes, élèves, RH, finances.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--students-per-class',
            type=int,
            default=6,
            help='Nombre d\'élèves par classe (défaut: 6).',
        )
        parser.add_argument(
            '--reset-demo-schools',
            action='store_true',
            help='Supprime les 4 écoles démo (et données liées) avant de recréer.',
        )
        parser.add_argument(
            '--only-subdomain',
            type=str,
            default='',
            help=(
                'Ne peupler que cette école (ex. lycee-tech-baf = abo 12 mois). '
                'Les catalogues globaux sont toujours synchronisés.'
            ),
        )

    def handle(self, *args, **options):
        random.seed(63)
        students_per_class = max(1, int(options['students_per_class']))
        only = (options.get('only_subdomain') or '').strip().lower()

        self.stdout.write('→ Catalogues plateforme (classes + matières)…')
        call_command('seed_class_catalog')

        if options['reset_demo_schools']:
            subs = [s['subdomain'] for s in SCHOOLS]
            deleted, _ = School.objects.filter(subdomain__in=subs).delete()
            self.stdout.write(f'  Écoles démo précédentes supprimées ({deleted} objets).')

        year_cat, _ = AcademicYearCatalog.objects.update_or_create(
            label=YEAR,
            defaults={
                'start_date': date(2025, 9, 1),
                'end_date': date(2026, 6, 30),
                'is_active': True,
            },
        )

        used_usernames: set[str] = set(
            CustomUser.objects.values_list('username', flat=True)
        )
        used_student_keys: set[tuple[str, str]] = set()
        name_idx = 0

        schools_to_seed = SCHOOLS
        if only:
            schools_to_seed = [s for s in SCHOOLS if s['subdomain'] == only]
            if not schools_to_seed:
                known = ', '.join(s['subdomain'] for s in SCHOOLS)
                self.stderr.write(
                    self.style.ERROR(
                        f'Sous-domaine inconnu: {only!r}. Connus: {known}'
                    )
                )
                return

        for si, spec in enumerate(schools_to_seed):
            self.stdout.write(self.style.NOTICE(f'\n=== {spec["name"]} ==='))
            school = self._ensure_school(spec, year_cat)
            self._ensure_subscription(school, spec['subscription'])
            staff = self._seed_staff(school, si, used_usernames)
            admin = staff['admin']

            items = build_offer_items(school, spec['kind'])
            offers, warnings = sync_offers(school, items, annee_scolaire=YEAR)
            for w in warnings:
                self.stdout.write(self.style.WARNING(f'  offer: {w}'))
            self.stdout.write(f'  Classes actives : {len(offers)}')

            subject_ids = list(
                CatalogSubject.objects.filter(is_active=True).values_list('id', flat=True)
            )
            sync_subject_offers(school, subject_ids)

            classes = list(
                Classe.objects.for_school(school).filter(is_active=True, annee_scolaire=YEAR)
            )
            teachers = [u for role, u in staff['by_role'] if role == 'teacher']
            for classe in classes:
                sync_classe_subjects(school, classe, apply_suggested=True)
                for mat in classe.matieres.filter(is_active=True):
                    if teachers and not mat.enseignants.exists():
                        mat.set_enseignants([random.choice(teachers)])

            inscription, pension = self._seed_fees(school, classes)
            created_students = self._seed_students(
                school, classes, students_per_class, used_student_keys, name_idx,
            )
            name_idx += created_students
            self._seed_inscription_payments(school, admin, inscription)
            self.stdout.write(
                self.style.SUCCESS(
                    f'  Élèves : {created_students} | Inscriptions payées | '
                    f'Pension configurée ({pension.amount} FCFA défaut)'
                )
            )

        self.stdout.write(self.style.SUCCESS(
            f'\nTerminé. Mot de passe personnel école : {PASSWORD}\n'
            'Exemples de login admin : voir affiliations UserSchool (rôle admin).'
        ))
        for spec in schools_to_seed:
            school = School.objects.filter(subdomain=spec['subdomain']).first()
            if not school:
                continue
            admin_aff = (
                UserSchool.objects.filter(school=school, role='admin', is_active=True)
                .select_related('user')
                .first()
            )
            sub = getattr(school, 'subscription', None)
            self.stdout.write(
                f"  • {school.name} — admin={admin_aff.user.username if admin_aff else '?'} "
                f"— abo={sub.duration_months if sub else '?'} mois"
            )

    def _ensure_school(self, spec, year_cat):
        school, created = School.objects.update_or_create(
            subdomain=spec['subdomain'],
            defaults={
                'name': spec['name'],
                'city': spec['city'],
                'country': 'Cameroun',
                'address': f"BP {100 + hash(spec['subdomain']) % 900}, {spec['city']}",
                'phone': f"+2376{abs(hash(spec['subdomain'])) % 10_000_000:07d}"[:13],
                'email': f"contact@{spec['subdomain']}.test",
                'education_system': spec['education_system'],
                'form4_mode': spec['form4_mode'],
                'mode_paie': spec['mode_paie'],
                'mode_bulletin': 'trimestriel',
                'current_year': YEAR,
                'is_active': True,
                'theme_color': spec['theme_color'],
                'has_used_trial': True,
            },
        )
        SchoolAcademicYear.objects.update_or_create(
            school=school,
            label=YEAR,
            defaults={
                'start_date': year_cat.start_date,
                'end_date': year_cat.end_date,
                'source': 'platform',
                'catalog': year_cat,
                'is_current': True,
                'is_active': True,
            },
        )
        self.stdout.write(f'  École {"créée" if created else "mise à jour"} : {school.subdomain}')
        return school

    def _ensure_subscription(self, school, sub_spec):
        months = int(sub_spec['duration_months'])
        amount = Decimal(str(get_plan_amount(PLAN_CLASSIC, months)))
        start = timezone.now()
        end = add_months(start, months)
        Subscription.objects.update_or_create(
            school=school,
            defaults={
                'plan': PLAN_CLASSIC,
                'duration_months': months,
                'start_date': start,
                'end_date': end,
                'is_active': True,
                'amount_paid': amount,
                'is_first_payment': False,
                'renewal_count': 1,
                'last_renewed_at': start,
                'notes': f'Seed démo — Classique {months} mois ({CLASSIC_PRICES[months]} FCFA)',
            },
        )
        self.stdout.write(f'  Abonnement : Classique {months} mois ({amount} FCFA)')

    def _seed_staff(self, school, school_index: int, used_usernames: set[str]):
        staff = {'by_role': [], 'admin': None}
        for ri, (role, type_pers, poste) in enumerate(STAFF_ROLES):
            nom = LAST_NAMES[(school_index * 7 + ri * 3) % len(LAST_NAMES)]
            prenom = (FIRST_NAMES_M if ri % 2 == 0 else FIRST_NAMES_F)[
                (school_index + ri) % 30
            ]
            username = unique_username(used_usernames, nom, prenom)
            user, created = CustomUser.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@{school.subdomain}.test',
                    'first_name': prenom,
                    'last_name': nom,
                    'role': role,
                    'is_staff': False,
                    'is_active': True,
                    'phone': f'+23769{(school_index * 10 + ri):02d}{ri:04d}',
                },
            )
            if created or not user.has_usable_password():
                user.set_password(PASSWORD)
                user.save(update_fields=['password'])
            else:
                # Toujours aligner le MDP seed demandé
                user.set_password(PASSWORD)
                user.role = role
                user.first_name = prenom
                user.last_name = nom
                user.save()

            UserSchool.objects.update_or_create(
                user=user, school=school, role=role,
                defaults={'is_active': True},
            )
            # Admin aussi enseignant (pratique réelle)
            if role == 'admin':
                UserSchool.objects.update_or_create(
                    user=user, school=school, role='teacher',
                    defaults={'is_active': True},
                )
                staff['admin'] = user

            matricule = f'P-{school.subdomain[:8].upper()}-{ri + 1:02d}'
            personnel = Personnel.objects.for_school(school).filter(user=user).first()
            if personnel is None:
                personnel = Personnel.objects.for_school(school).filter(matricule=matricule).first()
            defaults_pers = {
                'matricule': matricule,
                'nom': nom,
                'prenom': prenom,
                'sexe': 'M' if ri % 2 == 0 else 'F',
                'type_personnel': type_pers,
                'poste': poste,
                'statut': 'actif',
                'user': user,
                'date_embauche': date(2024, 9, 1),
                'telephone': user.phone,
                'email': user.email,
                'is_active': True,
            }
            if personnel is None:
                personnel = Personnel.objects.create(school=school, **defaults_pers)
            else:
                matricule_taken = (
                    Personnel.objects.for_school(school)
                    .filter(matricule=matricule)
                    .exclude(pk=personnel.pk)
                    .exists()
                )
                for k, v in defaults_pers.items():
                    if k == 'matricule' and matricule_taken:
                        continue
                    setattr(personnel, k, v)
                personnel.save()

            contrat = Contrat.objects.for_school(school).filter(
                personnel=personnel, statut='actif',
            ).first()
            contrat_defaults = {
                'date_debut': date(2024, 9, 1),
                'salaire_base': Decimal('180000') + Decimal(ri * 15000),
                'type_contrat': 'cdi',
                'statut': 'actif',
            }
            if contrat is None:
                Contrat.objects.create(school=school, personnel=personnel, **contrat_defaults)
            else:
                for k, v in contrat_defaults.items():
                    setattr(contrat, k, v)
                contrat.save()
            staff['by_role'].append((role, user))
            self.stdout.write(f'  Staff {role}: {username} / {PASSWORD}')
        return staff

    def _seed_fees(self, school, classes: list[Classe]):
        from finances.services.pension import (
            classe_allows_class_fee_override,
            sync_fee_class_amounts,
            sync_fee_niveau_amounts,
            sync_fee_serie_amounts,
        )
        from students.models import Niveau

        inscription, _ = FeeType.objects.update_or_create(
            school=school,
            name='Inscription',
            parent=None,
            defaults={
                'amount': INSCRIPTION_AMOUNT,
                'description': "Frais d'inscription (identique pour toutes les classes)",
                'is_active': True,
                'is_recurring': False,
                'category': FeeType.CATEGORY_INSCRIPTION,
                'sort_order': 1,
            },
        )
        pension, _ = FeeType.objects.update_or_create(
            school=school,
            name='Pension',
            parent=None,
            defaults={
                'amount': Decimal('0'),
                'description': 'Pension / scolarité (montant par niveau / série / stream)',
                'is_active': True,
                'is_recurring': False,
                'category': FeeType.CATEGORY_PENSION,
                'sort_order': 2,
            },
        )

        # Montants par série / par niveau (pension définie par classe,
        # sans montant global par défaut) + override legacy stream sans série
        serie_amounts = {}
        niveau_amounts = {}
        class_amounts = []
        for c in classes:
            amount = str(pension_amount_for_classe(c))
            if c.serie_id:
                serie_amounts[c.serie_id] = amount
            elif classe_allows_class_fee_override(c):
                class_amounts.append({'classe_id': c.id, 'amount': amount})
            elif c.niveau_id:
                niveau_amounts[c.niveau_id] = amount

        if serie_amounts:
            serie_amounts_data = [
                {'serie_id': sid, 'amount': amt}
                for sid, amt in serie_amounts.items()
            ]
            sync_fee_serie_amounts(pension, serie_amounts_data)

        if niveau_amounts:
            # Assure que les Niveau existent bien pour cette école
            valid = set(
                Niveau.objects.for_school(school)
                .filter(pk__in=niveau_amounts.keys())
                .values_list('pk', flat=True)
            )
            sync_fee_niveau_amounts(
                pension,
                [
                    {'niveau_id': nid, 'amount': amt}
                    for nid, amt in niveau_amounts.items()
                    if nid in valid
                ],
            )
        if class_amounts:
            sync_fee_class_amounts(pension, class_amounts)
        return inscription, pension

    def _seed_students(
        self,
        school,
        classes: list[Classe],
        per_class: int,
        used_keys: set[tuple[str, str]],
        start_idx: int,
    ) -> int:
        created = 0
        idx = start_idx
        for classe in classes:
            for n in range(per_class):
                while True:
                    sexe = 'M' if (idx + n) % 2 == 0 else 'F'
                    last = LAST_NAMES[idx % len(LAST_NAMES)]
                    first_pool = FIRST_NAMES_M if sexe == 'M' else FIRST_NAMES_F
                    first = first_pool[idx % len(first_pool)]
                    # Garantit unicité globale (nom+prénom)
                    if (last, first) not in used_keys:
                        used_keys.add((last, first))
                        break
                    idx += 1
                    first = f'{first_pool[idx % len(first_pool)]}{idx}'
                    last = LAST_NAMES[(idx + 17) % len(LAST_NAMES)]
                    if (last, first) not in used_keys:
                        used_keys.add((last, first))
                        break

                system = classe.catalog_level.system if classe.catalog_level_id else (
                    'en' if school.education_system == 'en' else 'fr'
                )
                track = 'technical' if (
                    classe.catalog_level_id
                    and (classe.catalog_level.track or '').startswith('technical')
                ) else 'general'
                matricule = f'{school.subdomain[:4].upper()}-{classe.id}-{n + 1:02d}-{idx:04d}'
                Student.objects.update_or_create(
                    school=school,
                    matricule=matricule,
                    defaults={
                        'nom': last,
                        'prenom': first,
                        'sexe': sexe,
                        'date_naissance': date(2008 + (idx % 6), 1 + (idx % 12), 1 + (idx % 28)),
                        'lieu_naissance': school.city,
                        'education_system': system if system in ('fr', 'en') else 'fr',
                        'track': track,
                        'classe': classe,
                        'annee_scolaire': YEAR,
                        'status': 'active',
                        'is_active': True,
                        'nom_parent': f'Parent {last}',
                        'phone_parent': f'+23767{(idx % 10000000):07d}',
                    },
                )
                created += 1
                idx += 1
        return created

    def _seed_inscription_payments(self, school, admin, inscription: FeeType):
        students = list(
            Student.objects.for_school(school).filter(is_active=True, annee_scolaire=YEAR)
        )
        self.stdout.write(f'  Paiements inscription ({len(students)} élèves)…')
        for student in students:
            exists = student.transactions.filter(
                fee_type=inscription, status='confirmed', tx_type='payment',
            ).exists()
            if exists:
                continue
            TransactionService.create(
                school=school,
                student=student,
                fee_type=inscription,
                amount=inscription.amount,
                payment_method='cash',
                recorded_by=admin,
                notes='Seed — inscription payée (pension non payée)',
            )
