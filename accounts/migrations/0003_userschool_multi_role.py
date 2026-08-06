# Generated manually for multi-role UserSchool + principal

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_userschool_and_drop_user_school'),
    ]

    operations = [
        migrations.AlterField(
            model_name='userschool',
            name='role',
            field=models.CharField(
                choices=[
                    ('principal', 'Principal / Directeur'),
                    ('admin', 'Administrateur École'),
                    ('accountant', 'Comptable'),
                    ('teacher', 'Enseignant'),
                    ('readonly', 'Lecture seule'),
                ],
                default='readonly',
                max_length=20,
                verbose_name="Rôle dans l'école",
            ),
        ),
        migrations.AlterUniqueTogether(
            name='userschool',
            unique_together=set(),
        ),
        migrations.AddConstraint(
            model_name='userschool',
            constraint=models.UniqueConstraint(
                fields=('user', 'school', 'role'),
                name='accounts_userschool_user_school_role_uniq',
            ),
        ),
    ]
