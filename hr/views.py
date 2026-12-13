"""
EduCore – Vues (Views) RH
"""
from decimal import Decimal, InvalidOperation

from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.filters import CappedSearchFilter
from core.permissions import (
    IsSchoolAdmin,
    IsAccountant,
    AdminWriteAccountantReadMixin,
    IsTeacherOrAbove,
    active_role,
)
from .models import Personnel, Contrat, AbsencePersonnel, FichePaie, HeureEnseignee
from .serializers import (
    PersonnelSerializer, PersonnelListSerializer,
    ContratSerializer, AbsencePersonnelSerializer,
    FichePaieSerializer, HeureEnseigneeSerializer,
)
from .payroll import (
    adjust_heure,
    confirm_heures,
    generate_heures_from_edt,
    generate_paie_for_school,
)


class PersonnelViewSet(AdminWriteAccountantReadMixin, viewsets.ModelViewSet):
    """
    CRUD pour le personnel.
    Lecture : comptable+ ; écriture : admin.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdmin]
    filter_backends = [DjangoFilterBackend, CappedSearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'prenom', 'matricule', 'poste']
    filterset_fields = ['type_personnel', 'statut', 'is_active']
    ordering_fields = ['nom', 'date_embauche', 'prenom', 'created_at']
    ordering = ['nom']

    def get_queryset(self):
        school = self.request.school
        if school and self.action == 'list':
            from .services import sync_school_personnel
            sync_school_personnel(school)
        return Personnel.objects.for_school(school)

    def get_serializer_class(self):
        if self.action == 'list':
            return PersonnelListSerializer
        return PersonnelSerializer

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)


class ContratViewSet(AdminWriteAccountantReadMixin, viewsets.ModelViewSet):
    """
    CRUD pour les contrats.
    Lecture : comptable+ ; écriture : admin.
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


class AbsencePersonnelViewSet(AdminWriteAccountantReadMixin, viewsets.ModelViewSet):
    """
    CRUD pour les absences du personnel.
    Lecture : comptable+ ; écriture : admin.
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


class FichePaieViewSet(AdminWriteAccountantReadMixin, viewsets.ModelViewSet):
    """
    Fiches de paie — lecture comptable ; écriture admin.
    """
    serializer_class = FichePaieSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['mois', 'annee', 'is_paid', 'personnel']
    ordering_fields = ['annee', 'mois']
    ordering = ['-annee', '-mois']

    def get_queryset(self):
        return FichePaie.objects.for_school(self.request.school).prefetch_related(
            'lignes_horaires', 'lignes_horaires__matiere', 'lignes_horaires__classe',
        )

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)

    @action(detail=True, methods=['post'])
    def marquer_payee(self, request, pk=None):
        """Action personnalisée pour marquer une fiche de paie comme payée."""
        fiche = self.get_object()
        fiche.is_paid = True
        payment_method = request.data.get('payment_method')
        if payment_method:
            fiche.payment_method = payment_method
        from django.utils import timezone
        fiche.paid_at = timezone.now()
        fiche.save()
        return Response({'status': 'Fiche de paie marquée comme payée'})

    @action(detail=True, methods=['get'], url_path='receipt')
    def receipt(self, request, pk=None):
        """Télécharge le reçu PDF (signatures) d'une fiche payée."""
        from django.http import HttpResponse
        from hr.payslip_receipt import generate_payslip_receipt_pdf

        fiche = self.get_object()
        if not fiche.is_paid:
            return Response(
                {'error': 'Marquez d’abord la fiche comme payée pour télécharger le reçu.'},
                status=400,
            )
        pdf = generate_payslip_receipt_pdf(fiche)
        name = getattr(fiche.personnel, 'nom', 'personnel') or 'personnel'
        filename = f"recu_paie_{name}_{fiche.mois:02d}_{fiche.annee}.pdf".replace(' ', '_')
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @action(detail=False, methods=['post'], url_path='generer')
    def generer(self, request):
        """Génère les fiches mixtes du mois (fixe + horaire selon chaque contrat)."""
        if active_role(request) != 'admin':
            return Response({'error': 'Réservé à l\'administrateur.'}, status=403)
        try:
            mois = int(request.data.get('mois'))
            annee = int(request.data.get('annee'))
        except (TypeError, ValueError):
            return Response({'error': 'mois et annee sont requis.'}, status=400)
        personnel_ids = request.data.get('personnel_ids')
        try:
            result = generate_paie_for_school(
                request.school, mois, annee, personnel_ids=personnel_ids,
            )
        except ValueError as exc:
            return Response({'error': str(exc)}, status=400)
        return Response(result, status=201)


class HeureEnseigneeViewSet(viewsets.ModelViewSet):
    """
    Heures enseignées : génération EDT, confirmation enseignant, ajustement admin.
    """
    serializer_class = HeureEnseigneeSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['statut', 'enseignant', 'matiere', 'source', 'date']
    ordering_fields = ['date', 'heure_debut']
    ordering = ['-date', 'heure_debut']
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_permissions(self):
        if self.action in ('generer_edt', 'destroy'):
            return [IsAuthenticated(), IsSchoolAdmin()]
        if self.action in ('create', 'partial_update', 'update'):
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsTeacherOrAbove()]

    def get_queryset(self):
        qs = HeureEnseignee.objects.for_school(self.request.school).select_related(
            'matiere', 'matiere__classe', 'enseignant', 'confirme_par',
        )
        role = active_role(self.request)
        if role == 'teacher':
            qs = qs.filter(enseignant=self.request.user)
        # Filtres mois/année optionnels
        from core.security import safe_int
        mois = self.request.query_params.get('mois')
        annee = self.request.query_params.get('annee')
        if mois:
            qs = qs.filter(date__month=safe_int(mois, default=1, min_val=1, max_val=12))
        if annee:
            qs = qs.filter(date__year=safe_int(annee, default=2026, min_val=2000, max_val=2100))
        return qs

    def perform_create(self, serializer):
        serializer.save(school=self.request.school)

    @action(detail=False, methods=['post'], url_path='generer-edt')
    def generer_edt(self, request):
        try:
            mois = int(request.data.get('mois'))
            annee = int(request.data.get('annee'))
        except (TypeError, ValueError):
            return Response({'error': 'mois et annee sont requis.'}, status=400)
        # Mois passé : l'EDT est archivé — régénération impossible, mais les
        # heures déjà comptabilisées restent consultables / ajustables.
        today = timezone.localdate()
        if (annee, mois) < (today.year, today.month):
            return Response(
                {'error': (
                    f"Le mois {mois:02d}/{annee} est archivé : la génération "
                    "des heures depuis l'emploi du temps n'est possible que "
                    "pour le mois en cours. Les heures déjà comptabilisées "
                    "restent consultables et ajustables."
                )},
                status=400,
            )
        try:
            result = generate_heures_from_edt(request.school, mois, annee)
        except ValueError as exc:
            return Response({'error': str(exc)}, status=400)
        return Response(result, status=201)

    @action(detail=False, methods=['post'], url_path='confirmer')
    def confirmer(self, request):
        ids = request.data.get('ids') or []
        if not isinstance(ids, list) or not ids:
            return Response({'error': 'ids (liste) est requis.'}, status=400)
        try:
            ids = [int(i) for i in ids]
        except (TypeError, ValueError):
            return Response({'error': 'ids invalides.'}, status=400)
        as_admin = active_role(request) == 'admin'
        count = confirm_heures(
            request.school, ids, request.user, as_admin=as_admin,
        )
        return Response({'confirmed': count})

    def partial_update(self, request, *args, **kwargs):
        heure = self.get_object()
        data = request.data
        debut = data.get('heure_debut')
        fin = data.get('heure_fin')
        duree = data.get('duree_heures')
        notes = data.get('notes')
        statut = data.get('statut')

        if statut == HeureEnseignee.STATUT_ANNULEE:
            heure.statut = HeureEnseignee.STATUT_ANNULEE
            if notes is not None:
                heure.notes = notes
            heure.save()
            return Response(HeureEnseigneeSerializer(heure).data)

        parsed_duree = None
        if duree is not None:
            try:
                parsed_duree = Decimal(str(duree))
            except (InvalidOperation, TypeError, ValueError):
                return Response({'error': 'duree_heures invalide.'}, status=400)

        from datetime import time as time_cls

        def _parse_time(val):
            if val is None:
                return None
            if isinstance(val, time_cls):
                return val
            parts = str(val).split(':')
            return time_cls(int(parts[0]), int(parts[1]))

        try:
            heure = adjust_heure(
                heure,
                heure_debut=_parse_time(debut),
                heure_fin=_parse_time(fin),
                duree=parsed_duree,
                notes=notes,
            )
        except Exception as exc:
            return Response({'error': str(exc)}, status=400)
        return Response(HeureEnseigneeSerializer(heure).data)
