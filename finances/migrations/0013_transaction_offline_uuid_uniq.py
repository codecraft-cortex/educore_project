"""
Idempotence des encaissements : une même clé hors-ligne (offline_uuid)
ne peut créer qu'UNE seule transaction par école — au niveau DB.
C'est la garantie ultime contre le double débit (retry réseau, double
flush de la queue offline, double-clic de secours…).
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finances', '0012_feeauditlog'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='transaction',
            constraint=models.UniqueConstraint(
                condition=models.Q(('offline_uuid__isnull', False)),
                fields=('school', 'offline_uuid'),
                name='tx_school_offline_uuid_uniq',
            ),
        ),
    ]
