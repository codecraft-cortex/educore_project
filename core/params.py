"""
Gescole – Lecture des paramètres de requête
Les valeurs invalides sont remontées en 400 au lieu d'être ignorées ou de casser la vue.
"""
from datetime import date

from rest_framework.exceptions import ValidationError


def parse_int_param(value, default, name, minimum=1, maximum=None):
    """Convertit un paramètre en entier. Lève ValidationError (400) si invalide."""
    if value is None or value == '':
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValidationError({name: f"Doit être un entier, reçu : '{value}'."})
    if parsed < minimum:
        raise ValidationError({name: f"Doit être supérieur ou égal à {minimum}, reçu : {parsed}."})
    if maximum is not None and parsed > maximum:
        raise ValidationError({name: f"Doit être inférieur ou égal à {maximum}, reçu : {parsed}."})
    return parsed


def parse_date_param(value, name):
    """Convertit un paramètre en date ISO (YYYY-MM-DD). Lève ValidationError (400) si invalide."""
    if value is None or value == '':
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValidationError({name: f"Date invalide, format attendu YYYY-MM-DD, reçu : '{value}'."})
