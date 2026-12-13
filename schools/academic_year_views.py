"""
EduCore – Années scolaires (école + catalogue)
"""
import re
from datetime import date

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsSchoolAdmin, IsSameSchool
from .academic_year import resolve_current_year
from .models import AcademicYearCatalog, SchoolAcademicYear

LABEL_RE = re.compile(r'^\d{4}-\d{4}$')


def _parse_date(value):
    if value in (None, ''):
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return False


def _year_payload(y):
    return {
        'id': y.id,
        'label': y.label,
        'start_date': y.start_date.isoformat() if y.start_date else None,
        'end_date': y.end_date.isoformat() if y.end_date else None,
        'source': y.source,
        'is_current': y.is_current,
        'is_active': y.is_active,
        'catalog_id': y.catalog_id,
    }


def _catalog_payload(c):
    return {
        'id': c.id,
        'label': c.label,
        'start_date': c.start_date.isoformat() if c.start_date else None,
        'end_date': c.end_date.isoformat() if c.end_date else None,
        'is_active': c.is_active,
    }


def sync_catalog_years_for_school(school):
    """
    Propose automatiquement les années actives du catalogue plateforme
    à l'école (sans changer l'année courante).
    """
    catalog = list(AcademicYearCatalog.objects.filter(is_active=True))
    existing = set(
        SchoolAcademicYear.objects.filter(school=school).values_list('label', flat=True)
    )
    to_create = []
    for entry in catalog:
        if entry.label in existing:
            continue
        to_create.append(
            SchoolAcademicYear(
                school=school,
                label=entry.label,
                source='platform',
                catalog=entry,
                start_date=entry.start_date,
                end_date=entry.end_date,
                is_current=False,
                is_active=True,
            )
        )
    if to_create:
        SchoolAcademicYear.objects.bulk_create(to_create, ignore_conflicts=True)
    return catalog


class SchoolAcademicYearListView(APIView):
    """Liste / crée des années pour l'école active."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsSameSchool()]

    def get(self, request):
        catalog = sync_catalog_years_for_school(request.school)
        include_inactive = request.query_params.get('include_inactive') in ('1', 'true', 'yes')
        years = SchoolAcademicYear.objects.filter(school=request.school)
        if not include_inactive:
            years = years.filter(is_active=True)
        years = years.order_by('-label')
        return Response({
            'current_year': resolve_current_year(request.school),
            'years': [_year_payload(y) for y in years],
            'catalog': [_catalog_payload(c) for c in catalog],
        })

    def post(self, request):
        """Créer une année custom ou activer une entrée catalogue."""
        label = (request.data.get('label') or '').strip()
        catalog_id = request.data.get('catalog_id')
        set_current = bool(request.data.get('is_current', False))

        catalog = None
        if catalog_id:
            try:
                catalog = AcademicYearCatalog.objects.get(pk=catalog_id, is_active=True)
            except AcademicYearCatalog.DoesNotExist:
                return Response({"error": "Entrée catalogue introuvable."}, status=404)
            label = catalog.label

        if not LABEL_RE.match(label or ''):
            return Response(
                {"error": "Libellé invalide. Format attendu : AAAA-AAAA (ex. 2026-2027)."},
                status=400,
            )

        start_date = _parse_date(request.data.get('start_date'))
        end_date = _parse_date(request.data.get('end_date'))
        if start_date is False or end_date is False:
            return Response({"error": "Dates invalides (YYYY-MM-DD)."}, status=400)

        defaults = {
            'source': 'platform' if catalog else 'school',
            'catalog': catalog,
            'start_date': (
                catalog.start_date if catalog and start_date is None else start_date
            ),
            'end_date': catalog.end_date if catalog and end_date is None else end_date,
            'is_current': set_current,
            'is_active': True,
        }

        year, created = SchoolAcademicYear.objects.get_or_create(
            school=request.school,
            label=label,
            defaults=defaults,
        )
        if not created:
            if year.is_active is False:
                year.is_active = True
            if set_current:
                year.is_current = True
            if start_date is not None:
                year.start_date = start_date
            if end_date is not None:
                year.end_date = end_date
            year.save()
        elif created and set_current:
            year.is_current = True
            year.save()
        elif created and not SchoolAcademicYear.objects.filter(
            school=request.school, is_current=True, is_active=True,
        ).exists():
            year.is_current = True
            year.save()

        return Response(_year_payload(year), status=201 if created else 200)


class SchoolAcademicYearDetailView(APIView):
    """Définir année courante, éditer dates ou désactiver."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def patch(self, request, pk):
        try:
            year = SchoolAcademicYear.objects.get(pk=pk, school=request.school)
        except SchoolAcademicYear.DoesNotExist:
            return Response({"error": "Année introuvable."}, status=404)

        if 'start_date' in request.data:
            start_date = _parse_date(request.data.get('start_date'))
            if start_date is False:
                return Response({"error": "start_date invalide."}, status=400)
            year.start_date = start_date

        if 'end_date' in request.data:
            end_date = _parse_date(request.data.get('end_date'))
            if end_date is False:
                return Response({"error": "end_date invalide."}, status=400)
            year.end_date = end_date

        if 'is_active' in request.data:
            active = bool(request.data['is_active'])
            if not active and year.is_current:
                return Response(
                    {"error": "Impossible de désactiver l'année courante. "
                              "Définissez d'abord une autre année comme courante."},
                    status=400,
                )
            year.is_active = active

        if 'is_current' in request.data:
            if request.data['is_current']:
                if not year.is_active:
                    return Response(
                        {"error": "Réactivez l'année avant de la définir comme courante."},
                        status=400,
                    )
                year.is_current = True
            elif year.is_current:
                return Response(
                    {"error": "Choisissez une autre année comme courante "
                              "plutôt que de retirer le flag courant."},
                    status=400,
                )

        year.save()
        return Response(_year_payload(year))


class SchoolAcademicYearArchiveView(APIView):
    """
    Archiver une année terminée (réversible) : marque is_archived,
    fige le snapshot (classes + élèves + totaux) pour la rubrique Archives.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request, pk):
        from students.archives import archive_year, year_summary

        try:
            year = SchoolAcademicYear.objects.get(pk=pk, school=request.school)
        except SchoolAcademicYear.DoesNotExist:
            return Response({"error": "Année introuvable."}, status=404)

        current = resolve_current_year(request.school)
        if year.is_current and year.label == current:
            return Response(
                {"error": "Impossible d'archiver l'année en cours."},
                status=400,
            )

        result = archive_year(request.school, year)
        return Response({
            **_year_payload(year),
            **result,
            'summary': year_summary(request.school, year.label),
        })
