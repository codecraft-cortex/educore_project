import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('hr', '0001_initial'),
    ]

    operations = [
        migrations.AlterUniqueTogether(
            name='personnel',
            unique_together=set(),
        ),
        migrations.AlterField(
            model_name='personnel',
            name='user',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='personnel_profiles',
                to=settings.AUTH_USER_MODEL,
                verbose_name='Compte utilisateur lié',
            ),
        ),
        migrations.AddConstraint(
            model_name='personnel',
            constraint=models.UniqueConstraint(
                fields=('school', 'matricule'),
                name='hr_personnel_school_matricule_uniq',
            ),
        ),
        migrations.AddConstraint(
            model_name='personnel',
            constraint=models.UniqueConstraint(
                condition=models.Q(('user__isnull', False)),
                fields=('school', 'user'),
                name='hr_personnel_school_user_uniq',
            ),
        ),
    ]
