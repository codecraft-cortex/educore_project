"""
Active FR/EN selon cookie, avec défaut selon le système éducatif de l'école.
Anglophone → en ; francophone / technique → fr. Le basculement UI reste libre.
"""
from django.utils import translation


def _school_for_request(request):
    school = getattr(request, 'school', None)
    if school is not None:
        return school
    user = getattr(request, 'user', None)
    if user is None or not getattr(user, 'is_authenticated', False):
        return None
    try:
        from accounts.models import UserSchool
        link = (
            UserSchool.objects
            .filter(user=user, is_active=True)
            .select_related('school')
            .order_by('id')
            .first()
        )
        if link is not None:
            return link.school
    except Exception:
        pass
    return None


class SchoolLocaleMiddleware:
    """
    Après LocaleMiddleware : sans cookie/session django_language,
    forcer la langue par défaut de l'école (API + admin Django).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        explicit = request.COOKIES.get('django_language') or request.session.get('django_language')
        if not explicit:
            school = _school_for_request(request)
            if school is not None:
                from schools.document_i18n import default_ui_language_for_school
                lang = default_ui_language_for_school(school)
                translation.activate(lang)
                request.LANGUAGE_CODE = lang
        response = self.get_response(request)
        return response
