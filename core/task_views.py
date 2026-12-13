"""Statut des tâches Celery."""
import logging

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsStaffReader

logger = logging.getLogger('educore')


class TaskStatusView(APIView):
    permission_classes = [IsAuthenticated, IsStaffReader]

    def get(self, request, task_id):
        try:
            from celery.result import AsyncResult
            from edupro.celery import app
            result = AsyncResult(task_id, app=app)
            payload = {
                'task_id': task_id,
                'state': result.state,
                'ready': result.ready(),
            }
            if result.successful():
                res_data = result.result
                # Vérifier l'isolation tenant si le résultat porte un school_id
                if isinstance(res_data, dict) and 'school_id' in res_data:
                    if res_data['school_id'] != getattr(request.school, 'id', None):
                        return Response({'error': 'Tâche introuvable.'}, status=404)
                payload['result'] = res_data
            elif result.failed():
                logger.warning('Celery task %s failed: %s', task_id, result.result)
                payload['error'] = 'La tâche en arrière-plan a échoué.'
            return Response(payload)
        except Exception as exc:
            logger.warning('TaskStatusView error for %s: %s', task_id, exc)
            return Response(
                {
                    'task_id': task_id,
                    'state': 'UNAVAILABLE',
                    'ready': False,
                    'error': 'Service de tâches temporairement indisponible.',
                },
                status=503,
            )
