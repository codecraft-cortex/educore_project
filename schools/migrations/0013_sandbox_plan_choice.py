# Generated manually — add sandbox plan choice

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0012_pricing_classic_loyalty_duration'),
    ]

    operations = [
        migrations.AlterField(
            model_name='subscription',
            name='plan',
            field=models.CharField(
                choices=[
                    ('classic', 'Offre Classique'),
                    ('loyalty', 'Offre Fidélité'),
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
                    ('loyalty', 'Offre Fidélité'),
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
                    ('loyalty', 'Offre Fidélité'),
                    ('sandbox', 'Test paiement (100 FCFA)'),
                ],
                max_length=20,
            ),
        ),
    ]
