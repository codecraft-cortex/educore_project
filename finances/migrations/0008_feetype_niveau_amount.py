# Generated manually for FeeTypeNiveauAmount

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finances', '0007_feetype_due_month_year'),
        ('schools', '0024_soft_delete_deleted_at'),
        ('students', '0011_mode_bulletin_periods'),
    ]

    operations = [
        migrations.CreateModel(
            name='FeeTypeNiveauAmount',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Créé le')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Modifié le')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Montant FCFA')),
                ('fee_type', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='niveau_amounts',
                    to='finances.feetype',
                    verbose_name='Type de frais',
                )),
                ('niveau', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='fee_amounts',
                    to='students.niveau',
                    verbose_name='Niveau',
                )),
                ('school', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to='schools.school',
                    verbose_name='École',
                )),
            ],
            options={
                'verbose_name': 'Montant de frais par niveau',
                'verbose_name_plural': 'Montants de frais par niveau',
                'ordering': ['niveau__ordre', 'niveau__nom'],
                'constraints': [
                    models.UniqueConstraint(
                        fields=('school', 'fee_type', 'niveau'),
                        name='uniq_feetype_niveau_amount',
                    ),
                ],
            },
        ),
    ]
