from django.apps import AppConfig


class StudentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'students'

    def ready(self):
        try:
            from django.db import connection
            if connection.vendor == 'postgresql':
                from django.contrib.postgres.lookups import Unaccent
                from django.db.models import CharField, TextField

                CharField.register_lookup(Unaccent)
                TextField.register_lookup(Unaccent)
        except Exception:
            pass
