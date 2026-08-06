from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('finances', '0002_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='transaction',
            name='tx_type',
            field=models.CharField(
                choices=[('payment', 'Paiement'), ('reversal', 'Reversal (annulation)')],
                default='payment',
                help_text='payment = encaissement ; reversal = annulation (réf. reverses_tx)',
                max_length=20,
                verbose_name='Type de transaction',
            ),
        ),
        migrations.AddField(
            model_name='transaction',
            name='reverses_tx',
            field=models.ForeignKey(
                blank=True,
                help_text='Renseigné uniquement sur une TX de type REVERSAL',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='reversals',
                to='finances.transaction',
                verbose_name='Annule la transaction',
            ),
        ),
        migrations.AlterField(
            model_name='transaction',
            name='previous_hash',
            field=models.CharField(
                help_text='Hash de la TX précédente de l\'école (chaîne globale), ou GENESIS',
                max_length=64,
                verbose_name='Hash précédent',
            ),
        ),
        migrations.AlterField(
            model_name='transaction',
            name='payload_json',
            field=models.TextField(
                help_text='JSON canonique de la transaction ; hash = SHA256(ce JSON)',
                verbose_name='Payload JSON signé',
            ),
        ),
        migrations.AlterField(
            model_name='transaction',
            name='signature',
            field=models.TextField(
                help_text='Signature RSA-PSS du hash (dérivé du JSON) avec la clé privée serveur',
                verbose_name='Signature RSA',
            ),
        ),
        migrations.AlterField(
            model_name='transaction',
            name='cancelled_by_tx',
            field=models.OneToOneField(
                blank=True,
                help_text='Sur la TX originale : pointe vers la REVERSAL',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='cancels',
                to='finances.transaction',
                verbose_name='Annulée par',
            ),
        ),
        migrations.AlterField(
            model_name='transaction',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'En attente'),
                    ('confirmed', 'Confirmée'),
                    ('cancelled', 'Annulée'),
                ],
                default='pending',
                max_length=20,
            ),
        ),
    ]
