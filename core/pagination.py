"""
Gescole – Utilitaires de pagination
"""


def parse_positive_int(value, default, maximum=None):
    """Convertit un paramètre de requête en entier positif borné."""
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    if parsed < 1:
        return default
    if maximum is not None:
        return min(parsed, maximum)
    return parsed
