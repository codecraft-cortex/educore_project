"""
Rubrique « Archives » — vues API (lecture : tout le personnel ; écriture admin).

Les données brutes restent en base : l'archive fige un arbre classes → élèves
(snapshot) qui sert de métadonnées de consultation ; les impressions passent
par les endpoints PDF existants (bulletin <pk>, tableau d'honneur <pk>) et
par le reçu de transaction.
"""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsStaffReader
from core.security import capped_search, safe_int
from students.archives import archived_years_list, year_classes_students, year_summary
from students.models import Bulletin, HonorRollAward, Note, Student


def _bulletin_payload(bulletin) -> dict:
    return {
        'id': bulletin.id,
        'periode_id': bulletin.periode_id,
        'periode_nom': bulletin.periode.nom,
        'type_periode': bulletin.periode.type_periode,
        'numero': bulletin.periode.numero,
        'moyenne': (
            float(bulletin.moyenne_generale)
            if bulletin.moyenne_generale is not None else None
        ),
        'rang': bulletin.rang,
        'effectif': bulletin.effectif_classe,
        'mention': bulletin.mention,
        'decision': bulletin.decision or '',
        'absences_justifiees': bulletin.absences_justifiees,
        'absences_injustifiees': bulletin.absences_injustifiees,
        'retards': bulletin.retards,
        'appreciation': bulletin.appreciation_generale or '',
        'signed': bool(bulletin.signe_par_id),
    }


class ArchiveYearsView(APIView):
    """Rubrique Archives : listes des années archivées + résumés."""

    permission_classes = [IsAuthenticated, IsStaffReader]

    def get(self, request):
        if not getattr(request, 'school', None):
            return Response({"error": "École introuvable pour ce compte."}, status=400)
        return Response({'years': archived_years_list(request.school)})


class ArchiveYearDetailView(APIView):
    """Arbre classes → élèves figé d'une année archivée."""

    permission_classes = [IsAuthenticated, IsStaffReader]

    def get(self, request, year):
        summary = year_summary(request.school, year)
        if summary is None:
            return Response({"error": "Année introuvable pour cette école."}, status=404)
        return Response(summary)


class ArchiveYearStudentsView(APIView):
    """
    Élèves d'une année archivée — recherche par nom / matricule et
    filtre par classe (source : snapshot de l'archive).
    """
    permission_classes = [IsAuthenticated, IsStaffReader]

    def get(self, request, year):
        search = capped_search(request.query_params.get('search')).lower()
        classe_id = request.query_params.get('classe')

        summary = year_summary(request.school, year)
        if summary is None:
            return Response({"error": "Année introuvable pour cette école."}, status=404)

        students = []
        for classe in summary['classes']:
            for st in classe['students']:
                haystack = ' '.join((st['nom'], st['prenom'], st['matricule'])).lower()
                if search and search not in haystack:
                    continue
                students.append({
                    **st,
                    'classe_id': classe['id'],
                    'classe_nom': classe['nom'],
                    'niveau_nom': classe.get('niveau_nom', ''),
                })
        if classe_id:
            cid = safe_int(classe_id, default=-1, min_val=1, max_val=None)
            students = [s for s in students if s['classe_id'] == cid]
        students.sort(key=lambda s: (s['nom'], s['prenom']))
        return Response({'year': year, 'count': len(students), 'results': students})


class ArchiveStudentDossierView(APIView):
    """
    Dossier scolaire d'un élève pour une année archivée :
    bulletins (consultation + impression via /api/students/bulletins/<pk>/download/),
    tableaux d'honneur (PDF via /api/students/honor-roll/<pk>/download/),
    notes par période, paiements (reçus via /api/finances/transactions/<id>/recu/).
    """
    permission_classes = [IsAuthenticated, IsStaffReader]

    def get(self, request, year, student_id):
        from django.db.models import Sum

        from finances.models import Transaction
        from students.models import PeriodeEvaluation

        summary = year_summary(request.school, year)
        if summary is None:
            return Response({"error": "Année introuvable pour cette école."}, status=404)

        try:
            student = Student.objects.for_school(request.school).get(pk=student_id)
        except Student.DoesNotExist:
            return Response({"error": "Élève introuvable."}, status=404)

        periodes = list(
            PeriodeEvaluation.objects.for_school(request.school)
            .filter(annee_scolaire=year)
            .order_by('type_periode', 'numero')
        )
        periode_ids = [p.id for p in periodes]
        if not periode_ids:
            return Response(
                {"error": "Aucune période d'évaluation pour cette année."},
                status=404,
            )

        bulletin_rows = list(
            Bulletin.objects.for_school(request.school)
            .filter(student=student, periode_id__in=periode_ids)
            .select_related('periode')
            .order_by('periode__type_periode', 'periode__numero')
        )
        bulletins_payload = [_bulletin_payload(b) for b in bulletin_rows]

        note_periodes = set(
            Note.objects.for_school(request.school)
            .filter(student=student, periode_id__in=periode_ids)
            .values_list('periode_id', flat=True)
        )
        active_periode_ids = {
            b.periode_id for b in bulletin_rows
        } | note_periodes
        active_periodes = [p for p in periodes if p.id in active_periode_ids]

        notes_payload = []
        for periode in active_periodes:
            rows = list(
                Note.objects.for_school(request.school)
                .filter(student=student, periode=periode)
                .select_related('matiere')
            )
            notes_payload.append({
                'periode_id': periode.id,
                'periode_nom': periode.nom,
                'matieres': [
                    {
                        'matiere': r.matiere.nom,
                        'note': float(r.note),
                        'note_max': float(r.note_max),
                        'note_20': float(r.note_sur_20),
                        'appreciation': r.appreciation or '',
                    }
                    for r in rows
                ],
            })

        honor_awards = list(
            HonorRollAward.objects.for_school(request.school)
            .filter(student=student, periode_id__in=periode_ids)
            .select_related('periode')
            .order_by('periode__numero')
        )
        honor_payload = [
            {
                'id': a.id,
                'periode_nom': a.periode.nom,
                'reason': a.reason or '',
                'criterion': a.criterion or '',
            }
            for a in honor_awards
        ]

        txs = (
            Transaction.objects.for_school(request.school)
            .filter(
                student=student, academic_year=year,
                status='confirmed', tx_type=Transaction.TX_TYPE_PAYMENT,
            )
            .select_related('fee_type')
            .order_by('created_at')
        )
        payments_payload = [
            {
                'id': t.id,
                'receipt_number': t.receipt_number,
                'fee_type': t.fee_type.name if t.fee_type_id else '',
                'amount': float(t.amount),
                'payment_method': t.payment_method,
                'created_at': t.created_at.isoformat(),
            }
            for t in txs
        ]
        payments_total = float(txs.aggregate(t=Sum('amount'))['t'] or 0)

        classe_noms = [
            c['nom']
            for c in summary['classes']
            if any(gr['id'] == student.id for gr in c['students'])
        ]
        return Response({
            'year': year,
            'student': {
                'id': student.id,
                'matricule': student.matricule,
                'nom': student.nom,
                'prenom': student.prenom,
                'sexe': student.sexe,
                'nom_complet': student.nom_complet,
            },
            'classe_nom': ' / '.join(classe_noms) or '—',
            'bulletins': bulletins_payload,
            'notes': notes_payload,
            'honor_awards': honor_payload,
            'payments': payments_payload,
            'payments_total': payments_total,
        })
