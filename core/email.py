"""
Helpers e-mail transactionnels (Brevo SMTP via Django).
Les échecs d'envoi sont loggés et ne doivent pas annuler les flux métier.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger('educore')


def _from_email():
    return getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@myeducoreapp.com')


def send_transactional_email(subject, message, recipients, *, fail_silently=True):
    """
    Envoie un e-mail texte. `recipients` : str ou liste.
    Retourne True si l'envoi a été tenté avec succès, False sinon.
    """
    if isinstance(recipients, str):
        recipients = [recipients]
    recipients = [r for r in recipients if r]
    if not recipients:
        return False
    try:
        send_mail(
            subject,
            message,
            _from_email(),
            recipients,
            fail_silently=False,
        )
        return True
    except Exception:
        logger.exception('[Email] Échec envoi « %s » → %s', subject, recipients)
        if not fail_silently:
            raise
        return False


def send_school_welcome_email(*, school, user, payment_reference=None):
    """Mail de bienvenue après inscription payée (sans mot de passe)."""
    front = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    login_url = f'{front}/login'
    username = getattr(user, 'username', '') or ''
    email = getattr(user, 'email', '') or getattr(school, 'email', '')
    school_name = getattr(school, 'name', 'votre établissement')
    ref_line = (
        f"\nRéférence de paiement : {payment_reference}\n"
        if payment_reference else ''
    )
    subject = f"EduCore — Bienvenue, {school_name} est activée"
    body = (
        f"Bonjour,\n\n"
        f"Le paiement a été confirmé et l'établissement « {school_name} » "
        f"est maintenant actif sur EduCore.\n"
        f"{ref_line}\n"
        f"Identifiant de connexion : {username}\n"
        f"Connexion : {login_url}\n\n"
        f"Utilisez le mot de passe choisi lors de l'inscription.\n"
        f"Si vous l'avez oublié, utilisez « Mot de passe oublié » sur la page de connexion "
        f"— un administrateur plateforme traitera votre demande.\n\n"
        f"— L'équipe EduCore\n"
        f"https://myeducoreapp.com\n"
    )
    return send_transactional_email(subject, body, email)


def send_password_reset_request_ack(*, to_email, identifier):
    """Accusé de réception à l'utilisateur (demande reçue)."""
    if not to_email:
        return False
    subject = "EduCore — Demande de réinitialisation reçue"
    body = (
        f"Bonjour,\n\n"
        f"Nous avons bien reçu une demande de réinitialisation de mot de passe "
        f"pour l'identifiant « {identifier} ».\n\n"
        f"Si un compte correspond et dispose d'un e-mail, un lien de "
        f"réinitialisation vous a également été envoyé (valable quelques heures).\n"
        f"Sinon, un administrateur plateforme traitera votre ticket.\n\n"
        f"Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail.\n\n"
        f"— L'équipe EduCore\n"
    )
    return send_transactional_email(subject, body, to_email)


def send_password_reset_link_email(*, to_email, username, uid, token):
    """Lien self-service de réinitialisation."""
    if not to_email:
        return False
    front = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    url = f'{front}/reset-password?uid={uid}&token={token}'
    subject = "EduCore — Réinitialisez votre mot de passe"
    body = (
        f"Bonjour,\n\n"
        f"Une demande de réinitialisation a été faite pour le compte « {username} ».\n\n"
        f"Cliquez sur ce lien pour définir un nouveau mot de passe :\n{url}\n\n"
        f"Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail.\n\n"
        f"— L'équipe EduCore\n"
    )
    return send_transactional_email(subject, body, to_email)


def send_password_reset_ops_notify(*, ticket):
    """Alerte ops / superadmin : nouvelle demande."""
    ops = (getattr(settings, 'OPS_NOTIFY_EMAIL', '') or '').strip()
    if not ops:
        ops = _from_email()
    subject = f"[EduCore] Demande reset MDP — {ticket.identifier}"
    body = (
        f"Nouvelle demande de réinitialisation de mot de passe.\n\n"
        f"Identifiant saisi : {ticket.identifier}\n"
        f"Utilisateur lié : {ticket.user.username if ticket.user_id else '(aucun)'}\n"
        f"E-mail : {ticket.email or '—'}\n"
        f"Raison :\n{ticket.reason}\n\n"
        f"Self-service envoyé si e-mail connu ; sinon traiter via /superadmin/password-resets.\n"
        f"Ticket id={ticket.pk}\n"
    )
    return send_transactional_email(subject, body, ops)


def send_password_reset_done_email(*, to_email, username):
    """Confirmation après reset manuel (sans nouveau mot de passe en clair)."""
    if not to_email:
        return False
    front = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    subject = "EduCore — Mot de passe réinitialisé"
    body = (
        f"Bonjour,\n\n"
        f"Le mot de passe du compte « {username} » a été réinitialisé "
        f"par un administrateur plateforme.\n\n"
        f"Connectez-vous avec les identifiants qui vous ont été communiqués :\n"
        f"{front}/login\n\n"
        f"— L'équipe EduCore\n"
    )
    return send_transactional_email(subject, body, to_email)
