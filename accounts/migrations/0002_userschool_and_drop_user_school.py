# Generated manually for UserSchool + drop CustomUser.school

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def forwards_copy_affiliations(apps, schema_editor):
    CustomUser = apps.get_model('accounts', 'CustomUser')
    UserSchool = apps.get_model('accounts', 'UserSchool')
    school_roles = {'admin', 'accountant', 'teacher', 'readonly'}
    for user in CustomUser.objects.exclude(school_id=None).iterator():
        if user.role == 'super_admin':
            continue
        role = user.role if user.role in school_roles else 'readonly'
        UserSchool.objects.get_or_create(
            user_id=user.id,
            school_id=user.school_id,
            defaults={'role': role, 'is_active': True},
        )


def backwards_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
        ('schools', '0007_school_theme_color'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserSchool',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(
                    choices=[
                        ('admin', 'Administrateur École'),
                        ('accountant', 'Comptable'),
                        ('teacher', 'Enseignant'),
                        ('readonly', 'Lecture seule'),
                    ],
                    default='readonly',
                    max_length=20,
                    verbose_name="Rôle dans l'école",
                )),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('school', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='memberships',
                    to='schools.school',
                    verbose_name='École',
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='memberships',
                    to=settings.AUTH_USER_MODEL,
                    verbose_name='Utilisateur',
                )),
            ],
            options={
                'verbose_name': 'Affiliation école',
                'verbose_name_plural': 'Affiliations écoles',
                'ordering': ['school__name'],
                'unique_together': {('user', 'school')},
            },
        ),
        migrations.RunPython(forwards_copy_affiliations, backwards_noop),
        migrations.RemoveField(
            model_name='customuser',
            name='school',
        ),
    ]
