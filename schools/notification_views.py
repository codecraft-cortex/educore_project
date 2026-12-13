"""
EduCore – Notifications in-app école (liste + marquer comme lu + composer)
"""
from django.db.models import Q
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsSameSchool, IsSchoolAdmin
from .models import SchoolNotification


def _active_qs(school):
    now = timezone.now()
    return SchoolNotification.objects.filter(
        school=school,
    ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))


def _serialize(n):
    return {
        'id': n.id,
        'code': n.code,
        'type': n.type,
        'title': n.title,
        'message': n.message,
        'priority': n.priority,
        'is_read': n.is_read,
        'created_at': n.created_at.isoformat(),
        'expires_at': n.expires_at.isoformat() if n.expires_at else None,
        'source': 'notification',
    }


class SchoolNotificationListView(APIView):
    """GET : notifications ; POST : composer (admin école)."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsSameSchool(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsSameSchool()]

    def get(self, request):
        qs = _active_qs(request.school)
        unread_only = request.query_params.get('unread')
        if unread_only is not None and unread_only.lower() == 'true':
            qs = qs.filter(is_read=False)
        qs = qs.order_by('priority', '-created_at')[:50]
        return Response([_serialize(n) for n in qs])

    def post(self, request):
        title = (request.data.get('title') or '').strip()
        message = (request.data.get('message') or '').strip()
        ntype = (request.data.get('type') or 'info').strip()
        code = (request.data.get('code') or 'SCHOOL_NOTICE').strip()[:64]
        try:
            priority = int(request.data.get('priority') or 5)
        except (TypeError, ValueError):
            priority = 5

        if not title or not message:
            return Response({"error": "title et message sont requis."}, status=400)
        valid_types = {c[0] for c in SchoolNotification.TYPE_CHOICES}
        if ntype not in valid_types:
            return Response({"error": "type invalide (info, warning, danger)."}, status=400)

        obj = SchoolNotification.objects.create(
            school=request.school,
            code=code or 'SCHOOL_NOTICE',
            type=ntype,
            title=title[:200],
            message=message,
            priority=max(1, min(priority, 10)),
            created_by=request.user,
        )
        return Response(_serialize(obj), status=201)


class SchoolNotificationDetailView(APIView):
    """PATCH : marquer une notification comme lue."""
    permission_classes = [IsAuthenticated, IsSameSchool]

    def _get(self, pk, school):
        try:
            return _active_qs(school).get(pk=pk)
        except SchoolNotification.DoesNotExist:
            return None

    def patch(self, request, pk):
        obj = self._get(pk, request.school)
        if not obj:
            return Response({"error": "Notification introuvable."}, status=404)
        # « is_read » absent ⇒ on considère « marquer comme lu » (rétrocompat.),
        # mais la valeur false est honorée pour le « marquer comme non lu ».
        if 'is_read' in request.data:
            obj.is_read = bool(request.data.get('is_read'))
        else:
            obj.is_read = True
        obj.save(update_fields=['is_read'])
        return Response(_serialize(obj))


class SchoolNotificationMarkAllReadView(APIView):
    """POST : marquer toutes les notifications non lues comme lues."""
    permission_classes = [IsAuthenticated, IsSameSchool]

    def post(self, request):
        updated = (
            _active_qs(request.school)
            .filter(is_read=False)
            .update(is_read=True)
        )
        return Response({"message": f"{updated} notification(s) marquée(s) comme lue(s).", "updated": updated})
