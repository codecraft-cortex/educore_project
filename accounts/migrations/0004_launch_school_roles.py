# Launch roles: merge principal → admin, add surveillant

from django.db import migrations, models


def merge_principal_into_admin(apps, schema_editor):
    UserSchool = apps.get_model('accounts', 'UserSchool')
    for us in UserSchool.objects.filter(role='principal').iterator():
        exists_admin = UserSchool.objects.filter(
            user_id=us.user_id, school_id=us.school_id, role='admin',
        ).exists()
        if exists_admin:
            us.delete()
        else:
            us.role = 'admin'
            us.save(update_fields=['role'])


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0003_userschool_multi_role'),
    ]

    operations = [
        migrations.RunPython(merge_principal_into_admin, noop_reverse),
        migrations.AlterField(
            model_name='customuser',
            name='role',
            field=models.CharField(
                choices=[
                    ('super_admin', 'Super Administrateur EduCore'),
                    ('admin', 'Administrateur École'),
                    ('accountant', 'Comptable'),
                    ('teacher', 'Enseignant'),
                    ('surveillant', 'Surveillant'),
                    ('readonly', 'Lecture seule'),
                ],
                default='readonly',
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='userschool',
            name='role',
            field=models.CharField(
                choices=[
                    ('admin', 'Administrateur (Proviseur / Censeur)'),
                    ('accountant', 'Comptable (Intendant / Économe)'),
                    ('teacher', 'Enseignant'),
                    ('surveillant', 'Surveillant'),
                    ('readonly', 'Lecture seule'),
                ],
                default='readonly',
                max_length=20,
                verbose_name="Rôle dans l'école",
            ),
        ),
    ]
