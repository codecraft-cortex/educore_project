"""
EduCore – accès media privé (photos élèves) et validation uploads.
"""
import hashlib
import hmac
import os
import time
from pathlib import Path
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

# Extensions image autorisées pour photos élèves
ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
MAX_STUDENT_PHOTO_BYTES = 5 * 1024 * 1024  # 5 Mo
# TTL URL signée (img src navigateur sans header Authorization)
STUDENT_PHOTO_SIGNED_TTL = 6 * 60 * 60  # 6 h


def safe_media_path(relative_path: str) -> Path:
    """
    Résout un chemin sous MEDIA_ROOT en rejetant path traversal.
    """
    root = Path(settings.MEDIA_ROOT).resolve()
    cleaned = (relative_path or '').replace('\\', '/').lstrip('/')
    if '..' in cleaned.split('/'):
        raise Http404()
    full = (root / cleaned).resolve()
    if not str(full).startswith(str(root) + os.sep) and full != root:
        raise Http404()
    return full


def validate_student_photo_upload(uploaded):
    """Valide extension, taille et contenu image (Pillow)."""
    if uploaded is None:
        return
    name = getattr(uploaded, 'name', '') or ''
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            'Format photo non supporté. Utilisez JPG, PNG, WEBP ou GIF.',
        )
    size = getattr(uploaded, 'size', None)
    if size is not None and size > MAX_STUDENT_PHOTO_BYTES:
        raise ValidationError('La photo ne doit pas dépasser 5 Mo.')

    try:
        from PIL import Image
        pos = uploaded.tell() if hasattr(uploaded, 'tell') else None
        img = Image.open(uploaded)
        img.verify()
        if hasattr(uploaded, 'seek') and pos is not None:
            uploaded.seek(pos)
        else:
            uploaded.seek(0)
    except Exception as exc:
        raise ValidationError('Fichier image invalide ou corrompu.') from exc


def _photo_signature(student_id, school_id, exp: int) -> str:
    msg = f'{student_id}:{school_id}:{exp}'.encode()
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def sign_student_photo_params(student_id, school_id, ttl=STUDENT_PHOTO_SIGNED_TTL):
    exp = int(time.time()) + int(ttl)
    sig = _photo_signature(student_id, school_id, exp)
    return {'exp': str(exp), 'sig': sig, 'sid': str(school_id)}


def verify_student_photo_signature(student_id, school_id, exp, sig) -> bool:
    try:
        exp_i = int(exp)
    except (TypeError, ValueError):
        return False
    if exp_i < int(time.time()):
        return False
    expected = _photo_signature(student_id, school_id, exp_i)
    return hmac.compare_digest(expected, str(sig or ''))


def student_photo_api_url(student, request=None):
    """
    URL API privée signée (compatible <img src> sans Bearer).
    JWT reste aussi accepté sur la vue photo.
    """
    if not student or not getattr(student, 'photo', None):
        return None
    params = sign_student_photo_params(student.pk, student.school_id)
    path = f'/api/students/{student.pk}/photo/?{urlencode(params)}'
    if request is not None:
        return request.build_absolute_uri(path)
    return path


class PublicLogoMediaView(APIView):
    """
    Sert uniquement /media/logos/... (non-PII).
    Les photos élèves passent par StudentPhotoView.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, path):
        cleaned = (path or '').replace('\\', '/').lstrip('/')
        if not cleaned.startswith('logos/'):
            raise Http404()
        full = safe_media_path(cleaned)
        if not full.is_file():
            raise Http404()
        response = FileResponse(open(full, 'rb'), as_attachment=False)
        response['Cache-Control'] = 'public, max-age=86400'
        response['X-Content-Type-Options'] = 'nosniff'
        return response
