"""
Gescole – Utilitaires de réponses HTTP partagés.

Centralise la construction des réponses de téléchargement de fichiers
(PDF, Excel, CSV) qui était dupliquée dans plusieurs vues.
"""
from django.http import HttpResponse

EXCEL_CONTENT_TYPE = (
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
)


def attachment_response(content, filename, content_type, *, inline=False):
    """
    Construit une HttpResponse de téléchargement de fichier.

    :param content:      contenu binaire ou texte du fichier
    :param filename:     nom de fichier proposé au client
    :param content_type: type MIME de la réponse
    :param inline:       si True, affiche le fichier dans le navigateur
                         plutôt que de forcer le téléchargement
    """
    response = HttpResponse(content, content_type=content_type)
    disposition = 'inline' if inline else 'attachment'
    response['Content-Disposition'] = f'{disposition}; filename="{filename}"'
    return response


def pdf_response(content, filename, *, inline=False):
    """Réponse PDF téléchargeable (ou affichable en ligne)."""
    return attachment_response(content, filename, 'application/pdf', inline=inline)


def excel_response(content, filename):
    """Réponse Excel (.xlsx) téléchargeable."""
    return attachment_response(content, filename, EXCEL_CONTENT_TYPE)


def csv_response(content, filename):
    """Réponse CSV téléchargeable."""
    return attachment_response(content, filename, 'text/csv')
