"""
Sync des sauvegardes d'école vers un stockage externe chiffré.

Chaîne : build payload → JSON → chiffré Fernet → ZIP (identique au backup
local schools.school_backup.create_school_backup) → upload :

- S3 (boto3 soft-import) : SCHOOL_BACKUP_S3_BUCKET (+ SCHOOL_BACKUP_S3_PREFIX,
  SCHOOL_BACKUP_S3_ENDPOINT optionnels, credentials via la chaîne boto3).
- HTTP fallback : PUT SCHOOL_BACKUP_SYNC_URL avec Bearer SCHOOL_BACKUP_SYNC_TOKEN.

Clé de chiffrement : SCHOOL_BACKUP_SYNC_KEY (Fernet base64) si définie,
sinon dérivée de SECRET_KEY — même format que les backups locaux (le restore
existant déchiffre les fichiers .enc).
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import urllib.request
import zipfile
from io import BytesIO

from django.conf import settings
from django.utils import timezone as dj_tz

logger = logging.getLogger('educore')


def _sync_fernet():
    from cryptography.fernet import Fernet

    import os
    key = (
        getattr(settings, 'SCHOOL_BACKUP_SYNC_KEY', '')
        or os.getenv('SCHOOL_BACKUP_SYNC_KEY', '')
    )
    if key:
        return Fernet(key.encode('utf-8'))
    # Fallback : dérivée SHA-256 de SECRET_KEY (identique au backup local)
    raw = hashlib.sha256(settings.SECRET_KEY.encode('utf-8')).digest()
    return Fernet(base64.urlsafe_b64encode(raw))


def build_backup_bytes(school, *, created_by=None) -> tuple[bytes, str]:
    """ZIP chiffré en mémoire (même format que les backups locaux)."""
    from schools.school_backup import build_school_export_payload

    payload = build_school_export_payload(school)
    raw_json = json.dumps(payload, ensure_ascii=False, default=str).encode('utf-8')
    encrypted = _sync_fernet().encrypt(raw_json)

    stamp = dj_tz.now().strftime('%Y%m%d_%H%M%S')
    filename = f'backup_{school.id}_{stamp}.zip.enc'
    buf = BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('payload.enc', encrypted)
        zf.writestr(
            'meta.json',
            json.dumps({
                'school_id': school.id,
                'school_name': school.name,
                'created_at': stamp,
                'dest': 'external_sync',
                'created_by': getattr(created_by, 'username', '') or '',
                'sha256': hashlib.sha256(encrypted).hexdigest(),
            }),
        )
    return buf.getvalue(), filename


def s3_client():
    """boto3 soft-import : None si absent → fallback HTTP."""
    try:
        import boto3
    except ImportError:
        return None
    import os

    kwargs = {}
    endpoint = os.getenv('SCHOOL_BACKUP_S3_ENDPOINT', '')
    if endpoint:
        kwargs['endpoint_url'] = endpoint
    access = os.getenv('SCHOOL_BACKUP_S3_ACCESS_KEY', '')
    secret = os.getenv('SCHOOL_BACKUP_S3_SECRET_KEY', '')
    if access and secret:
        kwargs['aws_access_key_id'] = access
        kwargs['aws_secret_access_key'] = secret
    return boto3.client('s3', **kwargs)


def _s3_key(filename: str) -> str:
    import os

    prefix = os.getenv('SCHOOL_BACKUP_S3_PREFIX', 'educore-backups').strip('/')
    return f'{prefix}/{filename}' if prefix else filename


def upload_backup_s3(data: bytes, filename: str) -> dict:
    client = s3_client()
    if client is None:
        return {'ok': False, 'dest': 's3', 'error': 'boto3 non installé'}
    import os

    bucket = os.getenv('SCHOOL_BACKUP_S3_BUCKET', '')
    if not bucket:
        return {'ok': False, 'dest': 's3', 'error': 'SCHOOL_BACKUP_S3_BUCKET non défini'}
    key = _s3_key(filename)
    client.put_object(Bucket=bucket, Key=key, Body=data)
    return {'ok': True, 'dest': 's3', 'bucket': bucket, 'key': key, 'size': len(data)}


def upload_backup_http(data: bytes, filename: str, school_id=None) -> dict:
    import os

    url = os.getenv('SCHOOL_BACKUP_SYNC_URL', '').strip()
    token = os.getenv('SCHOOL_BACKUP_SYNC_TOKEN', '').strip()
    if not url:
        return {'ok': False, 'dest': 'http', 'error': 'SCHOOL_BACKUP_SYNC_URL non défini'}
    headers = {
        'Content-Type': 'application/octet-stream',
        'X-Backup-School': str(school_id or 0),
    }
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(
        url.rstrip('/') + '/' + filename.rsplit('/', 1)[-1],
        data=data, method='PUT', headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return {'ok': True, 'dest': 'http', 'status': resp.status, 'size': len(data)}
    except Exception as exc:
        return {'ok': False, 'dest': 'http', 'error': str(exc)[:200]}


def sync_school_backup(school, *, created_by=None) -> dict:
    """
    Crée le backup chiffré et le pousse vers :
      1. S3 si SCHOOL_BACKUP_S3_BUCKET est configuré ;
      2. HTTP PUT (SCHOOL_BACKUP_SYNC_URL) sinon.
    Journalise le résultat en base (BackupSyncLog).
    """
    from .models import BackupSyncLog

    data, filename = build_backup_bytes(school, created_by=created_by)
    filename_clean = filename.rsplit('/', 1)[-1]

    import os
    if os.getenv('SCHOOL_BACKUP_S3_BUCKET', ''):
        result = upload_backup_s3(data, filename_clean)
    else:
        result = upload_backup_http(data, filename_clean, school_id=school.pk)

    if result.get('ok'):
        detail = (
            "{}/{}".format(result.get('bucket', ''), result.get('key', ''))
            if result.get('dest') == 's3'
            else f"HTTP {result.get('status', '')}"
        )
    else:
        detail = result.get('error', 'échec')
    BackupSyncLog.objects.create(
        school=school,
        filename=filename_clean,
        dest=result.get('dest', 'unknown'),
        status='success' if result.get('ok') else 'error',
        detail=detail[:500],
        size=len(data),
    )
    if not result.get('ok'):
        logger.warning("[BackupSync] %s: échec %s (%s)",
                       school.subdomain, result.get('dest'), result.get('error'))
    return {**result, 'filename': filename_clean, 'size': len(data), 'school_id': school.id}


def run_backup_sync(schools=None) -> list[dict]:
    """Sync en lot (management command / cron). Retourne les résultats."""
    from .models import School

    qs = schools if schools is not None else (
        School.objects.filter(is_active=True) if hasattr(School, 'is_active')
        else School.objects.all()
    )
    results = []
    for school in qs:
        try:
            results.append(sync_school_backup(school))
        except Exception:
            logger.exception('[BackupSync] échec total pour %s', school.subdomain)
            results.append(
                {'ok': False, 'dest': 'unknown', 'school_id': school.pk,
                 'error': 'exception — voir logs'},
            )
    return results
