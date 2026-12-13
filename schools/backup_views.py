"""Vues backups école (admin)."""
from django.http import FileResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsSchoolAdmin
from schools.school_backup import (
    create_school_backup,
    decrypt_backup_preview,
    list_school_backups,
    read_backup_file,
    resolve_download_token,
    signed_download_token,
)


class SchoolBackupListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        return Response({'results': list_school_backups(request.school)})

    def post(self, request):
        meta = create_school_backup(request.school, created_by=request.user)
        token = signed_download_token(request.school.id, meta['filename'])
        return Response({**meta, 'download_token': token}, status=201)


class SchoolBackupDownloadView(APIView):
    """Téléchargement via token signé (TTL 1h) ou session admin + filename."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        token = (request.query_params.get('token') or '').strip()
        filename = (request.query_params.get('filename') or '').strip()
        school = request.school
        if token:
            resolved = resolve_download_token(token)
            if not resolved or resolved[0] != school.id:
                return Response({'error': 'Token invalide ou expiré.'}, status=403)
            filename = resolved[1]
        if not filename:
            return Response({'error': 'filename requis'}, status=400)
        path = read_backup_file(school, filename)
        if path is None:
            return Response({'error': 'Fichier introuvable.'}, status=404)
        return FileResponse(
            path.open('rb'),
            as_attachment=True,
            filename=filename,
            content_type='application/octet-stream',
        )


class SchoolBackupRestorePreviewView(APIView):
    """Aperçu guidé — n'écrit rien en base."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        filename = (request.data.get('filename') or '').strip()
        if not filename:
            return Response({'error': 'filename requis'}, status=400)
        preview = decrypt_backup_preview(request.school, filename)
        if preview is None:
            return Response({'error': 'Impossible de lire ce backup.'}, status=400)
        # Ne pas renvoyer le payload complet au client (trop gros) — counts + meta
        return Response({
            'version': preview.get('version'),
            'exported_at': preview.get('exported_at'),
            'school': preview.get('school'),
            'counts': preview.get('counts'),
            'message': (
                'Restore guidé : importez les données manuellement ou via '
                'les outils Excel. Aucune écriture automatique n\'a été effectuée.'
            ),
        })
