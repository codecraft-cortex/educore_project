from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finances', '0006_fee_type_class_amount'),
    ]

    operations = [
        migrations.AddField(
            model_name='feetype',
            name='due_month',
            field=models.PositiveSmallIntegerField(
                blank=True,
                help_text='1–12 ; pour les tranches de pension',
                null=True,
                validators=[MinValueValidator(1), MaxValueValidator(12)],
                verbose_name="Mois d'échéance",
            ),
        ),
        migrations.AddField(
            model_name='feetype',
            name='due_year',
            field=models.PositiveSmallIntegerField(
                blank=True,
                null=True,
                validators=[MinValueValidator(2000), MaxValueValidator(2100)],
                verbose_name="Année d'échéance",
            ),
        ),
    ]
