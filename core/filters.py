"""Filtres DRF durcis (search plafonné)."""
from rest_framework import filters

from core.security import capped_search


class CappedSearchFilter(filters.SearchFilter):
    """SearchFilter avec longueur max (anti-abus / payloads longs)."""

    def get_search_terms(self, request):
        params = request.query_params.get(self.search_param, '')
        params = capped_search(params)
        params = params.replace('\x00', '')  # strip null characters
        return [term for term in params.split(' ') if term]
