from django.db import connection
from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from core.permissions import IsSchoolAdmin


class HealthCheckView(APIView):
    """Public liveness/readiness probe for uptime monitors (UptimeRobot, etc.)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        checks = {'database': self._check_database()}
        healthy = all(v == 'ok' for v in checks.values())
        payload = {
            'status': 'ok' if healthy else 'degraded',
            'service': 'EduCore API',
            'time': timezone.now().isoformat(),
            'checks': checks,
        }
        return Response(payload, status=200 if healthy else 503)

    @staticmethod
    def _check_database():
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
            return 'ok'
        except Exception:
            return 'error'


class VerifyAdminPasswordView(APIView):
    """Vérifie le mot de passe de l'administrateur avant une action critique/irréversible."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        password = (request.data.get('password') or '').strip()
        action_name = (request.data.get('action') or 'Action sensible').strip()
        entity_type = (request.data.get('entity_type') or '').strip()
        entity_id = (request.data.get('entity_id') or '').strip()

        if not password:
            return Response(
                {"valid": False, "error": "Le mot de passe administrateur est requis."},
                status=400,
            )

        if not request.user.check_password(password):
            from core.audit import log_audit
            log_audit(
                action='sensitive_action_failed_password',
                actor=request.user,
                school=getattr(request, 'school', None),
                entity_type=entity_type,
                entity_id=entity_id,
                summary=f"Échec de confirmation mot de passe admin pour : {action_name}",
                request=request,
            )
            return Response(
                {"valid": False, "error": "Mot de passe administrateur incorrect."},
                status=403,
            )

        from core.audit import log_audit
        log_audit(
            action='sensitive_action_confirmed',
            actor=request.user,
            school=getattr(request, 'school', None),
            entity_type=entity_type,
            entity_id=entity_id,
            summary=f"Confirmation mot de passe admin validée pour : {action_name}",
            request=request,
        )
        return Response({"valid": True, "message": "Mot de passe administrateur validé avec succès."})
