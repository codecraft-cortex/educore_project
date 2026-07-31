"""
EduCore – Managers multi-tenant
"""
from django.db import models


class TenantQuerySet(models.QuerySet):

    def for_school(self, school):
        return self.filter(school=school)

    def active(self):
        return self.filter(is_active=True)


class TenantManager(models.Manager):

    def get_queryset(self):
        return TenantQuerySet(self.model, using=self._db)

    def for_school(self, school):
        return self.get_queryset().for_school(school)

    def active_for_school(self, school):
        return self.get_queryset().for_school(school).active()
