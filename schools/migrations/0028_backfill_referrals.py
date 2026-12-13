"""Backfill du liens de parrainage créés manuellement (panel Django).

Pour chaque Referral :
- posé `referred_by` sur l'école parrainée si absent ;
- aligné `referral_count` du parrain sur ses parrainages valides.
"""
from django.db import migrations


def forwards(apps, schema_editor):
    Referral = apps.get_model('schools', 'Referral')
    for referral in Referral.objects.select_related('referrer', 'referred').all():
        referred = referral.referred
        if referred.referred_by_id != referral.referrer_id:
            referred.referred_by = referral.referrer
            referred.save(update_fields=['referred_by'])
        referrer = referral.referrer
        count = referrer.referral_sent.filter(is_valid=True).count()
        if referrer.referral_count != count:
            type(referrer).objects.filter(pk=referrer.pk).update(referral_count=count)


def backwards(apps, schema_editor):
    # Rien à défaire : les backfills sont conservés.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0027_schoolacademicyear_archive_snapshot_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
