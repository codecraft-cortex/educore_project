"""
EduCore – Vues (Views) RH
"""
from rest_framework import generics, filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsSchoolAdmin, IsAccountant
from .models import Personnel, Contrat, AbsencePersonnel, FichePaie
from .serializers import (
    PersonnelSerializer, PersonnelListSerializer,
    ContratSerializer, AbsencePersonnelSerializer,
    FichePaieSerializer
)
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework import viewsets


class PersonnelViewSet(viewsets.ModelViewSet):
    """
    CRUD pour le personnel.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdmin]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'prenom', 'matricule', 'poste']
    filterset_fields = ['type_personnel', 'statut', 'is_active']
    ordering_fields = ['nom', 'date_embauche']
    ordering = ['nom']

    def get_queryset(self):
        return Personnel.objects.for_school(self.request.school)

    def get_serializer_class(self):
        if self.action == 'list':
            return PersonnelListSerializer
        return PersonnelSerializer

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)


class ContratViewSet(viewsets.ModelViewSet):
    """
    CRUD pour les contrats.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdmin]
    serializer_class = ContratSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['type_contrat', 'statut', 'personnel']
    ordering_fields = ['date_debut']
    ordering = ['-date_debut']

    def get_queryset(self):
        return Contrat.objects.for_school(self.request.school)

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)


class AbsencePersonnelViewSet(viewsets.ModelViewSet):
    """
    CRUD pour les absences du personnel.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdmin]
    serializer_class = AbsencePersonnelSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['type_absence', 'statut', 'personnel']
    ordering_fields = ['date_debut']
    ordering = ['-date_debut']

    def get_queryset(self):
        return AbsencePersonnel.objects.for_school(self.request.school)

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)

    @action(detail=True, methods=['post'])
    def approuver(self, request, pk=None):
        """Action personnalisée pour approuver une absence."""
        absence = self.get_object()
        absence.statut = 'approuvee'
        absence.approuve_par = request.user
        absence.save()
        approuve_par_nom = request.user.get_full_name() or request.user.username
        return Response({'status': 'Absence approuvée', 'approuve_par': approuve_par_nom})

    @action(detail=True, methods=['post'])
    def refuser(self, request, pk=None):
        """Action personnalisée pour refuser une absence."""
        absence = self.get_object()
        absence.statut = 'refusee'
        absence.save()
        return Response({'status': 'Absence refusée'})


class FichePaieViewSet(viewsets.ModelViewSet):
    """
    CRUD pour les fiches de paie.
    """
    permission_classes = [IsAuthenticated, IsAccountant]
    serializer_class = FichePaieSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['mois', 'annee', 'is_paid', 'personnel']
    ordering_fields = ['annee', 'mois']
    ordering = ['-annee', '-mois']

    def get_queryset(self):
        return FichePaie.objects.for_school(self.request.school)

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)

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
