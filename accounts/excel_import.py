"""
EduCore — Import Excel utilisateurs / affiliations (accounts).
"""
import logging

from django.contrib.auth import get_user_model
from django.db import transaction

from accounts.models import UserSchool
from core.excel_utils import (
    clean_cell,
    empty_import_result,
    generate_excel_template,
    parse_bool,
    read_excel_dataframe,
    validate_required_columns,
)

logger = logging.getLogger('educore')
CustomUser = get_user_model()

DEFAULT_PASSWORD = 'ChangeMe123!'
ALLOWED_ROLES = frozenset({'admin', 'accountant', 'teacher', 'surveillant', 'readonly'})

USERS_REQUISES = ['username', 'role']
USERS_OPTIONNELLES = [
    'email', 'first_name', 'last_name', 'phone', 'password_temp', 'is_active',
]
USERS_HEADERS = [
    'Username', 'Email', 'Prenom', 'Nom', 'Telephone',
    'Role', 'Mot de passe temp', 'Actif',
]
USERS_SAMPLE = [
    'jdupont', 'j.dupont@ecole.cm', 'Jean', 'Dupont', '690000001',
    'teacher', 'ChangeMe123!', 'TRUE',
]
USERS_ALIASES = {
    'username': ['user', 'login', 'identifiant', 'nom_utilisateur'],
    'email': ['mail', 'e_mail', 'courriel'],
    'first_name': ['prenom', 'prénom', 'firstname', 'given_name'],
    'last_name': ['nom', 'lastname', 'family_name', 'surname'],
    'phone': ['telephone', 'téléphone', 'tel', 'mobile'],
    'role': ['role_ecole', 'school_role', 'fonction'],
    'password_temp': [
        'password', 'mot_de_passe', 'mdp', 'temp_password', 'password_temporaire',
        'mot de passe temp', 'mot_de_passe_temp', 'password temp',
    ],
    'is_active': ['active', 'actif', 'enabled'],
}


def generate_users_template():
    return generate_excel_template(
        USERS_HEADERS,
        USERS_SAMPLE,
        sheet_title='Utilisateurs',
        filename_hint='import_utilisateurs.xlsx',
        instructions=[
            '• username* — identifiant de connexion',
            '• role* — admin | accountant | teacher | surveillant | readonly',
            '• password_temp — sinon défaut ChangeMe123!',
            '• Multi-rôles : plusieurs lignes avec le même username',
            '• Compte déjà existant : seule l’affiliation UserSchool est créée',
        ],
    )


def _count_active_users(school):
    return (
        UserSchool.objects.filter(
            school=school, is_active=True, user__is_active=True,
        )
        .values('user_id')
        .distinct()
        .count()
    )


def _check_max_users(school, user_already_member):
    """Retourne message d'erreur si limite atteinte, sinon None."""
    if user_already_member:
        return None
    sub = getattr(school, 'subscription', None)
    if not sub:
        return None
    max_users = getattr(sub, 'max_users', None)
    if max_users is None:
        return None
    if _count_active_users(school) >= max_users:
        return (
            f"Limite atteinte : votre plan autorise {max_users} utilisateur(s) maximum."
        )
    return None


def import_users_from_file(fichier, school):
    df, err = read_excel_dataframe(fichier, aliases=USERS_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, USERS_REQUISES, USERS_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            username = clean_cell(row.get('username', ''))
            role = clean_cell(row.get('role', '')).lower()
            if not username:
                results['errors'].append({'ligne': ligne, 'error': 'username manquant.'})
                continue
            if role not in ALLOWED_ROLES:
                results['errors'].append({
                    'ligne': ligne,
                    'error': f'role invalide ({role or "vide"}). '
                             f'Attendu : {", ".join(sorted(ALLOWED_ROLES))}.',
                })
                continue

            email = clean_cell(row.get('email', ''))
            first_name = clean_cell(row.get('first_name', ''))
            last_name = clean_cell(row.get('last_name', ''))
            phone = clean_cell(row.get('phone', ''))
            password_temp = clean_cell(row.get('password_temp', '')) or DEFAULT_PASSWORD
            is_active = parse_bool(row.get('is_active'), default=True)

            with transaction.atomic():
                user = CustomUser.objects.filter(username__iexact=username).first()
                created_user = False
                if not user:
                    limit_err = _check_max_users(school, user_already_member=False)
                    if limit_err:
                        results['errors'].append({'ligne': ligne, 'error': limit_err})
                        continue
                    user = CustomUser(
                        username=username,
                        email=email,
                        first_name=first_name,
                        last_name=last_name,
                        phone=phone,
                        role='readonly',
                        is_active=is_active,
                    )
                    user.set_password(password_temp)
                    user.save()
                    created_user = True
                else:
                    # Mise à jour légère des infos profil si fournies
                    changed = False
                    if email and user.email != email:
                        user.email = email
                        changed = True
                    if first_name and user.first_name != first_name:
                        user.first_name = first_name
                        changed = True
                    if last_name and user.last_name != last_name:
                        user.last_name = last_name
                        changed = True
                    if phone and user.phone != phone:
                        user.phone = phone
                        changed = True
                    if is_active is not None and user.is_active != is_active:
                        user.is_active = is_active
                        changed = True
                    if changed:
                        user.save()

                    already = UserSchool.objects.filter(
                        user=user, school=school, is_active=True,
                    ).exists()
                    limit_err = _check_max_users(school, user_already_member=already)
                    if limit_err:
                        results['errors'].append({'ligne': ligne, 'error': limit_err})
                        continue

                membership, created_m = UserSchool.objects.get_or_create(
                    user=user,
                    school=school,
                    role=role,
                    defaults={'is_active': True},
                )
                if not created_m:
                    if not membership.is_active:
                        membership.is_active = True
                        membership.save(update_fields=['is_active', 'updated_at'])
                        results['updated'] += 1
                    else:
                        results['skipped'] += 1
                elif created_user:
                    results['created'] += 1
                else:
                    results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import users] %s créés, %s MAJ, %s ignorés, %s erreurs | %s',
        results['created'], results['updated'], results['skipped'],
        len(results['errors']), school.name,
    )
    return results
