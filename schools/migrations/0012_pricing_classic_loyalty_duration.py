# Generated manually — grille tarifaire XAF (durée + classic/loyalty)

from django.db import migrations, models


LEGACY_MAP = {
    'monthly_classic': ('classic', 1),
    'monthly_loyalty': ('loyalty', 1),
    'annual_standard': ('classic', 12),
    'annual_promo': ('classic', 12),
}


def forwards_map_plans(apps, schema_editor):
    Subscription = apps.get_model('schools', 'Subscription')
    PendingRegistration = apps.get_model('schools', 'PendingRegistration')
    SubscriptionPayment = apps.get_model('schools', 'SubscriptionPayment')
    School = apps.get_model('schools', 'School')

    for Model in (Subscription, PendingRegistration, SubscriptionPayment):
        for row in Model.objects.all().iterator():
            plan = row.plan
            if plan in LEGACY_MAP:
                new_plan, months = LEGACY_MAP[plan]
                row.plan = new_plan
                row.duration_months = months
                row.save(update_fields=['plan', 'duration_months'])
            elif not getattr(row, 'duration_months', None):
                row.duration_months = 1
                row.save(update_fields=['duration_months'])

    # Trial déjà consommé si abonnement a déjà payé
    for sub in Subscription.objects.filter(is_first_payment=False).select_related('school'):
        if not sub.school.has_used_trial:
            School.objects.filter(pk=sub.school_id).update(has_used_trial=True)


def backwards_map_plans(apps, schema_editor):
    Subscription = apps.get_model('schools', 'Subscription')
    PendingRegistration = apps.get_model('schools', 'PendingRegistration')
    SubscriptionPayment = apps.get_model('schools', 'SubscriptionPayment')

    reverse = {
        ('classic', 1): 'monthly_classic',
        ('loyalty', 1): 'monthly_loyalty',
        ('classic', 12): 'annual_standard',
    }
    for Model in (Subscription, PendingRegistration, SubscriptionPayment):
        for row in Model.objects.all().iterator():
            key = (row.plan, getattr(row, 'duration_months', 1) or 1)
            if key in reverse:
                row.plan = reverse[key]
            elif row.plan == 'classic':
                row.plan = 'monthly_classic'
            elif row.plan == 'loyalty':
                row.plan = 'monthly_loyalty'
            row.save(update_fields=['plan'])


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0011_widen_payment_and_pending_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='school',
            name='has_used_trial',
            field=models.BooleanField(
                default=False,
                help_text='True après la première souscription (bonus bienvenue consommé).',
                verbose_name='A déjà bénéficié des 2 mois offerts',
            ),
        ),
        migrations.AddField(
            model_name='subscription',
            name='duration_months',
            field=models.PositiveSmallIntegerField(
                choices=[
                    (1, '1 mois'),
                    (3, '3 mois'),
                    (6, '6 mois'),
                    (9, '9 mois'),
                    (12, '12 mois'),
                ],
                default=1,
                help_text='Durée facturée (sans les mois offerts).',
                verbose_name='Durée payée (mois)',
            ),
        ),
        migrations.AddField(
            model_name='pendingregistration',
            name='duration_months',
            field=models.PositiveSmallIntegerField(default=1),
        ),
        migrations.AddField(
            model_name='subscriptionpayment',
            name='duration_months',
            field=models.PositiveSmallIntegerField(default=1),
        ),
        migrations.RunPython(forwards_map_plans, backwards_map_plans),
        migrations.AlterField(
            model_name='subscription',
            name='plan',
            field=models.CharField(
                choices=[
                    ('classic', 'Offre Classique'),
                    ('loyalty', 'Offre Fidélité'),
                ],
                default='classic',
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='pendingregistration',
            name='plan',
            field=models.CharField(
                choices=[
                    ('classic', 'Offre Classique'),
                    ('loyalty', 'Offre Fidélité'),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='subscriptionpayment',
            name='plan',
            field=models.CharField(
                choices=[
                    ('classic', 'Offre Classique'),
                    ('loyalty', 'Offre Fidélité'),
                ],
                max_length=20,
            ),
        ),
    ]
