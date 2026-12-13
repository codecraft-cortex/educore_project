"""
Clés & invalidation du cache Redis des dashboards financiers.

Principe : chaque école possède un numéro de version compteur. Les agrégats
coûteux (créances, encaissements, répartition par type de frais) sont cachés
sous une clé contenant la version. Un paiement (création / annulation) ou un
changement de grille de frais incrémente la version → les clés précédentes
deviennent inutilisées (les TTL servent de filet).
"""
from django.core.cache import cache

# Agrégats financiers : TTL de sécurité si aucune invalidation explicite
FIN_TTL_SECONDS = 900


def _ver_key(school_id) -> str:
    return f'dashfin:ver:{school_id}'


def dash_fin_version(school_id) -> int:
    try:
        return int(cache.get(_ver_key(school_id)) or 0)
    except (TypeError, ValueError):
        return 0


def bump_school_dashboards(school_id) -> int:
    """
    Invalide tous les agrégats financiers en cache pour une école.
    Incrément atomique — sûr depuis des requêtes concurrentes.
    Retourne la nouvelle version.
    """
    try:
        return cache.incr(_ver_key(school_id))
    except ValueError:
        cache.set(_ver_key(school_id), 1, None)
        return 1


def fin_cache_key(school_id, bucket) -> str:
    return (
        f'dashfin:{school_id}:v{dash_fin_version(school_id)}:{bucket}'
    )
