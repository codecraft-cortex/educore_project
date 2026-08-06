from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0014_academic_years'),
    ]

    operations = [
        migrations.AddField(
            model_name='subscription',
            name='last_renewal_reminder_at',
            field=models.DateTimeField(
                blank=True,
                null=True,
                verbose_name='Dernier rappel de renouvellement',
            ),
        ),
    ]
