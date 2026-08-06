from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0010_pending_registration_and_subscription_payment'),
    ]

    operations = [
        migrations.AlterField(
            model_name='pendingregistration',
            name='password_hash',
            field=models.CharField(max_length=255),
        ),
        migrations.AlterField(
            model_name='pendingregistration',
            name='phone',
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AlterField(
            model_name='subscriptionpayment',
            name='notch_transaction',
            field=models.CharField(blank=True, db_index=True, max_length=255),
        ),
    ]
