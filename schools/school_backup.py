"""
Backups scoped par école : export ZIP (JSON) chiffré Fernet, restore guidé.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import zipfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.signing import BadSignature, TimestampSigner
from django.utils import timezone as dj_tz

logger = logging.getLogger('educore')


def _fernet():
    from cryptography.fernet import Fernet
    raw = hashlib.sha256(settings.SECRET_KEY.encode('utf-8')).digest()
    key = base64.urlsafe_b64encode(raw)
    return Fernet(key)


def school_backup_dir(school) -> Path:
    root = Path(settings.MEDIA_ROOT) / 'school_backups' / str(school.id)
    root.mkdir(parents=True, exist_ok=True)
    return root


def build_school_export_payload(school) -> dict:
    from students.models import Student, Classe, Niveau, Matiere, Note
    from finances.models import FeeType, Transaction

    students = list(
        Student.objects.for_school(school).values(
            'id', 'matricule', 'nom', 'prenom', 'classe_id', 'status', 'is_active',
        )
    )
    classes = list(Classe.objects.for_school(school).values('id', 'nom', 'niveau_id'))
    niveaux = list(Niveau.objects.for_school(school).values('id', 'nom', 'ordre'))
    matieres = list(
        Matiere.objects.for_school(school).values('id', 'nom', 'coefficient', 'classe_id')
    )
    notes = list(
        Note.objects.for_school(school).values(
            'id', 'student_id', 'matiere_id', 'note', 'note_max', 'periode_id',
        )[:5000]
    )
    fees = list(
        FeeType.objects.for_school(school).values(
            'id', 'name', 'amount', 'is_recurring', 'category', 'is_active',
        )
    )
    txs = list(
        Transaction.objects.for_school(school).values(
            'id', 'receipt_number', 'student_id', 'fee_type_id',
            'amount', 'status', 'tx_type', 'created_at',
        )[:10000]
    )
    return {
        'version': 1,
        'exported_at': datetime.now(timezone.utc).isoformat(),
        'school': {
            'id': school.id,
            'name': school.name,
            'subdomain': school.subdomain,
        },
        'niveaux': niveaux,
        'classes': classes,
        'matieres': matieres,
        'students': students,
        'notes': notes,
        'fee_types': fees,
        'transactions': [
            {**t, 'created_at': t['created_at'].isoformat() if t.get('created_at') else None}
            for t in txs
        ],
    }


def create_school_backup(school, *, created_by=None) -> dict:
    """Écrit un ZIP chiffré sous media/school_backups/<id>/."""
    payload = build_school_export_payload(school)
    raw_json = json.dumps(payload, ensure_ascii=False, default=str).encode('utf-8')
    encrypted = _fernet().encrypt(raw_json)

    stamp = dj_tz.now().strftime('%Y%m%d_%H%M%S')
    filename = f'backup_{school.id}_{stamp}.zip.enc'
    path = school_backup_dir(school) / filename
    buf = BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('payload.enc', encrypted)
        zf.writestr(
            'meta.json',
            json.dumps({
                'school_id': school.id,
                'school_name': school.name,
                'created_at': stamp,
                'created_by': getattr(created_by, 'username', '') or '',
            }),
        )
    path.write_bytes(buf.getvalue())

    from core.audit import log_audit
    log_audit(
        action='school_backup_create',
        actor=created_by,
        school=school,
        entity_type='school_backup',
        entity_id=filename,
        summary=f'Backup créé: {filename}',
    )
    return {
        'filename': filename,
        'path': str(path),
        'size': path.stat().st_size,
        'created_at': stamp,
    }


def list_school_backups(school) -> list[dict]:
    root = school_backup_dir(school)
    items = []
    for p in sorted(root.glob('backup_*.zip.enc'), reverse=True):
        items.append({
            'filename': p.name,
            'size': p.stat().st_size,
            'modified_at': datetime.fromtimestamp(
                p.stat().st_mtime, tz=timezone.utc,
            ).isoformat(),
        })
    return items[:50]


def signed_download_token(school_id: int, filename: str) -> str:
    signer = TimestampSigner(salt='school-backup')
    return signer.sign(f'{school_id}:{filename}')


def resolve_download_token(token: str, max_age=3600):
    signer = TimestampSigner(salt='school-backup')
    try:
        raw = signer.unsign(token, max_age=max_age)
    except BadSignature:
        return None
    school_id, filename = raw.split(':', 1)
    return int(school_id), filename


def read_backup_file(school, filename: str) -> Path | None:
    if '/' in filename or '\\' in filename or '..' in filename:
        return None
    path = school_backup_dir(school) / filename
    if not path.is_file():
        return None
    return path


def decrypt_backup_preview(school, filename: str) -> dict | None:
    """Déchiffre pour restore guidé (aperçu structure, pas d'écrasement auto)."""
    path = read_backup_file(school, filename)
    if path is None:
        return None
    try:
        with zipfile.ZipFile(path, 'r') as zf:
            enc = zf.read('payload.enc')
        raw = _fernet().decrypt(enc)
        data = json.loads(raw.decode('utf-8'))
        return {
            'version': data.get('version'),
            'exported_at': data.get('exported_at'),
            'school': data.get('school'),
            'counts': {
                'students': len(data.get('students') or []),
                'classes': len(data.get('classes') or []),
                'notes': len(data.get('notes') or []),
                'fee_types': len(data.get('fee_types') or []),
                'transactions': len(data.get('transactions') or []),
            },
            'payload': data,
        }
    except Exception:
        logger.exception('decrypt school backup failed')
        return None
