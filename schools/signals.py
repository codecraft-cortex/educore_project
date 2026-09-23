"""
Signaux écoles — garder referral_count aligné sur les lignes Referral.
"""
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from schools.models import Referral


def _sync_referrer(instance):
    referrer_id = getattr(instance, 'referrer_id', None)
    if not referrer_id:
        return
    from schools.models import School
    school = School.objects.filter(pk=referrer_id).first()
    if school:
        school.sync_referral_count(save=True)


@receiver(post_save, sender=Referral)
def referral_saved(sender, instance, **kwargs):
    _sync_referrer(instance)


@receiver(post_delete, sender=Referral)
def referral_deleted(sender, instance, **kwargs):
    _sync_referrer(instance)
