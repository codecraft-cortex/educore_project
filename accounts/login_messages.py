"""
Messages de connexion selon la cause du refus (FR + EN).
"""
from __future__ import annotations


def _prefers_english(request) -> bool:
    if request is None:
        return False
    try:
        from schools.document_i18n import is_ui_english
        return is_ui_english(request)
    except Exception:
        return False


def login_msg_user_suspended(username: str, *, en: bool) -> str:
    if en:
        return (
            f'Sorry {username}, you cannot access the platform because your account '
            f'has been suspended. Please contact your school admin to reactivate it.'
        )
    return (
        f'Désolé {username}, vous ne pouvez avoir accès à la plateforme car votre compte '
        f'a été suspendu. Veuillez contacter l’admin de votre école pour réactiver votre compte.'
    )


def login_msg_user_deleted(username: str, *, en: bool) -> str:
    if en:
        return (
            f'Sorry {username}, you cannot access the platform because your account '
            f'has been deleted. Please contact your school admin to create a new account.'
        )
    return (
        f'Désolé {username}, vous ne pouvez avoir accès à la plateforme car votre compte '
        f'a été supprimé. Veuillez contacter l’admin de votre école pour vous créer un compte.'
    )


def login_msg_school_suspended(username: str, *, en: bool) -> str:
    if en:
        return (
            f'Sorry {username}, you cannot access the platform because your school account '
            f'has been suspended.'
        )
    return (
        f'Désolé {username}, vous ne pouvez avoir accès à la plateforme car le compte '
        f'de votre école a été suspendu.'
    )


def login_msg_school_deleted(username: str, *, en: bool) -> str:
    if en:
        return (
            f'Sorry {username}, you cannot access the platform because your school account '
            f'has been deleted.'
        )
    return (
        f'Désolé {username}, vous ne pouvez avoir accès à la plateforme car le compte '
        f'de votre école a été supprimé.'
    )


def login_msg_subscription_expired(username: str, *, en: bool) -> str:
    if en:
        return (
            f'Sorry {username}, you cannot access the platform because your school '
            f'subscription has expired. Please renew the subscription to regain access.'
        )
    return (
        f'Désolé {username}, vous ne pouvez avoir accès à la plateforme car l’abonnement '
        f'de votre école est expiré. Veuillez renouveler votre abonnement pour avoir accès '
        f'à la plateforme.'
    )


def login_msg_no_affiliation(*, en: bool) -> str:
    if en:
        return 'No active school affiliation for this account.'
    return 'Aucune affiliation école active pour ce compte.'


def diagnose_login_block(user, request=None) -> str | None:
    """
    Après authentification réussie : retourne un message d'erreur si le login
    doit être refusé, sinon None.
    """
    en = _prefers_english(request)
    username = user.get_username()

    if getattr(user, 'deleted_at', None):
        return login_msg_user_deleted(username, en=en)
    if not user.is_active:
        return login_msg_user_suspended(username, en=en)

    # Memberships (y compris écoles inactives / soft-deleted)
    memberships = list(
        user.memberships.filter(is_active=True).select_related('school')
    )
    if not memberships:
        if user.is_platform_admin:
            return None  # géré côté LoginView
        return login_msg_no_affiliation(en=en)

    active_schools = [
        m.school for m in memberships
        if m.school.is_active and not getattr(m.school, 'deleted_at', None)
    ]
    if active_schools:
        # Au moins une école active : vérifier abonnement si une seule école
        # (multi-école → SelectSchool gère ; on laisse passer)
        if len(active_schools) == 1:
            school = active_schools[0]
            sub = getattr(school, 'subscription', None)
            if sub is None or sub.is_expired:
                return login_msg_subscription_expired(username, en=en)
        return None

    # Aucune école active : soft-delete prioritaire sur suspension
    if any(getattr(m.school, 'deleted_at', None) for m in memberships):
        return login_msg_school_deleted(username, en=en)
    if any(not m.school.is_active for m in memberships):
        return login_msg_school_suspended(username, en=en)
    return login_msg_no_affiliation(en=en)


def subscription_block_for_school(user, school, request=None) -> str | None:
    """Bloque si l'école choisie n'a plus d'abonnement valide."""
    if school is None:
        return None
    en = _prefers_english(request)
    username = user.get_username()
    if getattr(school, 'deleted_at', None):
        return login_msg_school_deleted(username, en=en)
    if not school.is_active:
        return login_msg_school_suspended(username, en=en)
    sub = getattr(school, 'subscription', None)
    if sub is None or sub.is_expired:
        return login_msg_subscription_expired(username, en=en)
    return None
