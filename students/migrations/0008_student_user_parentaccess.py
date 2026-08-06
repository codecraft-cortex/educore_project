from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('students', '0007_honor_roll_award'),
    ]

    operations = [
        migrations.AddField(
            model_name='student',
            name='user',
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='student_profile',
                to=settings.AUTH_USER_MODEL,
                verbose_name='Compte portail élève',
            ),
        ),
        migrations.CreateModel(
            name='ParentAccess',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='%(class)ss', to='schools.school')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='parent_accesses', to='students.student', verbose_name='Élève')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='parent_accesses', to=settings.AUTH_USER_MODEL, verbose_name='Compte parent')),
            ],
            options={
                'verbose_name': 'Accès parent portail',
                'verbose_name_plural': 'Accès parents portail',
            },
        ),
        migrations.AddConstraint(
            model_name='parentaccess',
            constraint=models.UniqueConstraint(fields=('user', 'student', 'school'), name='students_parentaccess_user_student_school_uniq'),
        ),
    ]
