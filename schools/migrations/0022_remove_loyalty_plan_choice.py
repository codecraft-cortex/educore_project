"""
Convertit les anciens plans Fidélité vers Classique et retire le choix UI.
"""
from django.db import migrations, models


def forwards_loyalty_to_classic(apps, schema_editor):
    Subscription = apps.get_model('schools', 'Subscription')
    PendingRegistration = apps.get_model('schools', 'PendingRegistration')
    SubscriptionPayment = apps.get_model('schools', 'SubscriptionPayment')

    for Model in (Subscription, PendingRegistration, SubscriptionPayment):
        Model.objects.filter(plan__in=('loyalty', 'monthly_loyalty')).update(
            plan='classic',
            duration_months=1,
        )
    Subscription.objects.filter(loyalty_active=True).update(loyalty_active=False)
    Subscription.objects.filter(missed_month=True).update(missed_month=False)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0021_mode_bulletin_periods'),
    ]

    operations = [
        migrations.RunPython(forwards_loyalty_to_classic, noop_reverse),
        migrations.AlterField(
            model_name='subscription',
            name='plan',
            field=models.CharField(
                choices=[
                    ('classic', 'Offre Classique'),
                    ('sandbox', 'Test paiement (100 FCFA)'),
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
                    ('sandbox', 'Test paiement (100 FCFA)'),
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
                    ('sandbox', 'Test paiement (100 FCFA)'),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='subscription',
            name='loyalty_active',
            field=models.BooleanField(
                default=False,
                help_text='Legacy — non utilisé (ancienne offre Fidélité).',
            ),
        ),
        migrations.AlterField(
            model_name='subscription',
            name='missed_month',
            field=models.BooleanField(
                default=False,
                help_text='Legacy — non utilisé (ancienne offre Fidélité).',
            ),
        ),
    ]
