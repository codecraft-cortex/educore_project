"""
EduCore – Journal d'audit append-only (école + plateforme).
"""
from __future__ import annotations

import logging
from typing import Any

from django.db import models

logger = logging.getLogger('educore.audit')


class AuditLog(models.Model):
    """Entrée immuable d'audit. school=null → événement plateforme."""

    actor = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    actor_username = models.CharField(max_length=150, blank=True, default='')
    school = models.ForeignKey(
        'schools.School',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        db_index=True,
    )
    action = models.CharField(max_length=64, db_index=True)
    entity_type = models.CharField(max_length=64, blank=True, default='')
    entity_id = models.CharField(max_length=64, blank=True, default='')
    summary = models.CharField(max_length=500, blank=True, default='')
    diff = models.JSONField(default=dict, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    request_id = models.CharField(max_length=64, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['school', '-created_at']),
            models.Index(fields=['action', '-created_at']),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError('AuditLog is append-only')
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError('AuditLog cannot be deleted')


def log_audit(
    *,
    action: str,
    actor=None,
    school=None,
    entity_type: str = '',
    entity_id: Any = '',
    summary: str = '',
    diff: dict | None = None,
    ip: str | None = None,
    request_id: str = '',
    request=None,
) -> AuditLog | None:
    """Écrit une entrée d'audit ; ne lève jamais vers l'appelant métier."""
    try:
        if request is not None:
            if ip is None:
                from core.security import client_ip
                ip = client_ip(request)
            if not request_id:
                request_id = getattr(request, 'id', '') or request.META.get(
                    'HTTP_X_REQUEST_ID', '',
                ) or ''
            if actor is None and getattr(request, 'user', None) is not None:
                user = request.user
                if getattr(user, 'is_authenticated', False):
                    actor = user

        username = ''
        if actor is not None:
            username = getattr(actor, 'username', '') or ''

        return AuditLog.objects.create(
            actor=actor if getattr(actor, 'pk', None) else None,
            actor_username=username,
            school=school,
            action=action,
            entity_type=entity_type or '',
            entity_id=str(entity_id) if entity_id not in (None, '') else '',
            summary=(summary or '')[:500],
            diff=diff or {},
            ip=ip,
            request_id=(request_id or '')[:64],
        )
    except Exception:
        logger.exception('Failed to write audit log action=%s', action)
        return None
