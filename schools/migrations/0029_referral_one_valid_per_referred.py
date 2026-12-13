"""Un parrainage valide unique par école parrainée.

Répare les données créées manuellement via le panel Django :
- pour chaque école parrainée plusieurs fois, le PREMIER parrainage est
  conservé (les suivants passent is_valid=False) ;
- referred_by est réaligné sur ce premier parrain ;
- les compteurs referral_count sont resynchronisés.
Puis pose la contrainte : un seul Referral is_valid=True par filleul.
"""
from django.db import migrations, models


def fix_duplicate_referrals(apps, schema_editor):
    Referral = apps.get_model('schools', 'Referral')
    School = apps.get_model('schools', 'School')

    by_referred = {}
    for referral in (
        Referral.objects.filter(is_valid=True)
        .select_related('referred')
        .order_by('created_at', 'pk')
    ):
        by_referred.setdefault(referral.referred_id, []).append(referral)

    for rows in by_referred.values():
        keeper = rows[0]
        for extra in rows[1:]:
            extra.is_valid = False
            extra.save(update_fields=['is_valid'])
        referred = keeper.referred
        if referred.referred_by_id != keeper.referrer_id:
            referred.referred_by = keeper.referrer
            referred.save(update_fields=['referred_by'])

    for school in School.objects.all():
        count = school.referral_sent.filter(is_valid=True).count()
        if school.referral_count != count:
            type(school).objects.filter(pk=school.pk).update(referral_count=count)


def restore_back(apps, schema_editor):
    # On ne réactive pas les doublons invalidés : les données réparées restent.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0028_backfill_referrals'),
    ]

    operations = [
        migrations.RunPython(fix_duplicate_referrals, restore_back),
        migrations.AddConstraint(
            model_name='referral',
            constraint=models.UniqueConstraint(
                fields=['referred'],
                condition=models.Q(is_valid=True),
                name='schools_referral_one_valid_per_referred',
            ),
        ),
    ]
