"""API journal d'audit — école (admin) et plateforme (superadmin)."""
from django.db.models import Q
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import AuditLog
from core.permissions import IsSchoolAdmin, _is_platform_admin, active_role


class SchoolAuditLogListView(APIView):
    """Liste les événements d'audit de l'école courante (admin only) avec filtres et stats."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        school = request.school
        qs = AuditLog.objects.filter(school=school).select_related(
            'actor', 'school',
        )

        action = (request.query_params.get('action') or '').strip()
        category = (request.query_params.get('category') or '').strip()
        search = (request.query_params.get('search') or '').strip()

        if action:
            qs = qs.filter(action=action)
        elif category == 'logins':
            qs = qs.filter(action__in=['user_login', 'sa_impersonation', 'user_logout'])
        elif category == 'finances':
            qs = qs.filter(
                Q(action__startswith='transaction_') |
                Q(action__in=['cancel_transaction_receipt', 'payment_created', 'reversal_created'])
            )
        elif category == 'security':
            qs = qs.filter(
                Q(action__in=[
                    'user_login', 'password_change', 'sensitive_action_confirmed',
                    'sensitive_action_failed_password', 'user_created', 'user_deleted',
                    'user_updated', 'school_backup_created', 'school_backup_restored'
                ]) | Q(action__startswith='sensitive_')
            )
        elif category == 'academic':
            qs = qs.filter(action__in=['grades_saved', 'bulletin_generated', 'honor_roll_generated'])

        if search:
            qs = qs.filter(
                Q(actor_username__icontains=search) |
                Q(summary__icontains=search) |
                Q(entity_id__icontains=search) |
                Q(ip__icontains=search)
            )

        limit = min(int(request.query_params.get('limit', 200)), 500)
        logs = list(qs[:limit])

        # Statistiques rapides sur l'école
        today = timezone.now().date()
        base_school_qs = AuditLog.objects.filter(school=school)
        stats = {
            'total_events': base_school_qs.count(),
            'today_events': base_school_qs.filter(created_at__date=today).count(),
            'login_events': base_school_qs.filter(action__in=['user_login', 'sa_impersonation']).count(),
            'finance_events': base_school_qs.filter(
                Q(action__startswith='transaction_') | Q(action__in=['cancel_transaction_receipt'])
            ).count(),
        }

        return Response({
            'stats': stats,
            'results': [_serialize(e) for e in logs],
        })


class PlatformAuditLogListView(APIView):
    """Journal global + filtre école optionnel (superadmin)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({'error': 'Réservé au superadmin.'}, status=403)
        qs = AuditLog.objects.all().select_related('actor', 'school')
        school_id = request.query_params.get('school_id')
        if school_id:
            qs = qs.filter(school_id=school_id)
        action = (request.query_params.get('action') or '').strip()
        if action:
            qs = qs.filter(action=action)
        qs = qs[:300]
        return Response({'results': [_serialize(e) for e in qs]})


def _serialize(e: AuditLog) -> dict:
    actor_name = ''
    actor_role = ''
    if e.actor_id and e.actor:
        actor_name = e.actor.get_full_name() or e.actor.username
        actor_role = getattr(e.actor, 'role', '')
    return {
        'id': e.id,
        'action': e.action,
        'actor_username': e.actor_username or (
            e.actor.username if e.actor_id else ''
        ),
        'actor_name': actor_name,
        'actor_role': actor_role,
        'school_id': e.school_id,
        'school_name': e.school.name if e.school_id else None,
        'entity_type': e.entity_type,
        'entity_id': e.entity_id,
        'summary': e.summary,
        'diff': e.diff,
        'ip': e.ip,
        'created_at': e.created_at.isoformat() if e.created_at else None,
    }
