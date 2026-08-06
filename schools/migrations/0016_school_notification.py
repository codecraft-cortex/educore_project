# Generated manually — SchoolNotification for in-app renewal reminders

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('schools', '0015_subscription_renewal_reminder'),
    ]

    operations = [
        migrations.CreateModel(
            name='SchoolNotification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(default='INFO', max_length=64)),
                ('type', models.CharField(
                    choices=[('info', 'Info'), ('warning', 'Avertissement'), ('danger', 'Urgent')],
                    default='info',
                    max_length=16,
                )),
                ('title', models.CharField(max_length=200)),
                ('message', models.TextField()),
                ('priority', models.PositiveSmallIntegerField(default=5)),
                ('is_read', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('created_by', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='school_notifications_sent',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('school', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='notifications',
                    to='schools.school',
                )),
            ],
            options={
                'verbose_name': 'Notification école',
                'verbose_name_plural': 'Notifications école',
                'ordering': ['priority', '-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='schoolnotification',
            index=models.Index(fields=['school', 'is_read', '-created_at'], name='schools_notif_school_read_idx'),
        ),
    ]
