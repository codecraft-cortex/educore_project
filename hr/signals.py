from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import UserSchool
from .services import ROLE_TO_HR, ensure_personnel_for_user, deactivate_personnel_for_user


@receiver(post_save, sender=UserSchool)
def sync_personnel_on_membership(sender, instance, **kwargs):
    if not instance.user_id:
        return
    if not instance.is_active or instance.role not in ROLE_TO_HR:
        deactivate_personnel_for_user(instance.school, instance.user)
        return
    if not instance.user.is_active:
        deactivate_personnel_for_user(instance.school, instance.user)
        return
    ensure_personnel_for_user(instance.school, instance.user)
