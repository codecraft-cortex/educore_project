"""
Gescole – Vues (Views) RH
"""
from rest_framework import filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import IsAuthenticated
from core.api import SchoolScopedModelViewSet
from core.permissions import IsSchoolAdmin, IsAccountant
from .models import Personnel, Contrat, AbsencePersonnel, FichePaie
from .serializers import (
    PersonnelSerializer, PersonnelListSerializer,
    ContratSerializer, AbsencePersonnelSerializer,
    FichePaieSerializer
)
from rest_framework.response import Response
from rest_framework.decorators import action


class PersonnelViewSet(SchoolScopedModelViewSet):
    """
    CRUD pour le personnel.
    """
    model = Personnel
    permission_classes = [IsAuthenticated, IsSchoolAdmin]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'prenom', 'matricule', 'poste']
    filterset_fields = ['type_personnel', 'statut', 'is_active']
    ordering_fields = ['nom', 'date_embauche']
    ordering = ['nom']

    def get_serializer_class(self):
        if self.action == 'list':
            return PersonnelListSerializer
        return PersonnelSerializer


class ContratViewSet(SchoolScopedModelViewSet):
    """
    CRUD pour les contrats.
    """
    model = Contrat
    permission_classes = [IsAuthenticated, IsSchoolAdmin]
    serializer_class = ContratSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['type_contrat', 'statut', 'personnel']
    ordering_fields = ['date_debut']
    ordering = ['-date_debut']


class AbsencePersonnelViewSet(SchoolScopedModelViewSet):
    """
    CRUD pour les absences du personnel.
    """
    model = AbsencePersonnel
    permission_classes = [IsAuthenticated, IsSchoolAdmin]
    serializer_class = AbsencePersonnelSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['type_absence', 'statut', 'personnel']
    ordering_fields = ['date_debut']
    ordering = ['-date_debut']

    @action(detail=True, methods=['post'])
    def approuver(self, request, pk=None):
        """Action personnalisée pour approuver une absence."""
        absence = self.get_object()
        absence.statut = 'approuvee'
        absence.approuve_par = request.user
        absence.save()
        return Response({'status': 'Absence approuvée', 'approuve_par': request.user.nom_complet})

    @action(detail=True, methods=['post'])
    def refuser(self, request, pk=None):
        """Action personnalisée pour refuser une absence."""
        absence = self.get_object()
        absence.statut = 'refusee'
        absence.save()
        return Response({'status': 'Absence refusée'})


class FichePaieViewSet(SchoolScopedModelViewSet):
    """
    CRUD pour les fiches de paie.
    """
    model = FichePaie
    permission_classes = [IsAuthenticated, IsAccountant]
    serializer_class = FichePaieSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['mois', 'annee', 'is_paid', 'personnel']
    ordering_fields = ['annee', 'mois']
    ordering = ['-annee', '-mois']

    @action(detail=True, methods=['post'])
    def marquer_payee(self, request, pk=None):
        """Action personnalisée pour marquer une fiche de paie comme payée."""
        fiche = self.get_object()
        fiche.is_paid = True
        
        # Enregistrer le mode de paiement si fourni
        payment_method = request.data.get('payment_method')
        if payment_method:
             fiche.payment_method = payment_method
             
        from django.utils import timezone
        fiche.paid_at = timezone.now()
        fiche.save()
        return Response({'status': 'Fiche de paie marquée comme payée'})
