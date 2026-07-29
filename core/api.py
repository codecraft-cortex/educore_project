"""
Gescole – Utilitaires partagés pour les vues DRF.

Regroupe les motifs répétés dans les vues :
  - réponses d'erreur JSON standardisées ;
  - récupération d'un objet limité à l'école courante (multi-tenant) ;
  - ViewSet dont le queryset est automatiquement filtré par école.
"""
from rest_framework import viewsets
from rest_framework.response import Response


def error_response(message, status=400):
    """Réponse d'erreur JSON standardisée : ``{"error": message}``."""
    return Response({"error": message}, status=status)


def get_tenant_object(model, school, *, select_related=None, **filters):
    """
    Récupère un objet ``model`` limité à ``school`` (via ``for_school``).

    Renvoie l'objet correspondant ou ``None`` s'il n'existe pas, ce qui
    remplace les nombreuses méthodes ``_get`` / blocs ``try/except
    Model.DoesNotExist`` dupliqués dans les vues.

    :param select_related: itérable de relations à précharger, optionnel
    :param filters:        critères de recherche (ex. ``pk=pk``)
    """
    qs = model.objects.for_school(school)
    if select_related:
        qs = qs.select_related(*select_related)
    try:
        return qs.get(**filters)
    except model.DoesNotExist:
        return None


class SchoolScopedModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet DRF dont le queryset est automatiquement limité à l'école
    courante et qui rattache l'école lors de la création.

    Les sous-classes définissent ``model`` (et, si besoin, surchargent
    ``perform_create`` pour ajouter d'autres champs).
    """
    model = None

    def get_queryset(self):
        return self.model.objects.for_school(self.request.school)

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)
