"""Celery application EduCore."""
import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edupro.settings')

app = Celery('edupro')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
