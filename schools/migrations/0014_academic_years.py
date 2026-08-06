# Academic year catalog + school years

from django.db import migrations, models
import django.db.models.deletion


def seed_catalog(apps, schema_editor):
    Catalog = apps.get_model('schools', 'AcademicYearCatalog')
    for label in ('2024-2025', '2025-2026', '2026-2027'):
        Catalog.objects.get_or_create(label=label, defaults={'is_active': True})


def seed_school_years(apps, schema_editor):
    School = apps.get_model('schools', 'School')
    SchoolAcademicYear = apps.get_model('schools', 'SchoolAcademicYear')
    Catalog = apps.get_model('schools', 'AcademicYearCatalog')
    for school in School.objects.all():
        label = school.current_year or '2025-2026'
        cat = Catalog.objects.filter(label=label).first()
        SchoolAcademicYear.objects.get_or_create(
            school=school,
            label=label,
            defaults={
                'is_current': True,
                'source': 'platform' if cat else 'school',
                'catalog_id': cat.id if cat else None,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('schools', '0013_sandbox_plan_choice'),
    ]

    operations = [
        migrations.CreateModel(
            name='AcademicYearCatalog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('label', models.CharField(max_length=9, unique=True, verbose_name='Libellé')),
                ('start_date', models.DateField(blank=True, null=True)),
                ('end_date', models.DateField(blank=True, null=True)),
                ('is_active', models.BooleanField(default=True, verbose_name='Proposé aux écoles')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'Année scolaire (catalogue)',
                'verbose_name_plural': 'Années scolaires (catalogue)',
                'ordering': ['-label'],
            },
        ),
        migrations.CreateModel(
            name='SchoolAcademicYear',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('label', models.CharField(max_length=9, verbose_name='Libellé')),
                ('start_date', models.DateField(blank=True, null=True)),
                ('end_date', models.DateField(blank=True, null=True)),
                ('source', models.CharField(choices=[('platform', 'Catalogue plateforme'), ('school', "Créée par l'école")], default='school', max_length=20)),
                ('is_current', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('catalog', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='school_years', to='schools.academicyearcatalog')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='academic_years', to='schools.school')),
            ],
            options={
                'verbose_name': 'Année scolaire école',
                'verbose_name_plural': 'Années scolaires école',
                'ordering': ['-label'],
            },
        ),
        migrations.AddConstraint(
            model_name='schoolacademicyear',
            constraint=models.UniqueConstraint(fields=('school', 'label'), name='schools_schoolacademicyear_school_label_uniq'),
        ),
        migrations.RunPython(seed_catalog, migrations.RunPython.noop),
        migrations.RunPython(seed_school_years, migrations.RunPython.noop),
    ]
