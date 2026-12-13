# Montants de pension par série (4ème ALL ≠ 4ème ESP, F4 Science ≠ F4 Arts…)

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finances', '0009_fee_obligation'),
        ('students', '0011_mode_bulletin_periods'),
    ]

    operations = [
        migrations.CreateModel(
            name='FeeTypeSerieAmount',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Créé le')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Modifié le')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Montant FCFA')),
                ('fee_type', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='serie_amounts',
                    to='finances.feetype',
                    verbose_name='Type de frais',
                )),
                ('serie', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='fee_amounts',
                    to='students.serie',
                    verbose_name='Série',
                )),
                ('school', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to='schools.school',
                    verbose_name='École',
                )),
            ],
            options={
                'verbose_name': 'Montant de frais par série',
                'verbose_name_plural': 'Montants de frais par série',
                'ordering': ['serie__niveau__ordre', 'serie__nom'],
                'constraints': [
                    models.UniqueConstraint(
                        fields=('school', 'fee_type', 'serie'),
                        name='uniq_feetype_serie_amount',
                    ),
                ],
            },
        ),
    ]
