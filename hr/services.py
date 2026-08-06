"""
Sync comptes école (UserSchool) → fiches RH (Personnel).
Le dashboard compte les affiliations ; RH affiche Personnel.
"""
from __future__ import annotations

from django.db import transaction
from django.db.models import Q

from accounts.models import UserSchool
from .models import Personnel

# Rôles école considérés comme employés (hors lecture seule)
ROLE_TO_HR = {
    'teacher': ('enseignant', 'Enseignant'),
    'admin': ('direction', 'Administrateur (Proviseur / Censeur)'),
    'accountant': ('administratif', 'Comptable (Intendant / Économe)'),
    'surveillant': ('surveillance', 'Surveillant'),
}

_ROLE_PRIORITY = {
    'teacher': 0,
    'admin': 1,
    'accountant': 2,
    'surveillant': 3,
}


def _preferred_role(roles: list[str]) -> str | None:
    staff = [r for r in roles if r in ROLE_TO_HR]
    if not staff:
        return None
    return min(staff, key=lambda r: _ROLE_PRIORITY[r])


def _matricule_for(school_id: int, user_id: int) -> str:
    return f'US-{school_id}-{user_id}'


@transaction.atomic
def ensure_personnel_for_user(school, user) -> Personnel | None:
    """Crée ou met à jour la fiche RH pour un utilisateur affilié à l'école."""
    roles = list(
        UserSchool.objects.filter(
            school=school, user=user, is_active=True,
            role__in=ROLE_TO_HR.keys(),
        ).values_list('role', flat=True)
    )
    role = _preferred_role(roles)
    if role is None:
        return None

    type_personnel, poste_default = ROLE_TO_HR[role]
    nom = (user.last_name or '').strip() or user.username
    prenom = (user.first_name or '').strip() or '—'
    matricule = _matricule_for(school.id, user.id)

    personnel = (
        Personnel.objects.for_school(school)
        .filter(Q(user=user) | Q(matricule=matricule))
        .first()
    )

    if personnel is None:
        # Matricule déjà pris manuellement → suffixe
        base = matricule
        n = 1
        while Personnel.objects.for_school(school).filter(matricule=matricule).exists():
            n += 1
            matricule = f'{base}-{n}'

        personnel = Personnel.objects.create(
            school=school,
            matricule=matricule,
            nom=nom,
            prenom=prenom,
            email=user.email or '',
            telephone=getattr(user, 'phone', '') or '',
            type_personnel=type_personnel,
            poste=poste_default,
            statut='actif',
            user=user,
            is_active=True,
        )
        return personnel

    updates = []
    if personnel.user_id != user.id:
        personnel.user = user
        updates.append('user')
    if personnel.type_personnel != type_personnel:
        # Ne pas écraser un type plus « métier » déjà saisi manuellement
        # sauf si la fiche vient du sync (matricule US-*)
        if personnel.matricule.startswith('US-'):
            personnel.type_personnel = type_personnel
            updates.append('type_personnel')
    if personnel.matricule.startswith('US-'):
        if personnel.nom != nom:
            personnel.nom = nom
            updates.append('nom')
        if personnel.prenom != prenom:
            personnel.prenom = prenom
            updates.append('prenom')
        if not personnel.poste:
            personnel.poste = poste_default
            updates.append('poste')
        if user.email and personnel.email != user.email:
            personnel.email = user.email
            updates.append('email')
        phone = getattr(user, 'phone', '') or ''
        if phone and personnel.telephone != phone:
            personnel.telephone = phone
            updates.append('telephone')
    if not personnel.is_active:
        personnel.is_active = True
        updates.append('is_active')
    if personnel.statut != 'actif' and personnel.matricule.startswith('US-'):
        personnel.statut = 'actif'
        updates.append('statut')

    if updates:
        updates.append('updated_at')
        personnel.save(update_fields=updates)
    return personnel


def deactivate_personnel_for_user(school, user) -> bool:
    """
    Désactive la fiche RH liée si l'utilisateur n'a plus d'affiliation RH active.
    Retourne True si une fiche a été désactivée.
    """
    still_active = UserSchool.objects.filter(
        school=school, user=user, is_active=True, role__in=ROLE_TO_HR.keys(),
    ).exists()
    if still_active:
        return False

    personnel = Personnel.objects.for_school(school).filter(user=user).first()
    if personnel is None:
        return False

    updates = []
    if personnel.is_active:
        personnel.is_active = False
        updates.append('is_active')
    if personnel.statut == 'actif' and personnel.matricule.startswith('US-'):
        personnel.statut = 'inactif'
        updates.append('statut')
    if updates:
        updates.append('updated_at')
        personnel.save(update_fields=updates)
        return True
    return False


def sync_school_personnel(school) -> int:
    """
    Aligne les fiches RH sur les affiliations actives de l'école.
    Retourne le nombre de fiches créées ou mises à jour (touchées).
    """
    user_ids = (
        UserSchool.objects.filter(
            school=school,
            is_active=True,
            role__in=ROLE_TO_HR.keys(),
            user__is_active=True,
        )
        .values_list('user_id', flat=True)
        .distinct()
    )
    touched = 0
    from accounts.models import CustomUser
    for user in CustomUser.objects.filter(id__in=user_ids):
        if ensure_personnel_for_user(school, user) is not None:
            touched += 1
    return touched
